"""Three q2 tokens into one q3 token: a conditional SUM prefix search.

This changes token capacity at the bottom column. All local aliases are
checked; the subsequent q3 discounted tail has its own checked certificate.
See encoded_batch.md for the all-n proof and gate accounting.
"""

import argparse
from fractions import Fraction
import hashlib
import itertools
import json
from math import ceil
from pathlib import Path

from chain import ser,deser
from encoded_adders import allowed_codes,code_bits,decode_state,preparation_rows
from encoded_layers import checked_graphs,discounted_routes,periodic_route,encode_binary
from encoded_mixed import tail_data
from exact import SAT,check_rows,synth
from partial_sum import full_adder,half_adder
from xaig import XAIG,write_bench,xor_to_and


def batch_rows(source,target):
    assert set(source)-{9}=={0,1,2} and set(target)-{9}=={0,1,2,3}
    valid=[(code,state) for code,state in enumerate(source) if state!=9]
    for entries in itertools.product(valid,repeat=3):
        codes,states=zip(*entries)
        for z in (0,1):
            total=sum(states)+z
            yield ((z,)+tuple(bit for code in codes for bit in code_bits(code)),
                   frozenset((total%2,)+code for code in allowed_codes(target,total//2)))


def fallback(source,target,basis):
    from store import best_circuit
    c=XAIG(7);z=c.input(1);ordinary=[z]
    for index in range(3):
        wires=c.inputs()[1+2*index:3+2*index]
        ordinary.extend([c.OR(decode_state(c,wires,source,1),decode_state(c,wires,source,2)),
                         decode_state(c,wires,source,2)])
    p,lo,hi=c.compose(best_circuit('sum',basis,7),ordinary)
    c.outputs=[p]+encode_binary(c,[lo,hi],target)
    if basis=='u2':c=xor_to_and(c)
    c=c.cleanup()
    assert check_rows(c,list(batch_rows(source,target)))
    assert basis!='u2' or c.is_aig()
    return c


def build_sum(n,source,prep,macro,target,layers,cycle_start,basis):
    assert n>=1
    c=XAIG(n);xs=c.inputs()+[0]*((-n)%6)
    single=0;pairs=[]
    for i in range(0,len(xs),6):
        tokens=[c.compose(prep,xs[i+j:i+j+2]) for j in (0,2,4)]
        single,*token=c.compose(macro,[single]+[w for t in tokens for w in t])
        pairs.append(token)
    outputs=[single];singles=[];encoding=tuple(target)
    for level in range(1,n.bit_length()):
        j=level-1
        index=j if j<len(layers) else cycle_start+(j-cycle_start)%(len(layers)-cycle_start)
        current_source,nxt,block=layers[index];assert tuple(current_source)==encoding
        single=singles.pop() if singles else 0;next_pairs=[]
        while len(pairs)>=2:
            aa,bb=pairs[-2:];del pairs[-2:]
            single,*token=c.compose(block,[single]+list(aa)+list(bb));next_pairs.append(token)
        current=singles+[single]
        if pairs:
            for threshold in (1,2,3):
                bit=0
                for value in range(threshold,4):
                    bit=c.OR(bit,decode_state(c,pairs[0],encoding,value))
                current.append(bit)
        carries=[]
        while len(current)>=3:
            aa,bb,dd=current[-3:];del current[-3:]
            if basis=='u2':low,carry=full_adder(c,aa,bb,dd)
            else:
                from store import best_circuit
                low,carry=c.compose(best_circuit('sum','b2',3),[aa,bb,dd])
            current.append(low);carries.append(carry)
        if len(current)==2:
            low,carry=(half_adder(c,*current) if basis=='u2' else
                       (c.XOR(*current),c.AND(*current)))
            current=[low];carries.append(carry)
        outputs.append(current[0] if current else 0)
        pairs=next_pairs;singles=carries;encoding=tuple(nxt)
    c.outputs=outputs
    return c.cleanup()


def certify(task,result,folder,ns=None):
    from spec import spec
    from verify import check_bdd
    source,target=tuple(task['source_encoding']),tuple(task['target_encoding'])
    prep,macro=deser(task['preparation']),deser(result['circuit']);basis=task['basis']
    assert check_rows(prep,preparation_rows(source))
    assert check_rows(macro,list(batch_rows(source,target)))
    assert basis!='u2' or (prep.is_aig() and macro.is_aig())
    layers,start,value=tail_data(task)
    coefficient=(3*prep.size()+macro.size()+value)/6
    baseline=Fraction(9,2) if basis=='b2' else Fraction(7)
    result.update(coefficient=str(coefficient),uniform_bound_beaten=coefficient<baseline,
                  implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    if coefficient>=baseline and ns is None:return
    found=(folder.parent.parent/'found'/('batch_'+folder.name) if ns is None else folder)
    found.mkdir(parents=True,exist_ok=True)
    (found/'block.json').write_text(json.dumps(dict(task=task,result=result),indent=2)+'\n')
    checks=[]
    for n in ns or list(range(1,41))+[63,64,127]:
        c=build_sum(n,source,prep,macro,target,layers,start,basis)
        assert check_bdd(c,spec('sum',n))[0],n
        assert basis!='u2' or c.is_aig()
        write_bench(c,str(found/('sum_%s_n%d_size%d.bench'%(basis,n,c.size()))))
        checks.append(dict(n=n,full_bdd=True))
    (found/'certificate.json').write_text(json.dumps(dict(task=task,result=result,
        family_checks=checks,proof='util/encoded_batch.md',literature_novelty_established=False),indent=2)+'\n')


def search_task(task,folder):
    source,target=task['source_encoding'],task['target_encoding']
    rows=list(batch_rows(source,target))
    status,c0=synth(8,3,[(xs+(0,),ys) for xs,ys in rows],task['gates'],task['basis'],
                    timeout=task['budget'])
    if status!=SAT:return dict(status=status)
    c=XAIG(7);c.outputs=c.compose(c0,c.inputs()+[0]);c=c.cleanup()
    assert check_rows(c,rows) and (task['basis']!='u2' or c.is_aig())
    result=dict(status='batch_verified',solver_status=SAT,size=c.size(),circuit=ser(c),
                every_input_code_checked=True,valid_transition_rows=len(rows))
    certify(task,result,folder)
    return result


def make_tasks(run,budget=60):
    graphs=checked_graphs(run);tasks=[]
    known={(t['basis'],tuple(t['source_encoding']),tuple(t['target_encoding']),t['gates'])
           for entry in json.loads((run/'queue.json').read_text())
           if (t:=entry['task']).get('batch_tokens')}
    for basis in ('b2','u2'):
        preps,_=graphs[(basis,2)];targets,edges=graphs[(basis,3)]
        routes=discounted_routes(targets,edges);baseline=Fraction(9,2) if basis=='b2' else Fraction(7)
        for source,prep in sorted(preps.items()):
            for target in sorted(targets):
                value,path,start=periodic_route(routes[target][1],edges)
                seed=fallback(source,target,basis)
                # If this assertion fails, certify the already checked seed
                # before wasting time on a smaller SAT target.
                assert (3*prep.size()+seed.size()+value)/6>=baseline
                gates=min(ceil(6*baseline-3*prep.size()-value)-1,seed.size()-1)
                if gates<1 or (basis,source,target,gates) in known:continue
                tasks.append(dict(kind='sum_opt',batch_tokens=True,source_encoding=source,
                    target_encoding=target,preparation=ser(prep),basis=basis,gates=gates,
                    budget=budget,priority=189,attempt=2,campaign='three-q2-to-q3-prefix',
                    tail_value=str(value),tail_cycle_start=start,
                    conditional_coefficient=str((3*prep.size()+gates+value)/6),
                    tail_layers=[dict(source=s,target=t,circuit=ser(edges[s,t])) for s,t in path]))
    return tasks


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--tasks-out',type=Path,required=True)
    p.add_argument('--budget',type=int,default=60)
    a=p.parse_args();tasks=make_tasks(a.run,a.budget)
    a.tasks_out.write_text(json.dumps(tasks,indent=2)+'\n')
    print('Prepared',len(tasks),'three-token prefix targets; no improved bound claimed')
