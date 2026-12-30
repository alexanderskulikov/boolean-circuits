"""Fixed-width encodings of bounded counts, including redundant raw tokens.

A checked relation z+V(A)+V(B)=p+2V(C) costs t; preparing a token
from q raw bits costs a. Its all-n SUM coefficient is (a+t)/q.
See encoded_wide.md. Conditional gate targets are not achieved bounds.
"""

import argparse
from collections import Counter,deque
from fractions import Fraction
from functools import lru_cache,reduce
import itertools
import json
from pathlib import Path

from chain import ser,deser
from exact import check_rows,synth,SAT
from partial_sum import full_adder,half_adder
from xaig import XAIG,xor_to_and,write_bench


def bits(code,width=3):
    return tuple((code>>i)&1 for i in range(width))


def dimensions(encoding):
    width=(len(encoding)-1).bit_length();maximum=max(value for value in encoding if value!=9)
    assert len(encoding)==2**width and set(encoding)-{9}==set(range(maximum+1))
    return width,maximum


def xor_all(c,xs):
    out=0
    for x in xs:out=c.XOR(out,x)
    return out


@lru_cache(maxsize=1)
def linear_preparations():
    """Seven input/output-permutation classes of invertible linear maps.

    BFS gives explicit CNOT paths, and only paths whose final row masks
    equal a chosen representative are used. No XOR optimality claim.
    """
    start=(1,2,4);seen={start:()};todo=deque([start])
    while todo:
        state=todo.popleft()
        for i,j in itertools.permutations(range(3),2):
            nxt=list(state);nxt[i]^=nxt[j];nxt=tuple(nxt)
            if nxt not in seen:seen[nxt]=seen[state]+((i,j),);todo.append(nxt)
    def permute(state,perm):
        return tuple(sorted(sum(((mask>>perm[i])&1)<<i for i in range(3)) for mask in state))
    representatives=sorted({min(permute(state,p) for p in itertools.permutations(range(3)))
                            for state in seen})
    out={}
    for masks in representatives:
        state,path=min(((s,path) for s,path in seen.items() if tuple(sorted(s))==masks),
                       key=lambda item:len(item[1]))
        c=XAIG(3);w=c.inputs()
        for i,j in path:w[i]=c.XOR(w[i],w[j])
        c.outputs=[w[state.index(mask)] for mask in masks];c=c.cleanup()
        encoding=[None]*8
        for raw in range(8):
            code=sum(((raw&mask).bit_count()%2)<<j for j,mask in enumerate(masks))
            assert encoding[code] is None;encoding[code]=raw.bit_count()
        out[tuple(encoding)]=(masks,c)
    assert len(out)==7
    return out


def preparation_rows(encoding):
    width,maximum=dimensions(encoding)
    return [(bits(raw,maximum),frozenset(bits(code,width) for code,value in enumerate(encoding)
                                if value==raw.bit_count())) for raw in range(2**maximum)]


def macro_rows(encoding):
    width,maximum=dimensions(encoding)
    for a,b,z in itertools.product(range(2**width),range(2**width),range(2)):
        if encoding[a]==9 or encoding[b]==9:continue
        total=encoding[a]+encoding[b]+z
        yield ((z,)+bits(a,width)+bits(b,width),frozenset((total%2,)+bits(code,width)
                                             for code,value in enumerate(encoding) if value==total//2))


@lru_cache(maxsize=80)
def fallback(encoding,basis):
    width,maximum=dimensions(encoding)
    if width!=3:
        assert width==maximum and tuple(encoding)==tuple(code.bit_count() for code in range(2**width))
        c=XAIG(1+2*width);z,*xs=c.inputs();carries=[]
        from store import best_circuit
        for a,b in zip(xs[:width],xs[width:]):
            if basis=='u2':z,carry=full_adder(c,z,a,b)
            else:z,carry=c.compose(best_circuit('sum','b2',3),[z,a,b])
            carries.append(carry)
        c.outputs=[z]+carries;c=c.cleanup()
        assert check_rows(c,list(macro_rows(encoding))) and (basis!='u2' or c.is_aig())
        return c
    linear=linear_preparations()
    if tuple(encoding) not in linear:
        from encoded_wide_reversible import reversible_preparations
        data=reversible_preparations(basis)[tuple(encoding)]
        prep,inverse=data['preparation'],data['inverse']
        c=XAIG(7);z,*xs=c.inputs()
        aa=c.compose(inverse,xs[:3]);bb=c.compose(inverse,xs[3:])
    else:
        masks,prep=linear[tuple(encoding)];c=XAIG(7);z,*xs=c.inputs()
        aa=bb=None
    def decode(wires):
        result=[]
        for bit in (1,2,4):
            inverse=next(v for v in range(1,8) if
                         reduce(int.__xor__,(m for j,m in enumerate(masks) if v>>j&1),0)==bit)
            result.append(xor_all(c,[x for j,x in enumerate(wires) if inverse>>j&1]))
        return result
    if aa is None:aa,bb=decode(xs[:3]),decode(xs[3:])
    carries=[]
    from store import best_circuit
    for a,b in zip(aa,bb):
        if basis=='u2':z,carry=full_adder(c,z,a,b)
        else:z,carry=c.compose(best_circuit('sum','b2',3),[z,a,b])
        carries.append(carry)
    c.outputs=[z]+c.compose(prep,carries)
    if basis=='u2':c=xor_to_and(c)
    c=c.cleanup()
    assert check_rows(c,list(macro_rows(encoding))) and (basis!='u2' or c.is_aig())
    return c


def verify_trace(c,encoding,trace):
    """Independent exact composition certificate for the complete SUM.

    Check actual gate cones at each small boundary, then cancel their
    weighted arithmetic identities. No large intermediate BDD is built.
    Every remaining term is nonnegative and has weight at least 2^m>n.
    """
    width,maximum=dimensions(encoding)
    assert c.n>=1 and c.topo_ok() and len(c.outputs)==c.n.bit_length()
    bag=Counter({('bit',lit):1 for lit in c.inputs()})
    def bit(lit):return ('bit',lit)
    def token(w):return ('token',tuple(w))
    def is_zero(atom):
        return atom==('bit',0) or (atom[0]=='token' and all(lit<2 for lit in atom[1]) and
                    encoding[sum(lit<<j for j,lit in enumerate(atom[1]))]==0)
    def consume(atom,weight):
        if is_zero(atom):return
        assert bag[atom]>=weight,(atom,weight,bag[atom])
        bag[atom]-=weight
    def produce(atom,weight):
        if not is_zero(atom):bag[atom]+=weight
    def value(xs):return encoding[sum(x<<j for j,x in enumerate(xs))]
    for step in trace:
        kind=step['kind'];ins=step['inputs'];outs=step['outputs'];weight=step['weight']
        assert weight>0 and weight&(weight-1)==0
        lengths={'prepare':(maximum,width),'macro':(1+2*width,1+width),
                 'fa':(3,2),'ha':(2,2),'decode':(width,maximum)}
        assert (len(ins),len(outs))==lengths[kind]
        # Every used local identity is verified on the ACTUAL circuit
        # cones. Shared or complemented boundary literals are respected.
        for xs in itertools.product((0,1),repeat=len(ins)):
            if kind=='macro' and (value(xs[1:1+width])==9 or value(xs[1+width:])==9):continue
            if kind=='decode' and value(xs)==9:continue
            vals={0:0};consistent=True
            for lit,x in zip(ins,xs):
                node=lit>>1;v=x^(lit&1)
                if node in vals and vals[node]!=v:consistent=False;break
                vals[node]=v
            if not consistent:continue
            def evaluate(lit):
                node=lit>>1
                if node not in vals:
                    assert node>c.n,'A local cone escaped its stated boundary'
                    gate,a,b=c.nodes[node];assert gate in ('AND','XOR')
                    aa,bb=evaluate(a),evaluate(b)
                    vals[node]=(aa&bb) if gate=='AND' else aa^bb
                return vals[node]^(lit&1)
            ys=[evaluate(lit) for lit in outs]
            if kind=='prepare':assert value(ys)!=9 and sum(xs)==value(ys)
            elif kind=='macro':assert value(ys[1:])!=9 and xs[0]+value(xs[1:1+width])+value(xs[1+width:])==ys[0]+2*value(ys[1:])
            elif kind in ('fa','ha'):assert sum(xs)==ys[0]+2*ys[1]
            else:assert value(xs)==sum(ys)
        if kind=='prepare':
            assert weight==1
            for lit in ins:consume(bit(lit),weight)
            produce(token(outs),weight)
        elif kind=='macro':
            consume(bit(ins[0]),weight);consume(token(ins[1:1+width]),weight);consume(token(ins[1+width:]),weight)
            produce(bit(outs[0]),weight);produce(token(outs[1:]),2*weight)
        elif kind in ('fa','ha'):
            for lit in ins:consume(bit(lit),weight)
            produce(bit(outs[0]),weight);produce(bit(outs[1]),2*weight)
        else:
            consume(token(ins),weight)
            for lit in outs:produce(bit(lit),weight)
    for j,lit in enumerate(c.outputs):consume(bit(lit),2**j)
    assert all(weight>=0 and weight%(2**len(c.outputs))==0 for weight in bag.values())
    # Local identities give sum(inputs)=word(outputs)+2^m*R with R>=0.
    # Since sum(inputs)<=n<2^m, R=0 and the word is exactly SUM_n.
    return True


def replay_proof(path):
    proof=json.loads(Path(path).read_text());data=proof['circuit'];c=XAIG(data['n'])
    c.nodes.extend(tuple(row) for row in data['nodes']);c.outputs=data['outputs']
    assert verify_trace(c,tuple(proof['encoding']),proof['trace'])
    return c.cleanup()


def build_sum(n,encoding,preparation,macro,basis,audit=False,trace_path=None):
    assert n>=1
    width,maximum=dimensions(encoding)
    assert preparation.n==maximum and len(preparation.outputs)==width
    c=XAIG(n);xs=c.inputs();length=n//maximum*maximum
    trace=[]
    def record(kind,ins,outs,weight):
        if audit:trace.append(dict(kind=kind,inputs=list(ins),outputs=list(outs),weight=weight))
    tokens=[]
    for i in range(0,length,maximum):
        token=c.compose(preparation,xs[i:i+maximum]);tokens.append(token)
        record('prepare',xs[i:i+maximum],token,1)
    singles=xs[length:];outputs=[]
    for level in range(n.bit_length()):
        single=singles.pop() if singles else 0;following=[]
        for i in range(0,len(tokens)-1,2):
            aa,bb=tokens[i:i+2]
            ins=[single]+list(aa)+list(bb)
            single,*token=c.compose(macro,ins);following.append(token)
            record('macro',ins,[single]+token,2**level)
        current=singles+[single]
        if len(tokens)%2:
            decoded=[]
            for threshold in range(1,maximum+1):
                terms=[]
                for code,value in enumerate(encoding):
                    if value==9 or value<threshold:continue
                    term=1
                    for lit,bit in zip(tokens[-1],bits(code,width)):term=c.AND(term,lit^(1-bit))
                    terms.append(term)
                bit=0
                for term in terms:bit=c.OR(bit,term)
                current.append(bit);decoded.append(bit)
            record('decode',tokens[-1],decoded,2**level)
        carries=[]
        while len(current)>=3:
            aa,bb,zz=current[-3:];del current[-3:]
            if basis=='u2':low,carry=full_adder(c,aa,bb,zz)
            else:
                from store import best_circuit
                low,carry=c.compose(best_circuit('sum','b2',3),[aa,bb,zz])
            current.append(low);carries.append(carry)
            record('fa',[aa,bb,zz],[low,carry],2**level)
        if len(current)==2:
            ins=list(current)
            low,carry=(half_adder(c,*current) if basis=='u2' else
                       (c.XOR(*current),c.AND(*current)))
            current=[low];carries.append(carry)
            record('ha',ins,[low,carry],2**level)
        outputs.append(current[0] if current else 0);tokens=following;singles=carries
    c.outputs=outputs
    if audit:
        assert verify_trace(c,encoding,trace)
        if trace_path is not None:
            Path(trace_path).write_text(json.dumps(dict(encoding=encoding,circuit=ser(c),trace=trace),indent=2)+'\n')
    return c.cleanup()


def search_task(task,folder):
    encoding=tuple(task['encoding']);rows=list(macro_rows(encoding));prep=deser(task['preparation'])
    width,maximum=dimensions(encoding)
    assert prep.n==maximum and len(prep.outputs)==width and check_rows(prep,preparation_rows(encoding))
    assert task['basis']!='u2' or prep.is_aig()
    method=task.get('method','sat')
    if method=='sat' and 'prefix_circuit' in task:
        from encoded_prefix import search
        status,c=search(rows,deser(task['prefix_circuit']),task['gates'],task['basis'],
                        task['budget'],task.get('fixed_outputs',1))
        if status!=SAT:return dict(status=status,prefix_restriction_only=True)
    elif method=='sat':
        status,c0=synth(2+2*width,1+width,[(xs+(0,),ys) for xs,ys in rows],task['gates'],task['basis'],
                        timeout=task['budget'],first_gate_pair=task.get('first_gate_pair'),
                        first_gate_tt=task.get('first_gate_tt'))
        if status!=SAT:return dict(status=status)
        c=XAIG(1+2*width);c.outputs=c.compose(c0,c.inputs()+[0]);c=c.cleanup()
    else:
        import tools
        seed=deser(task['seed_circuit'])
        assert check_rows(seed,rows) and (task['basis']!='u2' or seed.is_aig())
        if method=='eslim':
            c=tools.eslim(seed,task['basis'],T=task['budget'],seed=task.get('seed',0),
                          timeout=2*task['budget']+20)
        elif method=='abc' and task['basis']=='u2':
            c=tools.abc_u2(seed,script='deepfast',T=task['budget'],seed=task.get('seed',0),
                           timeout=task['budget']+30)
        elif method=='ci':
            c=tools.circuit_improvement(seed,task['basis'],T=task['budget'],timeout=2*task['budget']+20)
        else:raise ValueError(method)
        if c is None:return dict(status='tool_no_output')
        c=c.cleanup()
    assert check_rows(c,rows) and (task['basis']!='u2' or c.is_aig())
    coefficient=Fraction(prep.size()+c.size(),maximum);baseline=Fraction(9,2) if task['basis']=='b2' else Fraction(7)
    result=dict(status='wide_verified',solver_status=SAT,size=c.size(),circuit=ser(c),
                coefficient=str(coefficient),uniform_bound_beaten=coefficient<baseline,
                every_input_code_checked=True,valid_input_assignments=len(rows),token_bits=width,maximum=maximum)
    if coefficient<baseline:
        from spec import spec
        from verify import check_bdd
        found=folder.parent.parent/'found'/('wide_'+folder.name);found.mkdir(parents=True,exist_ok=True)
        checks=[]
        for n in list(range(1,32))+[40,63,64,127]:
            family=build_sum(n,encoding,prep,c,task['basis'],audit=True,
                             trace_path=found/('sum_n%d.proof.json'%n))
            if n<=18:assert check_bdd(family,spec('sum',n))[0],n
            assert task['basis']!='u2' or family.is_aig()
            checks.append(dict(n=n,exact_local_cone_and_integer_certificate=True,full_bdd=n<=18))
            write_bench(family,str(found/('sum_%s_n%d_size%d.bench'%(task['basis'],n,family.size()))))
        (found/'certificate.json').write_text(json.dumps(dict(task=task,result=result,family_checks=checks,
            proof='util/encoded_wide.md',literature_novelty_established=False),indent=2)+'\n')
    return result


def make_tasks(budget=120):
    tasks=[]
    for encoding,(masks,prep0) in linear_preparations().items():
        for basis in ('b2','u2'):
            prep=prep0 if basis=='b2' else xor_to_and(prep0)
            assert check_rows(prep,preparation_rows(encoding))
            gates=(13 if basis=='b2' else 20)-prep.size()
            tasks.append(dict(kind='sum_opt',wide_tokens=True,encoding=encoding,n=7,basis=basis,
                preparation=ser(prep),row_masks=masks,gates=gates,budget=budget,priority=185,
                attempt=0,campaign='three-wire-redundant-triples',conditional_coefficient=str(Fraction(prep.size()+gates,3))))
    return tasks


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tasks-out',type=Path)
    p.add_argument('--verify-proof',type=Path);p.add_argument('--budget',type=int,default=120);a=p.parse_args()
    if a.verify_proof:
        c=replay_proof(a.verify_proof);print('Exact SUM certificate verified:',c.n,'inputs,',c.size(),'gates')
    else:
        if a.tasks_out is None:p.error('--tasks-out or --verify-proof is required')
        tasks=make_tasks(a.budget)
        a.tasks_out.write_text(json.dumps(tasks,indent=2)+'\n');print('Wrote',len(tasks),'three-wire targets')
