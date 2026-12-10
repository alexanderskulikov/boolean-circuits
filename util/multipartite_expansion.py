"""Diagnostics for the uniform-depth expansion; not a fitted error bound."""

from decimal import Decimal,localcontext
from fractions import Fraction
import hashlib
import json
from pathlib import Path


def cutoff(n):
    assert n>=1
    bits=n.bit_length();r=0
    while bits>=3:
        bits//=3;r+=1
    return r


def exponent(j):
    assert j>=0
    return Fraction(1,4)+Fraction(1,12*3**j)


def normalized_profile(n,precision=70):
    """The explicit series divided by (n/2)^(1/4), using exact cutoff."""
    assert n>=1
    with localcontext() as context:
        context.prec=precision+20
        logn=(Decimal(n)/2).ln()
        value=sum((3*(logn/Decimal(12*3**j)).exp() for j in range(cutoff(n))),Decimal(0))
        context.prec=precision
        return +value


def main():
    from uniform_multipartite import joint_bound
    root=Path(__file__).parent
    report=dict(proof='util/multipartite_expansion.md',
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        dependency_sha256={'uniform_multipartite.py':hashlib.sha256(
            (root/'uniform_multipartite.py').read_bytes()).hexdigest()},
        construction_changed=False,literature_novelty_established=False,
        uniform_error='O(n^(1/4)); absolute constant independent of expansion depth',
        diagnostic_scope='Finite comparisons only; no universal error constant inferred.',
        finite_comparisons=[],large_analytic_profiles=[])
    with localcontext() as context:
        context.prec=70
        for n in list(range(1,513))+[2**q+d for q in (20,40,60) for d in (-1,0,1)]:
            actual=joint_bound(n)[0];N=Decimal(n)/2
            profile=normalized_profile(n)
            residual=(Decimal(actual)-2*n-(Decimal(2*n)).sqrt())/(N**(Decimal(1)/4))-profile
            report['finite_comparisons'].append(dict(n=str(n),bound=actual,cutoff=cutoff(n),
                normalized_residual=str(residual)))
        for q in (16,64,256,1024,4096):
            n=2**q
            report['large_analytic_profiles'].append(dict(n='2^%d'%q,cutoff=cutoff(n),
                exact_exponents=[str(exponent(j)) for j in range(cutoff(n))],
                normalized_explicit_series=str(normalized_profile(n))))
    target=root/'data/multipartite_expansion.json'
    target.write_text(json.dumps(report,indent=2)+'\n')
    print(target)
    print('Recorded',len(report['finite_comparisons']),'diagnostics; proof is analytic.')


if __name__=='__main__':
    main()
