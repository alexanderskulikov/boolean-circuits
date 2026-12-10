"""Batch the collision flags of OR-pairing before decoding low thresholds.

For ell=ceil(log2(n)), EXACT2 and THR3 have size
3n+ell+sqrt(2ell)+O(ell^(1/3)) over both B2 and U2.
See uniform_collision.md for the all-n proof, not a finite extrapolation.
"""

import argparse
import hashlib
import json
from pathlib import Path

from exact import check_rows
from spec import spec
from store import REPO, best_size, save
from uniform_bounds import or_all, sampled_rows
from uniform_multipartite import joint_bound, joint_multipartite
from verify import check_bdd
from xaig import XAIG, write_bench


def depth(n):
    assert n >= 1
    return (n-1).bit_length()


def front_bound(n):
    """All flags, but no unused root OR, including every rounding case."""
    assert n >= 1
    return 3*n-4-depth(n) if n >= 2 else 0


def auxiliary_bound(r):
    assert r >= 0
    return min(joint_bound(r)[0], max(0, 3*r-4))


def auxiliary(c, xs):
    """Joint OR/THR2, choosing a certified all-n integer construction."""
    if max(0, 3*len(xs)-4) < joint_bound(len(xs))[0]:
        one = two = 0
        for x in xs:
            two = c.OR(two, c.AND(one, x))
            one = c.OR(one, x)
        return one, two
    return joint_multipartite(c, xs)


def collision_flags(c, xs):
    """One OR of pair ANDs per level. The final root OR is never built."""
    flags = []
    while len(xs) > 1:
        m = len(xs)//2
        flags.append(or_all(c, [c.AND(xs[2*i], xs[2*i+1]) for i in range(m)]))
        if len(xs) == 2:
            break
        xs = [c.OR(xs[2*i], xs[2*i+1]) for i in range(m)] + xs[2*m:]
    return flags


def family_bound(n, function):
    assert n >= 1 and function in ('exact2', 'threshold3', 'joint23')
    if n <= 2:
        return int(n == 2 and function != 'threshold3')
    return front_bound(n)+auxiliary_bound(depth(n))+(function == 'exact2')


def build(n, function, basis='u2'):
    assert n >= 1 and function in ('exact2', 'threshold3', 'joint23')
    assert basis in ('b2', 'u2')
    c = XAIG(n)
    flags = collision_flags(c, c.inputs())
    one, two = auxiliary(c, flags)
    if function == 'joint23':
        c.outputs = [one, two]
    elif function == 'threshold3':
        c.outputs = [two]
    elif basis == 'b2' and len(flags) == 2:
        c.outputs = [c.XOR(*flags)]
    elif basis == 'b2' and len(flags) == 3:
        # Exactly one of three bits: odd parity, excluding all three.
        a, b, d = flags
        c.outputs = [c.AND(c.XOR(c.XOR(a, b), d), c.AND(c.AND(a, b), d)^1)]
    else:
        c.outputs = [c.AND(one, two^1)]
    return c.cleanup()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--install', action='store_true')
    a = p.parse_args()
    out = Path(REPO)/'work/uniform_collision'
    out.mkdir(parents=True, exist_ok=True)
    target = Path(REPO)/'util/data/uniform_collision.json'
    previous = json.loads(target.read_text()).get('improvements', []) if target.exists() else []
    report = dict(proof='util/uniform_collision.md', literature_novelty_established=False,
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        dependency_sha256={name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                           for name in ('uniform_bounds.py', 'uniform_multipartite.py')},
        construction='OR-pairing collision flags, then joint OR/THR2 on ceil(log2(n)) flags',
        all_n_integer_bound='3n-ell-4+H(ell)+[function=exact2], n>=3; ell=ceil(log2(n))',
        asymptotic='3n+ell+sqrt(2ell)+3*2^(-1/3)*ell^(1/3)+O(ell^(5/18))',
        samples=[], improvements=[], exact_family_checks=[])
    for basis in ('b2', 'u2'):
        for n in list(range(1,129))+[255,256,1000,4096]:
            for function in ('joint23', 'exact2', 'threshold3'):
                c = build(n, function, basis)
                tables = ([spec('threshold2', n)[0], spec('threshold3', n)[0]]
                          if function == 'joint23' else spec(function, n))
                assert c.size() <= family_bound(n, function), (n, function, c.size())
                assert basis != 'u2' or c.is_aig()
                if n <= 256:
                    assert check_bdd(c, tables)[0], (n, function, basis)
                    check = 'full_bdd'
                    report['exact_family_checks'].append(dict(n=n, basis=basis, function=function))
                else:
                    assert check_rows(c, list(sampled_rows(n, tables))), (n, function, basis)
                    check = 'sampled'
                if n in [31,32,63,64,127,128,255,256,1000,4096]:
                    name = '%s_%s_n%d_size%d.bench' % (function, basis, n, c.size())
                    write_bench(c, str(out/name))
                    report['samples'].append(dict(n=n, basis=basis, function=function,
                        size=c.size(), bound=family_bound(n,function), check=check, file=name))
                if a.install and function != 'joint23' and 2 <= n <= 63:
                    before = best_size(function, basis, n)
                    if before is not None and c.size() < before:
                        assert save(c, function, basis, n, 'batched collision flags; uniform_collision.md')
                        report['improvements'].append(dict(n=n, basis=basis, function=function,
                                                          old_size=before, size=c.size()))
                    else:
                        report['improvements'].extend(d for d in previous
                            if d['n']==n and d['basis']==basis and d['function']==function
                            and d['size']==c.size()==before)
            if n % 16 == 0:
                print('Verified collision families', basis, 'through', n, flush=True)
    report['large_integer_examples'] = [dict(n=str(2**ell), ell=ell,
        exact2_bound=str(family_bound(2**ell, 'exact2')),
        excess_above_3n=family_bound(2**ell, 'exact2')-3*2**ell)
        for ell in (16,32,64,128,256,1024,4096)]
    target.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k != 'exact_family_checks'}, indent=2))


if __name__ == '__main__':
    main()
