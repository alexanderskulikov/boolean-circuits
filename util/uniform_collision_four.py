"""Batch first and second collision flags for EXACT3/THR4.

This improves an explicit all-n integer bound; its linear coefficient4
and square-root/cube-root terms are unchanged. See uniform_collision_four.md.
"""

import argparse
import hashlib
import json
from pathlib import Path

from exact import check_rows
from spec import spec
from store import REPO, best_size, save
from uniform_bounds import or_all, sampled_rows
from uniform_collision import (auxiliary, auxiliary_bound, build as low_build,
                               depth, family_bound as low_bound)
from uniform_multipartite import four_bound
from verify import check_bdd
from xaig import XAIG, write_bench


def plan(n):
    assert n>=1
    counts=[]
    while n>1:
        counts.append(n//2)
        n=(n+1)//2
    return counts


def bound(n,function):
    assert n>=1 and function in ('exact3','threshold4','joint34')
    if n<=2:
        return 0
    counts=plan(n);ell=len(counts);active=sum(m>=2 for m in counts)
    return (2*n-3+sum(auxiliary_bound(m) for m in counts)+max(0,active-1)
            +low_bound(ell,'joint23')+1+(function in ('exact3','joint34')))


def guaranteed_saving(n):
    """Improvement of the former integer recurrence, valid for every n>=5."""
    assert n>=5
    ell=depth(n);d=depth(ell)
    return 2*ell+d-auxiliary_bound(d)


def build(n,function,basis='u2'):
    assert n>=1 and function in ('exact3','threshold4','joint34')
    assert basis in ('b2','u2')
    c=XAIG(n);xs=c.inputs();first=[];second=[]
    while len(xs)>1:
        m=len(xs)//2
        a,b=auxiliary(c,[c.AND(xs[2*i],xs[2*i+1]) for i in range(m)])
        first.append(a);second.append(b)
        if len(xs)==2:
            break
        xs=[c.OR(xs[2*i],xs[2*i+1]) for i in range(m)]+xs[2*m:]
    if first:
        q,r=c.compose(low_build(len(first),'joint23',basis),first)
    else:
        q=r=0
    bad=or_all(c,second)
    threshold=c.OR(r,bad)
    exact=c.AND(q,threshold^1)
    c.outputs=([exact,threshold] if function=='joint34' else
               [exact if function=='exact3' else threshold])
    return c.cleanup()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--install',action='store_true');a=p.parse_args()
    out=Path(REPO)/'work/uniform_collision_four';out.mkdir(parents=True,exist_ok=True)
    target=Path(REPO)/'util/data/uniform_collision_four.json'
    previous=json.loads(target.read_text()).get('improvements',[]) if target.exists() else []
    report=dict(proof='util/uniform_collision_four.md',literature_novelty_established=False,
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        dependency_sha256={name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in ('uniform_bounds.py','uniform_multipartite.py','uniform_collision.py')},
        leading_coefficient_u2=4,
        previous_integer_bound_saving='at least 2ell+d-H(d), ell=ceil(log2n),d=ceil(log2ell), n>=5',
        samples=[],improvements=[],exact_checks=[])
    for basis in ('b2','u2'):
        for n in list(range(1,129))+[255,256,1000,4096]:
            for function in ('exact3','threshold4','joint34'):
                c=build(n,function,basis)
                tables=([spec('exact3',n)[0],spec('threshold4',n)[0]]
                        if function=='joint34' else spec(function,n))
                assert c.size()<=bound(n,function),(n,function,c.size(),bound(n,function))
                assert basis!='u2' or c.is_aig()
                if n<=256:
                    assert check_bdd(c,tables)[0],(basis,function,n)
                    check='full_bdd';report['exact_checks'].append(dict(n=n,basis=basis,function=function))
                else:
                    assert check_rows(c,list(sampled_rows(n,tables))),(basis,function,n)
                    check='sampled'
                if n>=5 and function!='joint34':
                    assert four_bound(n)+(function=='exact3')-bound(n,function)>=guaranteed_saving(n)
                if n in [31,32,50,63,64,127,128,255,256,1000,4096]:
                    name='%s_%s_n%d_size%d.bench'%(function,basis,n,c.size())
                    write_bench(c,str(out/name))
                    report['samples'].append(dict(n=n,basis=basis,function=function,size=c.size(),
                                                  bound=bound(n,function),check=check,file=name))
                if a.install and function!='joint34' and 2<=n<=63:
                    before=best_size(function,basis,n)
                    if before is not None and c.size()<before:
                        assert save(c,function,basis,n,'batched first/second collision flags; uniform_collision_four.md')
                        report['improvements'].append(dict(n=n,basis=basis,function=function,
                                                          old_size=before,size=c.size()))
                    else:
                        report['improvements'].extend(d for d in previous
                            if d['n']==n and d['basis']==basis and d['function']==function
                            and d['size']==c.size()==before)
            if n%16==0:print('Verified collision-four families',basis,'through',n,flush=True)
    target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='exact_checks'},indent=2))


if __name__=='__main__':
    main()
