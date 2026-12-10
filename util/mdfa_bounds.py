"""All-n MDFA bounds retaining popcount and unused-output savings.

This is the known MDFA/Stockmeyer construction, with explicit column costs.
It improves the repository's displayed bound, not an asserted literature
record. See mdfa_bounds.md for the all-n proof.
"""

import argparse
import hashlib
import json
from pathlib import Path

from exact import check_rows
from spec import spec
from store import REPO,best_size,save
from uniform_bounds import compare_constant,sampled_rows
from verify import check_bdd
from xaig import XAIG,write_bench


def mdfa(c,z,a,b):
    xy1,x1=a;xy2,x2=b
    g1=c.XOR(x1,z);g2=c.OR(xy1,g1);g3=c.XOR(xy1,z)
    g4=c.XOR(g2,g3);g5=c.XOR(x2,g3);g6=c.XOR(g3,xy2)
    g7=c.gate_tt('0010',g5,xy2);g8=c.XOR(g2,g7)
    return g6,[g8,g4]


def stockmeyer(c,z,token):
    xy,x=token
    return c.XOR(z,xy),c.OR(c.AND(x,xy^1),c.AND(z,xy))


def leading_ten(n):
    """Whether the first two binary digits of n are 10."""
    return int(n>=2 and n<3*(1<<(n.bit_length()-2)))


def sum_bound(n):
    assert n>=1
    if n==1:return 0
    return 4*n+n//2-2*n.bit_length()-2*n.bit_count()-leading_ten(n)


def high_sum_bound(n,drop):
    assert n>=1 and 0<=drop<n.bit_length()
    exception=int(leading_ten(n) and drop==n.bit_length()-1)
    return sum_bound(n)-drop+exception


def high_sum(c,xs,drop=0):
    n=len(xs);m=n.bit_length()
    assert n>=1 and 0<=drop<m
    full=n//2*2
    pairs=[[c.XOR(xs[i],xs[i+1]),xs[i]] for i in range(0,full,2)]
    single=xs[-1] if n%2 else 0
    outputs=[]
    for level in range(m):
        next_pairs=[]
        while len(pairs)>=2:
            a,b=pairs[-2:];del pairs[-2:]
            single,token=mdfa(c,single,a,b);next_pairs.append(token)
        carry=0
        if pairs:
            single,carry=stockmeyer(c,single,pairs[0])
        if level>=drop:outputs.append(single)
        pairs=next_pairs;single=carry
    assert not pairs
    return outputs


def build_sum(n,drop=0):
    c=XAIG(n);c.outputs=high_sum(c,c.inputs(),drop);return c.cleanup()


def majority_bound(n):
    assert n>=2
    if n==2:return 1
    k=n//2+1;z=(k & -k).bit_length()-1;m=n.bit_length()
    return high_sum_bound(n,z)+m-z-1


def build_majority(n):
    c=XAIG(n)
    if n==2:c.outputs=[c.AND(*c.inputs())]
    else:
        k=n//2+1;z=(k & -k).bit_length()-1
        c.outputs=[compare_constant(c,high_sum(c,c.inputs(),z),k>>z)]
    return c.cleanup()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install',action='store_true');args=parser.parse_args()
    out=Path(REPO)/'work/mdfa_bounds';out.mkdir(parents=True,exist_ok=True)
    report={'proof':'util/mdfa_bounds.md',
      'construction':'Known MDFA and Stockmeyer blocks; explicit column accounting',
      'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
      'exact_bdd_input_range':[2,160],'larger_checks':'sampled',
      'literature_novelty_established':False,'samples':[],'improvements':[]}
    for n in list(range(2,161))+[255,256,511,512,1023,1024,4095]:
        for function,builder,bound in [('sum',build_sum,sum_bound),
                                        ('majority',build_majority,majority_bound)]:
            c=builder(n);assert c.size()<=bound(n),(function,n,c.size(),bound(n))
            tables=spec(function,n)
            if n<=160:assert check_bdd(c,tables)[0],(function,n)
            else:assert check_rows(c,list(sampled_rows(n,tables))),(function,n)
            if n in [7,15,31,63,127,255,511,1023,4095]:
                name='%s_b2_n%d_size%d.bench' % (function,n,c.size())
                write_bench(c,str(out/name))
                report['samples'].append(dict(function=function,n=n,size=c.size(),bound=bound(n),
                  file=name,check='bdd' if n<=160 else 'sampled'))
            if args.install and n<=63:
                before=best_size(function,'b2',n)
                if before is not None and c.size()<before:
                    save(c,function,'b2',n,'MDFA columns with explicit popcount and partial-output accounting')
                    report['improvements'].append(dict(function=function,n=n,old_size=before,size=c.size()))
    (Path(REPO)/'util/data/mdfa_bounds.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
