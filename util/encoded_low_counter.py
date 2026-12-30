"""Critical-cost saturated counters for joint OR/THR2.

A checked k-input self transition of cost 2k would replace the square-root
remainder of the auxiliary circuit by O(1). This is a target, not a result.
"""

import argparse
from fractions import Fraction
from functools import lru_cache
import itertools
import json
from pathlib import Path

from chain import ser
from encoded_wide_counter import bits, decode, transition_rows, save_family
from exact import check_rows, synth, SAT
from verify import check_bdd
from xaig import XAIG, write_bench


@lru_cache(maxsize=None)
def transforms(width):
    return tuple(tuple(sum(((code>>perm[j])&1)<<j for j in range(width))^mask
                       for code in range(2**width))
                 for perm in itertools.permutations(range(width))
                 for mask in range(2**width))


def canonical(encoding):
    width=(len(encoding)-1).bit_length()
    assert len(encoding)==2**width
    return min(tuple(encoding[i] for i in t) for t in transforms(width))


def encodings(width, total=False):
    symbols=(0,1,2) if total else (0,1,2,9)
    return sorted({canonical(e) for e in itertools.product(symbols,repeat=2**width)
                   if {0,1,2}<=set(e)})


def build_joint(n, encoding, k, macro):
    width=(len(encoding)-1).bit_length()
    assert n>=1 and macro.n==width+k and len(macro.outputs)==width
    c=XAIG(n);state=list(bits(encoding.index(0),width))
    for start in range(0,n,k):
        xs=[c.input(j+1) if j<n else 0 for j in range(start,start+k)]
        state=c.compose(macro,state+xs)
    c.outputs=[decode(c,state,encoding,{1,2}),decode(c,state,encoding,{2})]
    return c.cleanup()


def verify_family(encoding,k,macro,basis,folder,ns=None):
    width=(len(encoding)-1).bit_length()
    assert check_rows(macro,list(transition_rows(encoding,2,k)))
    assert basis!='u2' or macro.is_aig()
    checks=[]
    for n in ns or list(range(1,81))+[127,128,255,256]:
        c=build_joint(n,encoding,k,macro)
        tables=[[int(s>=j) for s in range(n+1)] for j in (1,2)]
        assert check_bdd(c,tables)[0],n
        assert basis!='u2' or c.is_aig()
        assert c.size()<=macro.size()*((n+k-1)//k)+2*(width*2**width-1)
        save_family(c,folder/('joint12_%s_n%d_size%d.bench'%(basis,n,c.size())))
        checks.append(dict(n=n,full_bdd=True))
    return checks


def search_task(task,folder):
    encoding=tuple(task['encoding']);k=task['k'];basis=task['basis']
    width=(len(encoding)-1).bit_length()
    assert width in (2,3) and set(encoding)-{9}=={0,1,2}
    rows=list(transition_rows(encoding,2,k))
    status,c0=synth(width+k+1,width,[(xs+(0,),ys) for xs,ys in rows],
                    task['gates'],basis,timeout=task['budget'])
    if status!=SAT:return dict(status=status)
    c=XAIG(width+k);c.outputs=c.compose(c0,c.inputs()+[0]);c=c.cleanup()
    assert check_rows(c,rows) and (basis!='u2' or c.is_aig())
    ratio=Fraction(c.size(),k)
    result=dict(status='low_counter_verified',solver_status=SAT,size=c.size(),circuit=ser(c),
                ratio=str(ratio),uniform_bound_beaten=ratio<=2,
                improvement_kind='bounded_remainder' if ratio==2 else 'linear' if ratio<2 else None,
                every_valid_state_and_input_checked=True,valid_transition_rows=len(rows))
    if ratio>2:return result
    found=folder.parent.parent/'found'/('low_counter_'+folder.name)
    found.mkdir(parents=True,exist_ok=True)
    # Preserve the completely checked local witness before family checks.
    (found/'block.json').write_text(json.dumps(dict(task=task,result=result),indent=2)+'\n')
    checks=verify_family(encoding,k,c,basis,found)
    (found/'certificate.json').write_text(json.dumps(dict(task=task,result=result,family_checks=checks,
        proof='util/encoded_low_counter.md',literature_novelty_established=False),indent=2)+'\n')
    return result


def make_tasks():
    out=[]
    for width,total,ks in ((2,False,(1,2,3,4)),(3,True,(1,2))):
        for encoding in encodings(width,total):
            for k in ks:
                for basis in ('b2','u2'):
                    out.append(dict(kind='counter',low_counter=True,encoding=encoding,k=k,basis=basis,
                        gates=2*k,budget=10 if k==1 else 20 if k==2 else 45,
                        priority=194 if k==2 else 193 if k==1 else 192,
                        attempt=2,campaign='critical-joint-or-threshold2-counters',state_width=width,
                        conditional_result='jointOR/THR2<=2n+O(1); not achieved until verified SAT'))
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tasks-out',type=Path,required=True)
    a=p.parse_args();tasks=make_tasks()
    a.tasks_out.write_text(json.dumps(tasks,indent=2)+'\n')
    print('Wrote',len(tasks),'critical-cost low-counter targets')
