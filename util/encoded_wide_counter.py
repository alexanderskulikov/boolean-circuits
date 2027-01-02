"""Four-wire finite-state counters for small thresholds and exact predicates.

Every valid state code, including unused-initially aliases, is checked.
A closed self transition consuming k bits at cost t gives tn/k+O(1).
"""

import argparse
from fractions import Fraction
import itertools
import json
from pathlib import Path

from chain import ser,deser
from exact import synth,SAT,check_rows
from xaig import XAIG,write_bench


def bits(code,width=4):return tuple((code>>j)&1 for j in range(width))


def embeddings(cap):
    """Four distinct nonconstant state functions, normalized at state0.

    Sort columns to quotient wire permutations. These single-code
    embeddings are a selected family, not all redundant encodings.
    """
    out=[]
    for columns in itertools.combinations(range(1,2**cap),4):
        codes=[0]+[sum(((mask>>(state-1))&1)<<j for j,mask in enumerate(columns))
                   for state in range(1,cap+1)]
        if len(set(codes))!=cap+1:continue
        encoding=[9]*16
        for state,code in enumerate(codes):encoding[code]=state
        flips=[(a^b).bit_count() for a,b in zip(codes,codes[1:])]
        out.append((sum(flips),max(flips),columns,tuple(encoding)))
    return [row[-1] for row in sorted(out)]


def weighted_encodings(cap):
    """Closed redundant states from clipped positive weighted wire sums."""
    out=[]
    for weights in itertools.combinations_with_replacement(range(1,cap+1),4):
        encoding=tuple(min(cap,sum(weight*bit for weight,bit in zip(weights,bits(code))))
                       for code in range(16))
        if set(encoding)==set(range(cap+1)):out.append((encoding,weights))
    return out


def transition_rows(encoding,cap,k):
    width=(len(encoding)-1).bit_length()
    assert len(encoding)==2**width and set(encoding)-{9}==set(range(cap+1))
    for code,state in enumerate(encoding):
        if state==9:continue
        for xs in itertools.product((0,1),repeat=k):
            target=min(cap,state+sum(xs))
            yield (bits(code,width)+xs,
                   frozenset(bits(new,width) for new,value in enumerate(encoding) if value==target))


def decode(c,wires,encoding,states):
    out=0
    for code,value in enumerate(encoding):
        if value not in states:continue
        term=1
        for lit,bit in zip(wires,bits(code,len(wires))):term=c.AND(term,lit^(1-bit))
        out=c.OR(out,term)
    return out


def save_family(c,path):
    """The BENCH writer has no constants; retain these small bases as JSON."""
    path=Path(path)
    if any(lit<2 for lit in c.outputs):
        path=path.with_suffix('.json')
        path.write_text(json.dumps(ser(c),indent=2)+'\n')
    else:
        write_bench(c,str(path))
    return path


def build_family(n,encoding,cap,k,macro,function):
    assert n>=1
    width=(len(encoding)-1).bit_length();c=XAIG(n)
    assert macro.n==width+k and len(macro.outputs)==width
    state=list(bits(encoding.index(0),width))
    for start in range(0,n,k):
        xs=[c.input(j+1) if j<n else 0 for j in range(start,start+k)]
        state=c.compose(macro,state+xs)
    threshold=int(function.removeprefix('exact').removeprefix('threshold'))
    states={threshold} if function.startswith('exact') else set(range(threshold,cap+1))
    c.outputs=[decode(c,state,encoding,states)]
    return c.cleanup()


def search_task(task,folder):
    encoding=tuple(task['encoding']);cap=task['cap'];k=task['k'];basis=task['basis']
    width=(len(encoding)-1).bit_length();rows=list(transition_rows(encoding,cap,k))
    status,c0=synth(width+k+1,width,[(xs+(0,),ys) for xs,ys in rows],
                    task['gates'],basis,timeout=task['budget'])
    if status!=SAT:return dict(status=status)
    c=XAIG(width+k);c.outputs=c.compose(c0,c.inputs()+[0]);c=c.cleanup()
    assert check_rows(c,rows) and (basis!='u2' or c.is_aig())
    baseline=Fraction(3) if cap==3 else Fraction(7,2) if basis=='b2' else Fraction(4)
    ratio=Fraction(c.size(),k)
    result=dict(status='wide_counter_verified',solver_status=SAT,size=c.size(),circuit=ser(c),
                ratio=str(ratio),baseline=str(baseline),uniform_bound_beaten=ratio<baseline,
                every_valid_state_and_input_checked=True,valid_transition_rows=len(rows))
    if ratio>=baseline:return result
    from spec import spec
    from verify import check_bdd
    found=folder.parent.parent/'found'/('wide_counter_'+folder.name)
    found.mkdir(parents=True,exist_ok=True);checks=[]
    functions=('exact2','threshold3') if cap==3 else ('exact3','threshold4')
    for function in functions:
        for n in list(range(1,81))+[127,128,255,256]:
            family=build_family(n,encoding,cap,k,c,function)
            assert check_bdd(family,spec(function,n))[0],(function,n)
            assert basis!='u2' or family.is_aig()
            assert family.size()<=c.size()*((n+k-1)//k)+width*2**width-1
            save_family(family,found/('%s_%s_n%d_size%d.bench'%(function,basis,n,family.size())))
            checks.append(dict(function=function,n=n,full_bdd=True))
    (found/'certificate.json').write_text(json.dumps(dict(task=task,result=result,family_checks=checks,
        proof='util/encoded_wide_counter.md',literature_novelty_established=False),indent=2)+'\n')
    return result


def make_tasks(cap4_limit=48,budget=30):
    tasks=[]
    for cap,representations in ((3,embeddings(3)),(4,embeddings(4)[:cap4_limit])):
        for encoding in representations:
            for basis in ('b2','u2'):
                gates=5 if cap==3 else 6 if basis=='b2' else 7
                tasks.append(dict(kind='counter',wide_counter=True,encoding=encoding,cap=cap,k=2,
                    basis=basis,gates=gates,budget=budget,priority=188 if cap==3 else 189,
                    attempt=0,campaign='four-wire-saturated-counters',state_width=4,
                    conditional_coefficient=str(Fraction(gates,2))))
    for cap in (3,4):
        for encoding,weights in weighted_encodings(cap):
            for basis in ('b2','u2'):
                for k in (1,2):
                    gates=(2 if cap==3 else 3) if k==1 else (5 if cap==3 else 6 if basis=='b2' else 7)
                    tasks.append(dict(kind='counter',wide_counter=True,encoding=encoding,cap=cap,k=k,
                        basis=basis,gates=gates,budget=min(budget,15) if k==1 else budget,
                        priority=186 if k==1 else 187,attempt=0,
                        campaign='four-wire-weighted-one-step' if k==1 else 'four-wire-weighted-saturated-counters',
                        state_width=4,weights=weights,conditional_coefficient=str(Fraction(gates,k))))
    return tasks


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tasks-out',type=Path,required=True)
    p.add_argument('--cap4-limit',type=int,default=48);p.add_argument('--budget',type=int,default=30)
    a=p.parse_args();tasks=make_tasks(a.cap4_limit,a.budget)
    a.tasks_out.write_text(json.dumps(tasks,indent=2)+'\n')
    print('Wrote',len(tasks),'four-wire counter targets')
