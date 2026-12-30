"""Discounted paths of double adders with changing count encodings.

Unlike a sequential counter, a weight column has about half as many
tokens as its predecessor. Its macro costs must therefore be discounted,
not averaged as a minimum-mean cycle. See encoded_adders.md.
"""

from fractions import Fraction
from functools import lru_cache
import argparse
import itertools
import json
from math import ceil
from pathlib import Path

from chain import ser,deser
from encoded_adders import (code_bits,preparation_rows,macro_rows,decode_state,
                            build_sum)
from exact import check_rows,synth,SAT
from partial_sum import full_adder
from xaig import XAIG,xor_to_and,write_bench


def binary_decode(c,wires,encoding):
    out=[]
    for bit in range(2):
        tt=''.join(str((s>>bit)&1) if s!=9 else '0' for s in encoding)
        # gate_tt enumerates the first argument as the most significant.
        out.append(c.gate_tt(tt,wires[1],wires[0]))
    return out


def encode_binary(c,wires,encoding):
    maximum=max(s for s in encoding if s!=9)
    return [c.gate_tt(''.join(str((encoding.index(min(s,maximum))>>bit)&1)
                              for s in range(4)),wires[1],wires[0])
            for bit in range(2)]


def fallback_macro(encoding,basis):
    """Always-valid self loop, including the useful raw/MDFA controls."""
    c=XAIG(5);z,a,b,d,e=c.inputs()
    if tuple(encoding)==(0,1,1,2):
        # The two carry outputs need only have the correct total weight.
        if basis=='u2':
            p,q=full_adder(c,z,a,b);p,r=full_adder(c,p,d,e)
        else:
            from store import best_circuit
            fa=best_circuit('sum','b2',3)
            p,q=c.compose(fa,[z,a,b]);p,r=c.compose(fa,[p,d,e])
        c.outputs=[p,q,r]
    elif tuple(encoding)==(0,1,2,1) and basis=='b2':
        # Canonical MDFA code is (x XOR y, x), in that order.
        xy1,x1,xy2,x2=a,b,d,e
        g1=c.XOR(x1,z);g2=c.OR(xy1,g1);g3=c.XOR(xy1,z)
        g4=c.XOR(g2,g3);g5=c.XOR(x2,g3);g6=c.XOR(g3,xy2)
        g7=c.gate_tt('0010',g5,xy2);g8=c.XOR(g2,g7)
        c.outputs=[g6,g8,g4]
    elif tuple(encoding)==(0,2,3,1) and basis=='b2':
        # Encoded triples: first wire means value in {1,2}, second is
        # parity. Cancel the repeated low bit in the high carry test.
        t=c.XOR(b,e);p=c.XOR(t,z);v=c.AND(t,c.XOR(b,z))
        carry=c.XOR(b,v);r=c.XOR(c.XOR(a,d),t)
        c.outputs=[p,c.OR(r,c.XOR(a,v)),c.XOR(r,carry)]
    else:
        aa=binary_decode(c,[a,b],encoding)
        bb=binary_decode(c,[d,e],encoding)
        if basis=='u2':
            p,carry=full_adder(c,z,aa[0],bb[0])
            low,high=full_adder(c,carry,aa[1],bb[1])
        else:
            from store import best_circuit
            fa=best_circuit('sum','b2',3)
            p,carry=c.compose(fa,[z,aa[0],bb[0]])
            low,high=c.compose(fa,[carry,aa[1],bb[1]])
        c.outputs=[p]+encode_binary(c,[low,high],encoding)
    if basis=='u2':c=xor_to_and(c)
    c=c.cleanup()
    assert check_rows(c,list(macro_rows(encoding)))
    assert basis!='u2' or c.is_aig()
    return c


def binary_to_triple_gray():
    """Nine B2 gates from binary triples to the (0,2,3,1) triple code."""
    c=XAIG(5);z,a,b,d,e=c.inputs()
    t=c.XOR(a,d);p=c.XOR(t,z)
    carry=c.OR(c.AND(a,d),c.AND(t,z))
    r=c.XOR(b,e)
    c.outputs=[p,c.OR(r,c.XOR(b,carry)),c.XOR(r,carry)]
    c=c.cleanup()
    assert check_rows(c,list(macro_rows((0,1,2,3),(0,2,3,1))))
    return c


@lru_cache(maxsize=None)
def code_conversion(source,target,basis):
    """Cheapest enumerated direct two-wire recoding, with all aliases allowed."""
    assert set(source)-{9}==set(target)-{9}
    choices=[([i for i,s in enumerate(target) if s==value] if value!=9 else range(4))
             for value in source]
    best=None
    for assignment in itertools.product(*choices):
        c=XAIG(2);lo,hi=c.inputs()
        c.outputs=[c.gate_tt(''.join(str((code>>bit)&1) for code in assignment),hi,lo)
                   for bit in (0,1)]
        if basis=='u2':
            direct=xor_to_and(c)
            # Complement one input before and after expansion. This gives
            # the other three-AND XOR realization, allowing an AND output
            # to share a minterm with either polarity of XOR.
            shifted=XAIG(2);x,y=shifted.inputs()
            shifted.outputs=shifted.compose(c,[x^1,y]);shifted=xor_to_and(shifted)
            alternate=XAIG(2);x,y=alternate.inputs()
            alternate.outputs=alternate.compose(shifted,[x^1,y]);alternate=alternate.cleanup()
            c=min((direct,alternate),key=lambda obj:obj.size())
        c=c.cleanup()
        if best is None or c.size()<best.size():best=c
    rows=[(code_bits(code),frozenset(code_bits(i) for i,s in enumerate(target) if s==value))
          for code,value in enumerate(source) if value!=9]
    assert check_rows(best,rows) and (basis!='u2' or best.is_aig())
    return best


@lru_cache(maxsize=4)
def fallback_graph(basis,q):
    """Checked bridges from explicit recoding around known self-loop macros."""
    from encoded_adders import encodings
    es=encodings(q);self_loops={e:fallback_macro(e,basis) for e in es};edges={}
    for source in es:
        for target in es:
            best=None
            for middle,macro in self_loops.items():
                c=XAIG(5);z,a,b,d,e=c.inputs()
                conv=code_conversion(source,middle,basis)
                aa=c.compose(conv,[a,b]);bb=c.compose(conv,[d,e])
                p,*ww=c.compose(macro,[z]+aa+bb)
                c.outputs=[p]+c.compose(code_conversion(middle,target,basis),ww)
                c=c.cleanup()
                if best is None or c.size()<best.size():best=c
            assert check_rows(best,list(macro_rows(source,target)))
            assert basis!='u2' or best.is_aig()
            edges[(source,target)]=best
    if q==3 and basis=='b2':
        key=((0,1,2,3),(0,2,3,1));c=binary_to_triple_gray()
        if c.size()<edges[key].size():edges[key]=c
    return edges


def discounted_routes(encodings,edges,depth=16):
    """Exact costs of finite prefixes ending in a verified self loop.

    Returned routes need not be globally best; every returned rational
    value is an achieved upper bound, sufficient for a positive certificate.
    """
    values={}
    for e in encodings:
        key=(tuple(e),tuple(e))
        if key in edges:
            values[tuple(e)]=(Fraction(edges[key].size()),[key])
    for _ in range(depth):
        new=dict(values)
        for (source,target),macro in edges.items():
            if target not in values:continue
            tail,path=values[target]
            value=(macro.size()+tail)/2
            if source not in new or value<new[source][0]:
                new[source]=(value,[(source,target)]+path)
        values=new
    return values


def periodic_route(path,edges):
    """Best explicit prefix+cycle obtained by closing a repeated path state."""
    states=[path[0][0]]+[target for _,target in path]
    best=None
    for end in range(1,len(states)):
        for start in range(end):
            if states[start]!=states[end]:continue
            period=end-start
            cost=sum((Fraction(edges[path[j]].size(),2**(j-start+1))
                      for j in range(start,end)),Fraction(0))
            cost/=1-Fraction(1,2**period)
            for j in range(start-1,-1,-1):cost=(edges[path[j]].size()+cost)/2
            candidate=(cost,end,start)
            if best is None or candidate<best:best=candidate
    assert best is not None,'finite routes must end in a self loop'
    value,end,start=best
    return value,path[:end],start


def search_task(task,folder):
    source,target=task['source_encoding'],task['target_encoding']
    rows=list(macro_rows(source,target))
    if 'prefix_circuit' in task:
        from encoded_prefix import search
        status,c=search(rows,deser(task['prefix_circuit']),task['gates'],task['basis'],
                        task['budget'],task.get('fixed_outputs',1))
        result=dict(status=status,prefix_restriction_only=True)
        if status==SAT:result.update(size=c.size(),circuit=ser(c))
        return result
    method=task.get('method','sat')
    if method=='sat':
        prefix=task.get('xor_prefix',[])
        assert not prefix or task['basis']=='b2'
        expanded=[]
        for xs,ys in rows:
            inputs=list(xs)
            for a,b in prefix:
                assert 0<=a<len(inputs) and 0<=b<len(inputs) and a!=b
                inputs.append(inputs[a]^inputs[b])
            expanded.append((tuple(inputs)+(0,),ys))
        status,c0=synth(6+len(prefix),3,expanded,task['gates']-len(prefix),
                        task['basis'],timeout=task['budget'],
                        first_gate_pair=task.get('first_gate_pair'),
                        first_gate_tt=task.get('first_gate_tt'))
        if status==SAT:
            c=XAIG(5);inputs=c.inputs()
            for a,b in prefix:inputs.append(c.XOR(inputs[a],inputs[b]))
            c.outputs=c.compose(c0,inputs+[0]);c=c.cleanup()
    else:
        import tools
        seed=deser(task['seed_circuit'])
        assert check_rows(seed,rows) and (task['basis']!='u2' or seed.is_aig())
        if method=='eslim':
            c=tools.eslim(seed,task['basis'],T=task['budget'],seed=task['seed'],
                          timeout=2*task['budget']+20)
        elif method=='abc' and task['basis']=='u2':
            c=tools.abc_u2(seed,script='deepfast',T=task['budget'],seed=task['seed'],
                           timeout=task['budget']+30)
        else:raise ValueError(method)
        status=SAT if c is not None else 'tool_no_output'
    result={'status':status}
    if status==SAT:
        c=c.cleanup()
        assert check_rows(c,rows) and (task['basis']!='u2' or c.is_aig())
        result.update(size=c.size(),circuit=ser(c))
        if all(l>1 for l in c.outputs):write_bench(c,str(folder/'macro.bench'))
    return result


def checked_graphs(run):
    """Return preparations and edges only after every valid code is checked."""
    from encoded_adders import encodings
    records={}
    queue=run/'queue.json'
    for entry in (json.loads(queue.read_text()) if queue.exists() else []):
        task=entry['task']
        if task.get('kind') not in ('encoded_adder','encoded_layer'):continue
        group=(task['basis'],max(s for s in task.get('encoding',task.get('source_encoding')) if s!=9))
        records.setdefault(group,[]).append((task,{}))
    for path in (run/'jobs').glob('*/result.json'):
        result=json.loads(path.read_text());task=result.get('task',{})
        if task.get('kind') not in ('encoded_adder','encoded_layer'):continue
        group=(task['basis'],max(s for s in task.get('encoding',task.get('source_encoding')) if s!=9))
        bucket=records.setdefault(group,[])
        bucket.append((task,result))
    graphs={}
    for (basis,q),items in records.items():
        es=encodings(q)
        edges=dict(fallback_graph(basis,q))
        preps={}
        for task,result in items:
            source=tuple(task.get('encoding',task.get('source_encoding')))
            if 'preparation' in task:
                prep=deser(task['preparation'])
                assert check_rows(prep,preparation_rows(source))
                assert basis!='u2' or prep.is_aig()
                if source not in preps or prep.size()<preps[source].size():preps[source]=prep
            if result.get('status')!=SAT:continue
            target=tuple(task.get('encoding',task.get('target_encoding')))
            c=deser(result['circuit'])
            assert c.size()==result['size'] and check_rows(c,list(macro_rows(source,target)))
            assert basis!='u2' or c.is_aig()
            key=(source,target)
            if key not in edges or c.size()<edges[key].size():edges[key]=c
        graphs[(basis,q)]=(preps,edges)
    return graphs


def analyze(run,write_report=True):
    """Check every used macro, discounted certificate and composed family."""
    from encoded_adders import encodings
    from spec import spec
    from verify import check_bdd
    reports=[]
    for (basis,q),(preps,edges) in checked_graphs(run).items():
        routes=discounted_routes(encodings(q),edges)
        baseline=Fraction(9,2) if basis=='b2' else Fraction(7)
        for e,prep in preps.items():
            _,path=routes[e]
            discounted,path,cycle_start=periodic_route(path,edges)
            coefficient=(prep.size()+discounted)/q
            record={'basis':basis,'maximum':q,'source':e,'preparation_size':prep.size(),
                    'discounted_macro_cost':str(discounted),'coefficient':str(coefficient),
                    'uniform_bound_beaten':coefficient<baseline,
                    'cycle_start':cycle_start,
                    'path':[(a,b,edges[(a,b)].size()) for a,b in path]}
            reports.append(record)
            if coefficient>=baseline:continue
            layers=[(a,b,edges[(a,b)]) for a,b in path]
            found=run/'found'/('layers_%s_q%d_%s' % (basis,q,str(coefficient).replace('/','over')))
            found.mkdir(parents=True,exist_ok=True)
            for n in list(range(2,41))+[63,64,127]:
                c=build_sum(n,e,prep,layers[0][2],basis,layers=layers,cycle_start=cycle_start)
                assert check_bdd(c,spec('sum',n))[0],n
                assert basis!='u2' or c.is_aig()
                write_bench(c,str(found/('sum_%s_n%d_size%d.bench' % (basis,n,c.size()))))
            (found/'certificate.json').write_text(json.dumps({
                'result':record,'preparation':ser(prep),
                'layers':[{'source':a,'target':b,'circuit':ser(c)} for a,b,c in layers],
                'proof':'util/encoded_adders.md: discounted layers; every local relation checked.'},indent=2)+'\n')
    if write_report:(run/'encoded_layers.json').write_text(json.dumps(reports,indent=2)+'\n')
    return reports


def make_tasks(run,budget=60):
    """Reproduce the cross-code campaign from checked queued preparations."""
    from encoded_adders import encodings
    queue=json.loads((run/'queue.json').read_text());preps={}
    for entry in queue:
        task=entry['task']
        if task['kind']=='encoded_adder':
            preps[(task['basis'],tuple(task['encoding']))]=task['preparation']
    tasks=[]
    for (basis,source),serialized in sorted(preps.items()):
        q=max(s for s in source if s!=9);prep=deser(serialized)
        assert check_rows(prep,preparation_rows(source))
        assert basis!='u2' or prep.is_aig()
        baseline=Fraction(9,2) if basis=='b2' else Fraction(7)
        for target in encodings(q):
            if source==target:continue
            tail=fallback_macro(target,basis).size()
            strict=ceil(2*(q*baseline-prep.size())-tail)-1
            gates=max(int(q*baseline-prep.size()),strict)
            if gates<1:continue
            tasks.append(dict(kind='encoded_layer',source_encoding=source,
              target_encoding=target,preparation=serialized,basis=basis,gates=gates,
              budget=budget,priority=205,attempt=0,campaign='discounted-cross-encodings'))
    return tasks


def reachable_limits(initial,edge_costs,depth=16):
    """Finite-prefix budget certificates; no convergence claim is needed.

    Each returned (R,start,path) means that, starting at 'start', a tail
    value below R at this state would beat that start's initial limit.
    Along an edge of cost t the required tail limit becomes 2R-t.
    """
    values={e:(Fraction(r),e,[]) for e,r in initial.items()}
    for _ in range(depth):
        new=dict(values)
        for (source,target),cost in edge_costs.items():
            if source not in values:continue
            limit,start,path=values[source]
            candidate=2*limit-cost
            if target not in new or candidate>new[target][0]:
                new[target]=(candidate,start,path+[(source,target,cost)])
        values=new
    return values


def adaptive_tasks(run,budget=600):
    """Relevant bridges after finite checked prefixes and discounted tails."""
    from encoded_adders import encodings
    reports=analyze(run,write_report=False)
    values={(x['basis'],tuple(x['source'])):Fraction(x['discounted_macro_cost']) for x in reports}
    tail_records={(x['basis'],tuple(x['source'])):x for x in reports}
    queue=json.loads((run/'queue.json').read_text());preps={};previous={}
    for entry in queue:
        task=entry['task']
        if task['kind'] not in ('encoded_adder','encoded_layer'):continue
        source=tuple(task.get('encoding',task.get('source_encoding')))
        target=tuple(task.get('encoding',task.get('target_encoding')))
        basis=task['basis']
        if ((basis,source) not in preps or
            deser(task['preparation']).size()<deser(preps[(basis,source)]).size()):
            preps[(basis,source)]=task['preparation']
        key=(basis,source,target)
        previous[key]=max(previous.get(key,-1),task['gates'])
    limits={};known={}
    for (basis,q),(prepared,edges) in checked_graphs(run).items():
        if any(x['basis']==basis and x['maximum']==q and x['uniform_bound_beaten'] for x in reports):
            continue  # First verify and promote the already achieved improvement.
        baseline=Fraction(9,2) if basis=='b2' else Fraction(7)
        initial={e:q*baseline-c.size() for e,c in prepared.items()}
        propagated=reachable_limits(initial,{key:c.size() for key,c in edges.items()})
        limits.update({(basis,e):value for e,value in propagated.items()})
        known.update({(basis,source,target):c.size() for (source,target),c in edges.items()})
    tasks=[]
    for (basis,source),serialized in sorted(preps.items()):
        q=max(s for s in source if s!=9)
        if (basis,source) not in limits:continue
        limit,start,prefix=limits[(basis,source)]
        for target in encodings(q):
            tail=values.get((basis,target),Fraction(fallback_macro(target,basis).size()))
            gates=min(ceil(2*limit-tail)-1,known[(basis,source,target)]-1)
            if gates<1 or gates<=previous.get((basis,source,target),-1):continue
            task=dict(kind='encoded_layer',source_encoding=source,target_encoding=target,
              preparation=serialized,basis=basis,gates=gates,budget=budget,priority=190,
              attempt=0,campaign='adaptive-reachable-discounted-bridge',certified_tail_value=str(tail),
              reachable_limit=str(limit),prefix_start=start,checked_prefix=prefix)
            record=tail_records.get((basis,target))
            if record is not None:
                task.update(checked_tail=record['path'],tail_cycle_start=record['cycle_start'])
            if source==(0,1,1,2):task['first_gate_pair']=[0,1]
            tasks.append(task)
    return tasks


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--tasks-out',type=Path)
    parser.add_argument('--budget',type=int,default=60)
    parser.add_argument('--adaptive',action='store_true')
    args=parser.parse_args()
    if args.tasks_out:
        assert args.budget>0
        tasks=(adaptive_tasks if args.adaptive else make_tasks)(args.run,args.budget)
        args.tasks_out.write_text(json.dumps(tasks,indent=2)+'\n')
        print('Wrote',len(tasks),'targets to',args.tasks_out)
    else:print(json.dumps(analyze(args.run),indent=2))
