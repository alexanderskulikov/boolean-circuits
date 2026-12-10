"""Carry-only MDFA addition of a threshold offset, over B2.

All-n majority consequence: 4n+floor(n/2)-5popcount(n)-3nu2(n)+1.
Take its minimum with mdfa_bounds.majority_bound. Proof: mdfa_offset.md.
"""

import argparse
import hashlib
import json
from pathlib import Path

from exact import check_rows
from mdfa_bounds import mdfa,majority_bound as previous_bound,build_majority as previous_build
from spec import spec
from store import REPO,best_size,save
from uniform_bounds import sampled_rows
from verify import check_bdd
from xaig import XAIG,write_bench


def stockmeyer_carry(c,z,token):
    xy,x=token
    if z==0:return c.AND(x,xy^1)
    if z==1:return c.OR(x,xy)
    return c.OR(c.AND(x,xy^1),c.AND(z,xy))


def plus_one_token(c,z,token):
    """floor((token_value+z+1)/2) in the same pair code, in two gates."""
    xy,x=token
    return [c.OR(xy,c.XOR(x,z)),x]


def column_cost(height,constant):
    assert constant in (0,1) and height>=0
    if height<=1:return 0
    cost=2*height-3
    if constant and height%2:cost+=1 if height%4==1 else -1
    return cost


def offset_bound(n,k):
    assert 1<=k<=n
    m=n.bit_length();d=2**m-k;h=n;gates=n//2
    for level in range(m):
        bit=(d>>level)&1
        gates+=column_cost(h,bit);h=(h+bit)//2
    assert h==1
    return gates


def build_threshold(n,k):
    assert 1<=k<=n
    c=XAIG(n);xs=c.inputs();full=n//2*2
    pairs=[[c.XOR(xs[i],xs[i+1]),xs[i]] for i in range(0,full,2)]
    single=xs[-1] if n%2 else None
    offset=2**n.bit_length()-k
    for level in range(n.bit_length()):
        d=(offset>>level)&1
        had_single=single is not None
        running=single if had_single else d
        next_pairs=[]
        while len(pairs)>=2:
            a,b=pairs[-2:];del pairs[-2:]
            running,token=mdfa(c,running,a,b);next_pairs.append(token)
        if had_single and d:
            if pairs:
                next_pairs.append(plus_one_token(c,running,pairs[0]));single=None
            else:single=running
        else:
            single=stockmeyer_carry(c,running,pairs[0]) if pairs else None
        pairs=next_pairs
    assert not pairs and single is not None
    c.outputs=[single]
    return c.cleanup()


def offset_majority_bound(n):
    assert n>=2
    v=(n & -n).bit_length()-1
    return 4*n+n//2-5*n.bit_count()-3*v+1


def majority_bound(n):
    return min(previous_bound(n),offset_majority_bound(n))


def build_majority(n):
    return (build_threshold(n,n//2+1) if offset_majority_bound(n)<previous_bound(n)
            else previous_build(n))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install',action='store_true');args=parser.parse_args()
    out=Path(REPO)/'work/mdfa_offset';out.mkdir(parents=True,exist_ok=True)
    report={'proof':'util/mdfa_offset.md','construction':'Known MDFA plus a two-gate offset terminal',
      'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      'dependency_sha256':{'mdfa_bounds.py':hashlib.sha256(Path(__file__).with_name('mdfa_bounds.py').read_bytes()).hexdigest()},
      'exact_bdd_input_range':[2,160],'larger_checks':'sampled',
      'literature_novelty_established':False,'samples':[],'improvements':[]}
    for n in list(range(2,161))+[255,256,511,512,1023,1024,4095]:
        c=build_majority(n)
        assert c.size()<=majority_bound(n),n
        assert offset_bound(n,n//2+1)==offset_majority_bound(n),n
        tables=spec('majority',n)
        if n<=160:assert check_bdd(c,tables)[0],n
        else:assert check_rows(c,list(sampled_rows(n,tables))),n
        if n in [7,15,16,24,31,32,48,63,64,127,128,255,256,511,512,1023,1024,4095]:
            name='majority_b2_n%d_size%d.bench'%(n,c.size());write_bench(c,str(out/name))
            report['samples'].append(dict(n=n,size=c.size(),bound=majority_bound(n),
              offset_bound=offset_majority_bound(n),previous_bound=previous_bound(n),file=name,
              check='bdd' if n<=160 else 'sampled'))
        if args.install and n<=63:
            before=best_size('majority','b2',n)
            if before is not None and c.size()<before:
                save(c,'majority','b2',n,'carry-only MDFA offset; full BDD check')
                report['improvements'].append(dict(n=n,old_size=before,size=c.size()))
        if n%16==0:print('Verified majority through',n,flush=True)
    (Path(REPO)/'util/data/mdfa_offset.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
