"""Carry-only final adders in unused low columns of a U2 sum.

Build the high sum bits, or majority via those bits, with a proved integer
gate bound. No circuit database is needed by the construction itself.
"""

import argparse
import hashlib
import json
from pathlib import Path

from spec import spec
from store import REPO, best_size, save
from uniform_bounds import compare_constant, sampled_rows
from verify import check_bdd
from exact import check_rows
from xaig import XAIG, write_bench


def half_adder(c,a,b):
    carry=c.AND(a,b)
    both_zero=c.AND(a^1,b^1)
    return c.AND(carry^1,both_zero^1),carry


def full_adder(c,a,b,d):
    parity,first=half_adder(c,a,b)
    out,second=half_adder(c,parity,d)
    return out,c.OR(first,second)


def majority_three(c,a,b,d):
    return c.OR(c.AND(a,b),c.AND(c.OR(a,b),d))


def high_sum(c,xs,drop):
    n=len(xs)
    m=n.bit_length()
    assert 0<=drop<m
    current=list(xs)
    bits=[]
    for level in range(m):
        carries=[]
        while len(current)>3:
            a,b,d=current[-3:];del current[-3:]
            parity,carry=full_adder(c,a,b,d)
            current.append(parity);carries.append(carry)
        if len(current)==3:
            if level<drop:
                carries.append(majority_three(c,*current))
            else:
                parity,carry=full_adder(c,*current)
                bits.append(parity);carries.append(carry)
        elif len(current)==2:
            if level<drop:
                carries.append(c.AND(*current))
            else:
                parity,carry=half_adder(c,*current)
                bits.append(parity);carries.append(carry)
        elif level>=drop:
            bits.append(current[0] if current else 0)
        current=carries
    assert not current and len(bits)==m-drop
    return bits


def high_sum_bound(n,drop):
    m=n.bit_length();p=n.bit_count()
    assert n>=1 and 0<=drop<m
    low=(n % (1<<drop)).bit_count()
    return 7*n-4*m-3*p-2*drop-low


def partial_majority_bound(n):
    assert n>=2
    m=n.bit_length();p=n.bit_count();k=n//2+1
    z=(k & -k).bit_length()-1
    return high_sum_bound(n,z)+m-z-1


def offset_bound(n,k):
    """Integer cost for [sum>=k] by carry-only addition of 2^m-k."""
    assert 1<=k<=n
    m=n.bit_length();offset=2**m-k;h=n;gates=0
    for level in range(m):
        if h>=2:
            gates+=7*(h//2)-6+3*(h%2)
        h=(h+((offset>>level)&1))//2
    assert h==1
    return gates


def build_offset_threshold(n,k):
    assert 1<=k<=n
    c=XAIG(n)
    current=c.inputs();offset=2**n.bit_length()-k
    for level in range(n.bit_length()):
        constant=(offset>>level)&1
        carries=[]
        while len(current)>3:
            a,b,d=current[-3:];del current[-3:]
            parity,carry=full_adder(c,a,b,d)
            current.append(parity);carries.append(carry)
        if len(current)==3:
            if constant:
                # floor((a+b+d+1)/2) = OR(a,b,d) + AND(a,b,d).
                a,b,d=current
                carries.extend([c.OR(c.OR(a,b),d),c.AND(c.AND(a,b),d)])
            else:
                carries.append(majority_three(c,*current))
        elif len(current)==2:
            carries.append((c.OR if constant else c.AND)(*current))
        elif len(current)==1 and constant:
            carries.extend(current)
        current=carries
    assert len(current)==1
    c.outputs=current
    return c.cleanup()


def majority_bound(n):
    return min(partial_majority_bound(n),offset_bound(n,n//2+1))


def build_majority(n):
    k=n//2+1
    if offset_bound(n,k)<partial_majority_bound(n):
        return build_offset_threshold(n,k)
    c=XAIG(n)
    z=(k & -k).bit_length()-1
    bits=high_sum(c,c.inputs(),z)
    c.outputs=[compare_constant(c,bits,k>>z)]
    return c.cleanup()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install',action='store_true')
    args=parser.parse_args()
    out=Path(REPO)/'work/partial_sum';out.mkdir(parents=True,exist_ok=True)
    report={'proof':'util/partial_sum.md','samples':[],'improvements':[],
      'exact_bdd_input_range':[2,160],'larger_checks':'sampled',
      'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      'literature_novelty_established':False}
    for n in list(range(2,161))+[255,256,511,512,1023,1024,4095]:
        c=build_majority(n)
        assert c.is_aig() and c.size()<=majority_bound(n)
        tables=spec('majority',n)
        if n<=160:
            assert check_bdd(c,tables)[0],n
        else:
            assert check_rows(c,list(sampled_rows(n,tables))),n
        if n in [7,15,31,63,127,255,511,1023,4095]:
            name='majority_u2_n%d_size%d.bench' % (n,c.size())
            write_bench(c,str(out/name))
            report['samples'].append(dict(n=n,size=c.size(),bound=majority_bound(n),file=name,
              check='bdd' if n<=160 else 'sampled'))
        if args.install and n<=63:
            for basis in ('u2','b2'):
                before=best_size('majority',basis,n)
                if before is not None and c.size()<before:
                    save(c,'majority',basis,n,'carry-only unused low sum columns')
                    report['improvements'].append(dict(n=n,basis=basis,old_size=before,size=c.size()))
    (Path(REPO)/'util/data/partial_sum.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
