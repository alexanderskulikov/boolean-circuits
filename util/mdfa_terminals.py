"""Refined MDFA offset terminals and an all-n B2 majority bound.

C(MAJ_n) <=4n+floor(n/2)-2m-3popcount(n)-nu2(n)+1+[popcount(n)=1]-2e.
Proof and finite local certificates are in mdfa_terminals.md.
"""

import argparse
import hashlib
import json
from pathlib import Path

from exact import check_rows
from mdfa_bounds import mdfa,stockmeyer,leading_ten
from mdfa_offset import plus_one_token,stockmeyer_carry,column_cost as previous_column_cost
from spec import spec
from store import REPO,best_size,save
from uniform_bounds import sampled_rows
from verify import check_bdd
from xaig import XAIG,write_bench


def carry_plus_one(c,z,a,b):
    """floor((token(a)+token(b)+z+1)/2) as one token and one bit, 6 gates."""
    low,carry=stockmeyer(c,z,a)
    return plus_one_token(c,low,b),carry


def threshold3_two_tokens(c,a,b):
    """A 5-gate circuit, independently checked on all 16 encoded inputs."""
    p,x=a;q,y=b
    t=c.XOR(p,y)
    u=c.AND(q^1,t^1)
    return c.AND(c.XOR(p,u)^1,c.OR(x,u))


def threshold3_two_tokens_bit(c,z,a,b):
    """[token(a)+token(b)+z>=3] in seven gates on every encoded input."""
    p,x=a;q,y=b
    t=c.XOR(p,z)
    left=c.OR(p,c.XOR(x,z));right=c.OR(q,c.XOR(y,t))
    return c.XOR(t,c.AND(left,right))


def column_cost(height,constant):
    return previous_column_cost(height,constant)-2*int(
        constant==1 and height>=5 and height%4==1)


def offset_bound(n,k):
    assert 1<=k<=n
    if n<=2:return n-1
    m=n.bit_length();offset=2**m-k;h=n;gates=n//2
    for level in range(m):
        if h==4 and m-level==3 and offset>>level==5:
            return gates+5
        if h==5 and m-level==3 and offset>>level==5:
            return gates+7
        d=(offset>>level)&1
        gates+=column_cost(h,d);h=(h+d)//2
    assert h==1
    return gates


def build_threshold(n,k):
    assert 1<=k<=n
    c=XAIG(n);xs=c.inputs()
    if n<=2:
        c.outputs=[xs[0] if n==1 else (c.OR if k==1 else c.AND)(*xs)]
        return c.cleanup()
    full=n//2*2
    pairs=[[c.XOR(xs[i],xs[i+1]),xs[i]] for i in range(0,full,2)]
    single=xs[-1] if n%2 else None
    m=n.bit_length();offset=2**m-k
    for level in range(m):
        if (len(pairs)==2 and single is None and m-level==3 and offset>>level==5):
            c.outputs=[threshold3_two_tokens(c,*pairs)]
            return c.cleanup()
        if (len(pairs)==2 and single is not None and m-level==3 and offset>>level==5):
            c.outputs=[threshold3_two_tokens_bit(c,single,*pairs)]
            return c.cleanup()
        d=(offset>>level)&1
        had_single=single is not None
        running=single if had_single else d
        next_pairs=[]
        if had_single and d and len(pairs)>=2 and len(pairs)%2==0:
            # Only the last MDFA loses its low parity; replace it by the
            # shared Stockmeyer + plus-one terminal, saving two gates.
            while len(pairs)>2:
                a,b=pairs[-2:];del pairs[-2:]
                running,token=mdfa(c,running,a,b);next_pairs.append(token)
            token,single=carry_plus_one(c,running,*pairs);next_pairs.append(token)
        else:
            while len(pairs)>=2:
                a,b=pairs[-2:];del pairs[-2:]
                running,token=mdfa(c,running,a,b);next_pairs.append(token)
            if had_single and d:
                if pairs:
                    next_pairs.append(plus_one_token(c,running,pairs[0]));single=None
                else:single=running
            else:single=stockmeyer_carry(c,running,pairs[0]) if pairs else None
        pairs=next_pairs
    assert not pairs and single is not None
    c.outputs=[single]
    return c.cleanup()


def majority_bound(n):
    assert n>=2
    m=n.bit_length();p=n.bit_count();v=(n & -n).bit_length()-1
    return 4*n+n//2-2*m-3*p-v+1+int(p==1)-2*leading_ten(n)


def build_majority(n):
    return build_threshold(n,n//2+1)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install',action='store_true');args=parser.parse_args()
    out=Path(REPO)/'work/mdfa_terminals';out.mkdir(parents=True,exist_ok=True)
    target=Path(REPO)/'util/data/mdfa_terminals.json'
    previous=json.loads(target.read_text()).get('improvements',[]) if target.exists() else []
    report={'proof':'util/mdfa_terminals.md','construction':'Carry-only MDFA with shared offset and final threshold terminals',
      'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      'dependency_sha256':{name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                           for name in ('mdfa_bounds.py','mdfa_offset.py')},
      'exact_bdd_input_range':[2,160],'larger_checks':'sampled',
      'literature_novelty_established':False,'samples':[],'improvements':[]}
    for n in list(range(2,161))+[255,256,511,512,1023,1024,4095]:
        c=build_majority(n)
        assert c.size()<=majority_bound(n),n
        assert offset_bound(n,n//2+1)==majority_bound(n),n
        tables=spec('majority',n)
        if n<=160:assert check_bdd(c,tables)[0],n
        else:assert check_rows(c,list(sampled_rows(n,tables))),n
        if n in [7,15,16,24,31,32,48,63,64,127,128,255,256,511,512,1023,1024,4095]:
            name='majority_b2_n%d_size%d.bench'%(n,c.size());write_bench(c,str(out/name))
            report['samples'].append(dict(n=n,size=c.size(),bound=majority_bound(n),file=name,
              check='bdd' if n<=160 else 'sampled'))
        if args.install and n<=63:
            before=best_size('majority','b2',n)
            if before is not None and c.size()<before:
                save(c,'majority','b2',n,'refined MDFA offset terminals; full BDD check')
                report['improvements'].append(dict(n=n,old_size=before,size=c.size()))
            else:
                # Retain this run's previously installed strict improvements
                # only after the current source reproduced and rechecked them.
                report['improvements'].extend(d for d in previous
                    if d['n']==n and d['size']==c.size()==before)
        if n%16==0:print('Verified majority through',n,flush=True)
    target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
