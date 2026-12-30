"""Search full-range decoder blocks; a saved gate improves a uniform slope.

A width-b block saving s gates gives decoder coefficient2-s/2^b.
See uniform_decoder_search.md. Conditional targets are not achieved bounds.
"""

import argparse
from fractions import Fraction
from functools import lru_cache
import itertools
import json
from pathlib import Path

from chain import ser,deser
from exact import check_rows,synth,SAT
from mdfa_bounds import build_sum as mdfa_sum
from partial_sum import high_sum
from spec import spec
from uniform_sort import binary_to_unary,build_decoder,decoder_bound
from verify import check_bdd
from xaig import XAIG,write_bench


def rows(width):
    n=2**width-1
    return [(tuple((v>>j)&1 for j in range(width)),tuple(int(v>=k) for k in range(1,n+1)))
            for v in range(n+1)]


def seeded_decoder(c,word,n,seed):
    assert len(word)==n.bit_length() and len(seed.outputs)==2**seed.n-1
    if n==0:return []
    if n==2**seed.n-1:return c.compose(seed,word)
    if n==1:return word[:]
    m=n.bit_length();half=1<<(m-1);r=n-half;high=word[-1]
    lo=[c.OR(bit,high) for bit in word[:-1]]
    upper=[c.AND(bit,high) for bit in word[:r.bit_length()]]
    return seeded_decoder(c,lo,half-1,seed)+[high]+seeded_decoder(c,upper,r,seed)


@lru_cache(maxsize=None)
def seeded_bound(n,width,size):
    if n==0:return 0
    if n==2**width-1:return size
    if n==1:return 0
    m=n.bit_length();half=1<<(m-1);r=n-half
    return seeded_bound(half-1,width,size)+(m-1)+seeded_bound(r,width,size)+r.bit_length()


def build_sort(n,basis,seed):
    if basis=='b2':c=mdfa_sum(n);word=c.outputs[:]
    else:c=XAIG(n);word=high_sum(c,c.inputs(),0)
    c.outputs=list(reversed(seeded_decoder(c,word,n,seed)))
    return c.cleanup()


def search_task(task,folder):
    width=task['width'];n=2**width-1;basis=task['basis'];method=task.get('method','sat')
    specification=rows(width)
    if method=='sat':
        status,c0=synth(width+1,n,[(xs+(0,),ys) for xs,ys in specification],
                        task['gates'],basis,timeout=task['budget'],
                        first_gate_pair=task.get('first_gate_pair'),first_gate_tt=task.get('first_gate_tt'))
        if status!=SAT:return dict(status=status,restricted_search_only=bool(
            task.get('first_gate_pair') is not None or task.get('first_gate_tt') is not None))
        c=XAIG(width);c.outputs=c.compose(c0,c.inputs()+[0]);c=c.cleanup()
    else:
        import tools
        initial=build_decoder(n)
        if method=='eslim':
            c=tools.eslim(initial,basis,T=task['budget'],seed=task.get('seed',0),timeout=2*task['budget']+20)
        elif method=='abc' and basis=='u2':
            c=tools.abc_u2(initial,script='deepfast',T=task['budget'],seed=task.get('seed',0),timeout=task['budget']+30)
        elif method=='ci':
            c=tools.circuit_improvement(initial,basis,T=task['budget'],timeout=2*task['budget']+20)
        else:raise ValueError(method)
        if c is None:return dict(status='tool_no_output')
        c=c.cleanup()
    assert check_rows(c,specification) and (basis!='u2' or c.is_aig())
    saving=decoder_bound(n)-c.size();coefficient=Fraction(2)-Fraction(saving,2**width)
    result=dict(status='decoder_verified',solver_status=SAT,size=c.size(),circuit=ser(c),
                saving=saving,decoder_coefficient=str(coefficient),
                sort_coefficient=str((Fraction(9,2) if basis=='b2' else Fraction(7))+coefficient),
                uniform_bound_beaten=saving>0,every_count_word_checked=True)
    if saving<=0:return result
    found=folder.parent.parent/'found'/('decoder_'+folder.name);found.mkdir(parents=True,exist_ok=True)
    # Save the fully checked local witness before additional family tests.
    (found/'block.json').write_text(json.dumps(dict(task=task,result=result),indent=2)+'\n')
    checks=[]
    for inputs in list(range(1,33))+[63,64,127]:
        family=build_sort(inputs,basis,c)
        assert check_bdd(family,spec('sort',inputs))[0],inputs
        assert basis!='u2' or family.is_aig()
        write_bench(family,str(found/('sort_%s_n%d_size%d.bench'%(basis,inputs,family.size()))))
        checks.append(dict(n=inputs,full_bdd=True))
    (found/'certificate.json').write_text(json.dumps(dict(task=task,result=result,family_checks=checks,
        proof='util/uniform_decoder_search.md',literature_novelty_established=False),indent=2)+'\n')
    return result


def make_tasks():
    tasks=[]
    for width in (3,4):
        for basis in ('b2','u2'):
            tasks.append(dict(kind='sum_opt',decoder_search=True,width=width,basis=basis,
                gates=decoder_bound(2**width-1)-1,budget=60 if width==4 else 15,priority=184,
                attempt=0,campaign='full-range-decoder-exact'))
    for width in (3,4,5,6):
        for basis in ('b2','u2'):
            for method in (('eslim','abc','ci') if basis=='u2' else ('eslim','ci')):
                for seed in range(3):
                    tasks.append(dict(kind='sum_opt',decoder_search=True,width=width,basis=basis,
                        gates=decoder_bound(2**width-1)-1,method=method,seed=seed,budget=30,priority=190,
                        attempt=0,campaign='full-range-decoder-optimization'))
    return tasks


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tasks-out',type=Path,required=True)
    a=p.parse_args();tasks=make_tasks();a.tasks_out.write_text(json.dumps(tasks,indent=2)+'\n')
    print('Wrote',len(tasks),'full-range decoder targets')
