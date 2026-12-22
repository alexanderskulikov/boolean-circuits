"""All-n sorting bounds from a domain-aware binary-to-unary decoder.

A count word in0..n is decoded with at most2n-bit_length(n)-popcount(n)
AND/OR gates. See uniform_sort.md for the induction and composed bounds.
"""

import argparse
import hashlib
import json
from pathlib import Path

from exact import check_rows
from sum_columns import build_sum as mdfa_sum,sum_bound
from partial_sum import high_sum,high_sum_bound
from spec import spec
from store import REPO,best_circuit,best_size,save
from uniform_bounds import sampled_rows
from verify import check_bdd
from xaig import XAIG,write_bench


def decoder_bound(n):
    assert n>=0
    return 2*n-n.bit_length()-n.bit_count()


def binary_to_unary(c,word,n):
    """Return [value>=1],...,[value>=n], assuming0<=value(word)<=n.

    Lower thresholds see the lower word with every bit ORed with high.
    Upper thresholds see its relevant low bits ANDed with high. Under
    the stated domain the latter word lies in0..r, enabling recursion.
    """
    assert n>=0 and len(word)==n.bit_length()
    if n==0:return []
    if n==1:return word[:]
    m=n.bit_length();half=1<<(m-1);r=n-half;high=word[-1]
    lower=[c.OR(bit,high) for bit in word[:-1]]
    upper=[c.AND(bit,high) for bit in word[:r.bit_length()]]
    return binary_to_unary(c,lower,half-1)+[high]+binary_to_unary(c,upper,r)


def build_decoder(n):
    c=XAIG(n.bit_length());c.outputs=binary_to_unary(c,c.inputs(),n)
    return c.cleanup()


def sort_bound(n,basis):
    assert n>=1 and basis in ('b2','u2')
    # These are upper envelopes; selecting a smaller special base is safe.
    summation=sum_bound(n) if basis=='b2' else high_sum_bound(n,0)
    return summation+decoder_bound(n)


def build_sort(n,basis,sum_circuit=None):
    assert n>=1 and basis in ('b2','u2')
    if sum_circuit is not None:
        assert sum_circuit.n==n and len(sum_circuit.outputs)==n.bit_length()
        assert basis!='u2' or sum_circuit.is_aig()
        c=XAIG(n);word=c.compose(sum_circuit,c.inputs())
    elif basis=='b2':
        c=mdfa_sum(n);word=c.outputs[:]
    else:
        c=XAIG(n);word=high_sum(c,c.inputs(),0)
    c.outputs=list(reversed(binary_to_unary(c,word,n)))
    return c.cleanup()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--install',action='store_true')
    a=p.parse_args();out=Path(REPO)/'work/uniform_sort';out.mkdir(parents=True,exist_ok=True)
    target=Path(REPO)/'util/data/uniform_sort.json'
    previous=json.loads(target.read_text()).get('improvements',[]) if target.exists() else []
    report=dict(proof='util/uniform_sort.md',literature_novelty_established=False,
        decoder='2n-m-popcount(n),m=bit_length(n),domain0..n',
        b2='6n+floor(n/2)-3m-3popcount(n)-d10',u2='9n-5m-4popcount(n)',
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        dependency_sha256={name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                           for name in ('sum_columns.py','partial_sum.py')},
        samples=[],decoder_checks=[],improvements=[])
    for n in list(range(1,257))+[511,512,1023,1024]:
        decoder=build_decoder(n)
        rows=[(tuple((v>>j)&1 for j in range(decoder.n)),tuple(int(v>=k) for k in range(1,n+1)))
              for v in range(n+1)]
        assert decoder.is_aig() and check_rows(decoder,rows) and decoder.size()<=decoder_bound(n)
        report['decoder_checks'].append(dict(n=n,size=decoder.size(),bound=decoder_bound(n),
                                            every_valid_word_checked=True))
    for basis in ('b2','u2'):
        for n in list(range(1,129))+[255,256,1000,4096]:
            family=build_sort(n,basis);assert family.size()<=sort_bound(n,basis)
            source='uniform SUM family + bounded binary-to-unary decoder'
            if n<=63:
                stored=best_circuit('sum',basis,n)
                if stored is not None:
                    assert check_bdd(stored,spec('sum',n))[0]
                    alternative=build_sort(n,basis,stored)
                    if alternative.size()<family.size():
                        family=alternative;source='stored verified SUM + bounded binary-to-unary decoder'
            tables=spec('sort',n)
            if n<=256:
                assert check_bdd(family,tables)[0],(basis,n)
                verification='bdd'
            else:
                assert check_rows(family,list(sampled_rows(n,tables))),(basis,n)
                verification='sampled'
            assert basis!='u2' or family.is_aig()
            if n in [31,32,50,63,64,127,128,255,256,1000,4096]:
                name='sort_%s_n%d_size%d.bench'%(basis,n,family.size());write_bench(family,str(out/name))
                report['samples'].append(dict(basis=basis,n=n,size=family.size(),bound=sort_bound(n,basis),
                                              file=name,check=verification,construction=source))
            if a.install and 2<=n<=63:
                before=best_size('sort',basis,n)
                if before is None or family.size()<before:
                    assert save(family,'sort',basis,n,source+'; universal decoder proof uniform_sort.md')
                    report['improvements'].append(dict(basis=basis,n=n,old_size=before,size=family.size()))
                else:
                    report['improvements'].extend(d for d in previous
                        if d['basis']==basis and d['n']==n and d['size']==family.size()==before)
            if n%16==0:print('Verified SORT',basis,'through',n,flush=True)
    target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
