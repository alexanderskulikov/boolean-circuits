"""Mixed-input arithmetic macros and their checked all-n SUM construction.

Different encodings A and B may enter the same first-column macro.
With preparation costs a,b, macro cost t and a checked discounted C-tail V,
the uniform coefficient is (a+b+t+V)/(2q). See encoded_mixed.md.
"""

import argparse
from fractions import Fraction
from functools import lru_cache
import itertools
import json
from math import ceil
from pathlib import Path

from chain import ser,deser
from encoded_adders import allowed_codes,code_bits,decode_state,preparation_rows
from encoded_layers import (checked_graphs,code_conversion,fallback_macro,
                            discounted_routes,periodic_route)
from exact import SAT,check_rows,synth
from partial_sum import half_adder,full_adder
from xaig import XAIG,write_bench


def mixed_rows(a,b,target):
    assert set(a)-{9}==set(b)-{9}==set(target)-{9}
    for ca,sa in enumerate(a):
        if sa==9:continue
        for cb,sb in enumerate(b):
            if sb==9:continue
            for z in (0,1):
                total=sa+sb+z
                yield ((z,)+code_bits(ca)+code_bits(cb),
                       frozenset((total%2,)+code for code in allowed_codes(target,total//2)))


@lru_cache(maxsize=None)
def mixed_fallback(a,b,target,basis):
    from encoded_adders import encodings
    q=max(s for s in a if s!=9);best=None
    for middle in encodings(q):
        c=XAIG(5);z,a0,a1,b0,b1=c.inputs()
        aa=c.compose(code_conversion(a,middle,basis),[a0,a1])
        bb=c.compose(code_conversion(b,middle,basis),[b0,b1])
        p,*w=c.compose(fallback_macro(middle,basis),[z]+aa+bb)
        c.outputs=[p]+c.compose(code_conversion(middle,target,basis),w);c=c.cleanup()
        if best is None or c.size()<best.size():best=c
    assert check_rows(best,list(mixed_rows(a,b,target)))
    assert basis!='u2' or best.is_aig()
    return best


def build_sum(n,a,b,prep_a,prep_b,macro,target,layers,cycle_start,basis):
    """One mixed bottom column followed by verified ordinary code layers."""
    assert n>=1
    q=max(s for s in a if s!=9);c=XAIG(n);xs=c.inputs();width=2*q
    xs+= [0]*((-n)%width)
    single=0;pairs=[]
    for i in range(0,len(xs),width):
        aa=c.compose(prep_a,xs[i:i+q]);bb=c.compose(prep_b,xs[i+q:i+width])
        single,*token=c.compose(macro,[single]+aa+bb);pairs.append(token)
    outputs=[single];singles=[];encoding=tuple(target)
    for level in range(1,n.bit_length()):
        j=level-1
        index=j if j<len(layers) else cycle_start+(j-cycle_start)%(len(layers)-cycle_start)
        source,nxt,block=layers[index];assert tuple(source)==encoding
        single=singles.pop() if singles else 0;next_pairs=[]
        while len(pairs)>=2:
            aa,bb=pairs[-2:];del pairs[-2:]
            single,*token=c.compose(block,[single]+list(aa)+list(bb));next_pairs.append(token)
        current=singles+[single]
        if pairs:
            for threshold in range(1,q+1):
                bit=0
                for value in range(threshold,q+1):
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
    # All unconsumed higher values are zero: the preserved nonnegative sum
    # is at most n, including the zero-padded bottom groups.
    c.outputs=outputs
    return c.cleanup()


def tail_data(task):
    from encoded_adders import macro_rows
    layers=[]
    for item in task['tail_layers']:
        a,b=tuple(item['source']),tuple(item['target']);c=deser(item['circuit'])
        assert check_rows(c,list(macro_rows(a,b)))
        assert task['basis']!='u2' or c.is_aig()
        if layers:assert layers[-1][1]==a
        layers.append((a,b,c))
    start=task['tail_cycle_start'];assert 0<=start<len(layers)
    assert layers[0][0]==tuple(task['target_encoding']) and layers[-1][1]==layers[start][0]
    period=len(layers)-start
    value=sum((Fraction(layers[j][2].size(),2**(j-start+1)) for j in range(start,len(layers))),Fraction(0))
    value/=1-Fraction(1,2**period)
    for j in range(start-1,-1,-1):value=(layers[j][2].size()+value)/2
    assert value==Fraction(task['tail_value'])
    return layers,start,value


def certify(task,result,folder):
    from spec import spec
    from verify import check_bdd
    a,b,target=(tuple(task[k]) for k in ('source_encoding','other_source_encoding','target_encoding'))
    pa,pb=deser(task['preparation']),deser(task['other_preparation']);macro=deser(result['circuit'])
    assert check_rows(pa,preparation_rows(a)) and check_rows(pb,preparation_rows(b))
    assert task['basis']!='u2' or (pa.is_aig() and pb.is_aig() and macro.is_aig())
    layers,start,value=tail_data(task);q=max(s for s in a if s!=9)
    coefficient=Fraction(pa.size()+pb.size()+macro.size()+value,2*q)
    baseline=Fraction(9,2) if task['basis']=='b2' else Fraction(7)
    result.update(coefficient=str(coefficient),uniform_bound_beaten=coefficient<baseline)
    if coefficient>=baseline:return
    found=folder.parent.parent/'found'/('mixed_'+folder.name);found.mkdir(parents=True,exist_ok=True)
    for n in list(range(1,41))+[63,64,127]:
        c=build_sum(n,a,b,pa,pb,macro,target,layers,start,task['basis'])
        assert check_bdd(c,spec('sum',n))[0],n
        assert task['basis']!='u2' or c.is_aig()
        write_bench(c,str(found/('sum_%s_n%d_size%d.bench'%(task['basis'],n,c.size()))))
    (found/'certificate.json').write_text(json.dumps({'task':task,'result':result,
        'proof':'util/encoded_mixed.md: one mixed bottom column and a checked discounted tail',
        'literature_novelty_established':False},indent=2)+'\n')


def search_task(task,folder):
    a,b,target=(task[k] for k in ('source_encoding','other_source_encoding','target_encoding'))
    rows=list(mixed_rows(a,b,target))
    status,c0=synth(6,3,[(xs+(0,),ys) for xs,ys in rows],task['gates'],task['basis'],
                    timeout=task['budget'],first_gate_pair=task.get('first_gate_pair'),
                    first_gate_tt=task.get('first_gate_tt'))
    if status!=SAT:return {'status':status}
    c=XAIG(5);c.outputs=c.compose(c0,c.inputs()+[0]);c=c.cleanup()
    assert check_rows(c,rows) and (task['basis']!='u2' or c.is_aig())
    # A distinct verified status keeps older homogeneous analyzers from
    # interpreting these unequal-input macros as homogeneous edges.
    result=dict(status='mixed_verified',solver_status=SAT,size=c.size(),circuit=ser(c),every_input_code_checked=True)
    certify(task,result,folder)
    return result


def make_tasks(run,budget=30):
    previous={}
    for entry in json.loads((run/'queue.json').read_text()):
        t=entry['task']
        if not t.get('mixed_inputs'):continue
        key=(t['basis'],tuple(t['source_encoding']),tuple(t['other_source_encoding']),tuple(t['target_encoding']))
        previous[key]=max(previous.get(key,-1),t['gates'])
    tasks=[]
    for (basis,q),(preps,edges) in checked_graphs(run).items():
        routes=discounted_routes(preps,edges);baseline=Fraction(9,2) if basis=='b2' else Fraction(7)
        for a,b in itertools.combinations(sorted(preps),2):
            for target in preps:
                value,path,start=periodic_route(routes[target][1],edges)
                gates=ceil(2*q*baseline-preps[a].size()-preps[b].size()-value)-1
                gates=min(gates,mixed_fallback(a,b,target,basis).size()-1)
                if gates<1 or gates<=previous.get((basis,a,b,target),-1):continue
                cheap=min(preps[a].size(),preps[b].size())==0
                tasks.append(dict(kind='encoded_layer',mixed_inputs=True,source_encoding=a,
                    other_source_encoding=b,target_encoding=target,preparation=ser(preps[a]),
                    other_preparation=ser(preps[b]),basis=basis,gates=gates,budget=3*budget if cheap else budget,
                    priority=193 if cheap and basis=='b2' else 194 if cheap else 198,attempt=0,
                    campaign='mixed-input-first-column',tail_value=str(value),tail_cycle_start=start,
                    tail_layers=[dict(source=s,target=t,circuit=ser(edges[s,t])) for s,t in path]))
    return tasks


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True)
    p.add_argument('--tasks-out',type=Path,required=True);p.add_argument('--budget',type=int,default=30)
    args=p.parse_args();tasks=make_tasks(args.run,args.budget)
    args.tasks_out.write_text(json.dumps(tasks,indent=2)+'\n');print('Wrote',len(tasks),'mixed targets')
