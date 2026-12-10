"""Joint OR/THR2 and low predicates with a sharper sublinear remainder.

The multipartite identity is from Krapivin--Przybocki--Subercaseaux,
arXiv:2603.28954, Theorem 6.  Here its OR output is retained and composed
with the pairing construction.  See uniform_multipartite.md for the
all-n proof; finite verification is not used as a substitute for it.
"""

import argparse
from functools import lru_cache
import hashlib
import json
from math import isqrt
from pathlib import Path

from spec import spec
from store import REPO, best_size, save
from th2_multipartite import edges_for
from uniform_bounds import (grid_bound, joint12, joint_low, or_all,
                            sampled_rows)
from verify import check_bdd
from exact import check_rows
from xaig import XAIG, write_bench


def sixth_root(n):
    lo, hi = 0, 1 << ((n.bit_length()+5)//6)
    while lo < hi:
        mid = (lo+hi+1)//2
        if mid**6 <= n:
            lo = mid
        else:
            hi = mid-1
    return lo


def balanced_parts(n, p):
    """Smallest balanced p-partite graph with at least n edges."""
    def capacity(v):
        q, r = divmod(v, p)
        return (v*v-r*(q+1)**2-(p-r)*q*q)//2
    lo, hi = p, max(p, 2*isqrt(n)+2)
    while lo < hi:
        mid = (lo+hi)//2
        if capacity(mid) >= n:
            hi = mid
        else:
            lo = mid+1
    q, r = divmod(lo, p)
    return (q+1,)*r + (q,)*(p-r)


@lru_cache(maxsize=None)
def threshold3_macro(p):
    c = XAIG(p)
    c.outputs = [joint_low(c, c.inputs(), 3)[3]]
    return c.cleanup()


def multipartite_cost(n, parts):
    v, p = sum(parts), len(parts)
    nonzero = sum(q >= 2 for q in parts)
    return (2*n-v + sum(joint_bound(q)[0] for q in parts)
            + max(0, nonzero-1) + threshold3_macro(p).size() + 1 + p-2)


@lru_cache(maxsize=None)
def joint_bound(n):
    """(Certified integer bound, plan) for joint OR/THR2 on n inputs."""
    best = (grid_bound(n), ('grid',))
    if n < 4:
        return best
    # The first growing choice proves sqrt(2n)+O(n^(1/3)). Bootstrapping
    # that result inside the parts gives the sharper optimum
    # p=(n/2)^(1/6)+O(1), with n^(1/3) coefficient 3*2^(-1/3).
    ps = sorted(set(range(3, min(12, n)+1)) |
                {max(3, sixth_root(n)),max(3,sixth_root(n//2))})
    for p in ps:
        if p > n:
            continue
        parts = balanced_parts(n, p)
        v = sum(parts)
        if max(parts) >= n or max((v+1)//2, parts[0]) > n:
            continue
        bound = multipartite_cost(n, parts)
        if bound < best[0]:
            best = (bound, ('multi', parts))
    return best


def joint_multipartite(c, xs, parts=None):
    """Return OR,THR2. An explicit parts tuple forces a plan for testing."""
    n = len(xs)
    if parts is None:
        _, plan = joint_bound(n)
        if plan[0] == 'grid':
            return joint12(c, xs)
        parts = plan[1]
    assert len(parts) >= 3 and max(parts) < n
    edges, vertices = edges_for(n, parts)
    incidence = [[] for _ in range(sum(parts))]
    for x, (a, b) in zip(xs, edges):
        incidence[a].append(x)
        incidence[b].append(x)
    assert all(incidence)
    ys = [or_all(c, inc) for inc in incidence]
    zs, ws = [], []
    for part in vertices:
        z, w = joint_multipartite(c, [ys[v] for v in part])
        zs.append(z)
        ws.append(w)
    three = c.compose(threshold3_macro(len(parts)), zs)[0]
    # An edge cannot lie wholly inside the final part, so these z's cover
    # every original input.  Retaining global OR costs only p-2 gates.
    return or_all(c, zs[:-1]), c.OR(three, or_all(c, ws))


def joint_four(c, xs):
    """Joint THR1..4, pairing with the improved joint auxiliary circuit."""
    n = len(xs)
    if n <= 2:
        one, two = joint_multipartite(c, xs)
        return [0, one, two, 0, 0]
    m = n//2
    us = [c.OR(xs[2*i], xs[2*i+1]) for i in range(m)]
    aa = [c.AND(xs[2*i], xs[2*i+1]) for i in range(m)]
    if n % 2:
        us.append(xs[-1])
    u = joint_four(c, us)
    a1, a2 = joint_multipartite(c, aa)
    return [0, u[1], c.OR(u[2], a1), c.OR(u[3], c.AND(u[2], a1)),
            c.OR(c.OR(u[4], c.AND(u[3], a1)), a2)]


@lru_cache(maxsize=None)
def four_bound(n):
    if n <= 1:
        return 0
    if n == 2:
        return 2
    m = n//2
    return four_bound(n-m) + 2*m + joint_bound(m)[0] + 6


def build(n, function, basis='u2'):
    c = XAIG(n)
    if function == 'joint12':
        c.outputs = list(joint_multipartite(c, c.inputs()))
    elif basis == 'b2' and function in ('exact3', 'threshold4'):
        # A first full-adder column: |x|=parity+2*|carries|.
        from store import best_circuit
        xs = c.inputs()
        parity, carries, pos = xs[0], [], 1
        while pos < n:
            k = min(3, n-pos+1)
            parity, carry = c.compose(best_circuit('sum', 'b2', k),
                                     [parity]+xs[pos:pos+k-1])
            carries.append(carry)
            pos += k-1
        q, r = joint_multipartite(c, carries)
        c.outputs = [r if function == 'threshold4' else c.AND(parity, c.AND(q, r ^ 1))]
    else:
        ts = joint_four(c, c.inputs())
        c.outputs = (ts[1:] if function == 'joint4' else
                     [ts[4] if function == 'threshold4' else c.AND(ts[3], ts[4] ^ 1)])
    return c.cleanup()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', action='store_true')
    args = parser.parse_args()
    out = Path(REPO)/'work/uniform_multipartite'
    out.mkdir(parents=True, exist_ok=True)
    report = {'proof':'util/uniform_multipartite.md', 'samples':[], 'improvements':[],
              'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'literature_novelty_established':False,
              'asymptotic_refinement':{
                  'joint12':'2n+sqrt(2n)+3*2^(-1/3)*n^(1/3)+O(n^(5/18))',
                  'exact3_threshold4_b2':'3.5n+sqrt(n)+3*2^(-2/3)*n^(1/3)+O(n^(5/18))',
                  'joint4_exact3_threshold4_u2':'4n+(2+sqrt(2))*sqrt(n)+3/(2^(1/3)*(2^(1/3)-1))*n^(1/3)+O(n^(5/18))',
                  'parameter':'p=max(3,floor((n/2)^(1/6)))',
                  'proof_type':'Asymptotic expansion of the integer recurrence; not a finite fit.'}}
    for basis, function in [('u2','joint12'),('u2','joint4'),('u2','exact3'),
                            ('u2','threshold4'),('b2','exact3'),('b2','threshold4')]:
        for n in list(range(1,81)) + [127,128,255,256,1000,4096]:
            c = build(n, function, basis)
            assert basis != 'u2' or c.is_aig()
            tables = ([[int(s>=j) for s in range(n+1)] for j in (1,2)] if function=='joint12' else
                      [[int(s>=j) for s in range(n+1)] for j in range(1,5)] if function=='joint4' else
                      spec(function,n))
            if n <= 256:
                ok,msg = check_bdd(c,tables)
                assert ok,(basis,function,n,msg)
            else:
                assert check_rows(c,list(sampled_rows(n,tables)))
            bound = (joint_bound(n)[0] if function=='joint12' else
                     four_bound(n)+(function=='exact3') if basis=='u2' else None)
            assert bound is None or c.size() <= bound
            if n in [63,80,127,128,255,256,1000,4096]:
                name = '%s_%s_n%d_size%d.bench' % (function,basis,n,c.size())
                write_bench(c,str(out/name))
                report['samples'].append(dict(function=function,basis=basis,n=n,
                  size=c.size(),bound=bound,file=name,check='bdd' if n<=256 else 'sampled'))
            if args.install and function in ('exact3','threshold4') and 2<=n<=63:
                before = best_size(function,basis,n)
                if before is not None and c.size() < before:
                    save(c,function,basis,n,'uniform multipartite joint thresholds')
                    report['improvements'].append(dict(function=function,basis=basis,n=n,
                                                      old_size=before,size=c.size()))
    report['large_integer_bounds']=[dict(n=n,bound=joint_bound(n)[0],plan=joint_bound(n)[1])
                                    for n in (2**36,2**48,2**60)]
    (Path(REPO)/'util/data/uniform_multipartite.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
