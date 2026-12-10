"""Uniform constructions, not extrapolations of the finite database.

See uniform_bounds.md for the identities, size recurrences, and proofs for
every input count. Run this file to verify and record concrete witnesses.
Only --install writes improved circuits to the database.
"""

import argparse
from functools import lru_cache
import hashlib
import itertools
import json
from math import isqrt
from pathlib import Path
import random
import re

from chain import deser
from consequences import block_rows, cycle_certificate
from exact import check_rows
from spec import BASES, NS, file_name, output_names, spec
from store import REPO, best_size, save
from verify import check_bdd
from xaig import XAIG, read_bench, write_bench


def or_all(c, xs):
    out = 0
    for x in xs:
        out = c.OR(out, x)
    return out


def joint12(c, xs):
    """OR and THR2 together; balanced grid, no database or SAT required."""
    n = len(xs)
    if n <= 3:
        one = two = 0
        for x in xs:
            two = c.OR(two, c.AND(one, x))
            one = c.OR(one, x)
        return one, two
    cols = isqrt(n)
    rows = [xs[i:i + cols] for i in range(0, n, cols)]
    rs = [or_all(c, row) for row in rows]
    cs = [or_all(c, [row[j] for row in rows if j < len(row)])
          for j in range(cols)]
    one, row_two = joint12(c, rs)
    _, col_two = joint12(c, cs)
    return one, c.OR(row_two, col_two)


@lru_cache(maxsize=None)
def grid_bound(n):
    """Integer upper recurrence for the joint OR/THR2 circuit."""
    if n <= 1:
        return 0
    if n <= 3:
        return 3 * n - 4
    cols = isqrt(n)
    rows = (n + cols - 1) // cols
    return 2 * n - rows - cols + grid_bound(rows) + grid_bound(cols) + 1


def joint_low(c, xs, k):
    """Return [0, THR1, ..., THRk], for k=3 or 4, using pairing."""
    if k not in (3, 4):
        raise ValueError('k must be 3 or 4')
    n = len(xs)
    if n <= 2:
        one, two = joint12(c, xs)
        return [0, one, two] + [0] * (k - 2)
    m = n // 2
    us = [c.OR(xs[2*i], xs[2*i + 1]) for i in range(m)]
    aa = [c.AND(xs[2*i], xs[2*i + 1]) for i in range(m)]
    if n % 2:
        us.append(xs[-1])
    u = joint_low(c, us, k)
    if k == 3:
        a1 = or_all(c, aa)
    else:
        a1, a2 = joint12(c, aa)
    out = [0, u[1], c.OR(u[2], a1), c.OR(u[3], c.AND(u[2], a1))]
    if k == 4:
        out.append(c.OR(c.OR(u[4], c.AND(u[3], a1)), a2))
    return out


@lru_cache(maxsize=None)
def low_bound(n, k):
    """Integer upper recurrence, including all rounding and small cases."""
    if n <= 1:
        return 0
    if n == 2:
        return 2
    m = n // 2
    extra = 3*m + 2 if k == 3 else 2*m + grid_bound(m) + 6
    return low_bound(n - m, k) + extra


def exact2_bound(n):
    if n <= 1:
        return 0
    return 3*n + 2*(n - 1).bit_length() - 7


def exact2_b2_bound(n):
    if n<=1:return 0
    if n==2:return 1
    return 3*n+2*(n-1).bit_length()-9


def build_exact2_b2(n):
    """Use a two-gate XOR terminal instead of constructing both thresholds."""
    if n<=2:return build_exact(n,2)
    c=XAIG(n);xs=c.inputs();m=n//2
    us=[c.OR(xs[2*i],xs[2*i+1]) for i in range(m)]+xs[2*m:]
    aa=[c.AND(xs[2*i],xs[2*i+1]) for i in range(m)]
    ts=joint_low(c,us,3);a1=or_all(c,aa)
    c.outputs=[c.AND(c.XOR(ts[2],a1),ts[3]^1)]
    return c.cleanup()


def compare_constant(c, bits, threshold):
    """bits are least significant first; trailing zero bits are irrelevant."""
    if not 0 < threshold < 1 << len(bits):
        raise ValueError('threshold must be representable and positive')
    z = (threshold & -threshold).bit_length() - 1
    out = bits[z]
    for i in range(z + 1, len(bits)):
        out = (c.AND if threshold >> i & 1 else c.OR)(out, bits[i])
    return out


def build_low(n, k):
    c = XAIG(n)
    c.outputs = joint_low(c, c.inputs(), k)[1:]
    return c.cleanup()


def build_exact(n, j):
    if j not in (2, 3):
        raise ValueError('j must be 2 or 3')
    c = XAIG(n)
    ts = joint_low(c, c.inputs(), j + 1)
    c.outputs = [c.AND(ts[j], ts[j + 1] ^ 1)]
    return c.cleanup()


# Each cycle starts and ends at the same explicitly encoded state. The
# short entry/exit plans found below turn repetition into a proof for ALL n.
PERIODIC = {
    'mod3_u2': (7, lambda n: (11*n - 26 + n % 2)//2),
    'mod4_b2': (5, lambda n: 5*n//2 - 3 - (n % 4 == 0)),
    'mod4_u2': (7, lambda n: 5*n - 8 - n % 2),
}


def tag_length(key):
    return int(re.match(r'[A-Z]+(\d+)', key)[1])


def periodic_certificate(name):
    """Find exact finite seeds, an insertable cycle, and an induction step."""
    path = Path(REPO) / 'util/blocks' / (name + '.json')
    data = json.loads(path.read_text())
    cycle = cycle_certificate(data)['cycle']
    anchor = cycle[0].split('_')[1]
    period = sum(tag_length(key) for key in cycle)
    increment = sum(data[key]['size'] for key in cycle)
    start, formula = PERIODIC[name]
    limit = start + period - 1
    # State: input count, current encoding, whether anchor has been visited.
    dp = [{} for _ in range(limit + 1)]
    for key, block in data.items():
        if block and key.startswith('IN'):
            length = tag_length(key)
            enc = key.split('_')[1]
            if length <= limit:
                state = (enc, enc == anchor)
                candidate = (block['size'], [key])
                if state not in dp[length] or candidate[0] < dp[length][state][0]:
                    dp[length][state] = candidate
    mids = [key for key, b in data.items() if b and key.startswith('MID')]
    for n in range(1, limit + 1):
        for (enc, visited), (cost, keys) in list(dp[n].items()):
            for key in mids:
                _, source, target = key.split('_')
                nn = n + tag_length(key)
                if source != enc or nn > limit:
                    continue
                state = (target, visited or target == anchor)
                candidate = (cost + data[key]['size'], keys + [key])
                if state not in dp[nn] or candidate[0] < dp[nn][state][0]:
                    dp[nn][state] = candidate
    seeds = []
    for n in range(start, limit + 1):
        candidates = []
        for key, block in data.items():
            if not block or not key.startswith('OUT'):
                continue
            m = n - tag_length(key)
            if m < 1:
                continue
            state = (key.split('_')[1], True)
            if state in dp[m]:
                cost, keys = dp[m][state]
                candidates.append((cost + block['size'], keys + [key]))
        cost, keys = min(candidates)
        assert cost <= formula(n), (name, n, cost, formula(n))
        index = next(i+1 for i, key in enumerate(keys[:-1])
                     if key.split('_')[-1] == anchor)
        seeds.append({'n': n, 'cost': cost, 'keys': keys, 'insert_at': index})
        assert formula(n + period) - formula(n) == increment
    return {'library': name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'start': start, 'period': period, 'increment': increment,
            'cycle': cycle, 'seeds': seeds}


def periodic_plan(cert, n):
    if n < cert['start']:
        raise ValueError('n is below certified range')
    seed = next(s for s in cert['seeds'] if (n - s['n']) % cert['period'] == 0)
    repetitions = (n - seed['n']) // cert['period']
    i = seed['insert_at']
    return seed['keys'][:i] + cert['cycle'] * repetitions + seed['keys'][i:]


def build_periodic(cert, n):
    name = cert['library']
    data = json.loads((Path(REPO) / 'util/blocks' / (name + '.json')).read_text())
    c, pos, wires = XAIG(n), 0, []
    for key in periodic_plan(cert, n):
        k = tag_length(key)
        inputs = [c.input(j) for j in range(pos + 1, pos + k + 1)]
        wires = c.compose(deser(data[key]['c']), ([] if key.startswith('IN') else wires) + inputs)
        pos += k
    assert pos == n and len(wires) == 1
    c.outputs = wires
    return c.cleanup()


def verify(c, tables):
    assert len(c.outputs) == len(tables)
    ok, msg = check_bdd(c, tables)
    assert ok, msg


def sampled_rows(n, tables):
    """Additional large instances; the universal proof is in the identities."""
    rng = random.Random(n)
    for weight in sorted(set([0, 1, 2, 3, 4, 5, n//2, n-1, n])):
        if not 0 <= weight <= n:
            continue
        for _ in range(12):
            ones = set(rng.sample(range(n), weight))
            xs = tuple(int(i in ones) for i in range(n))
            yield xs, tuple(t[weight] for t in tables)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(REPO) / 'work/uniform_bounds')
    parser.add_argument('--install', action='store_true')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    report = {'periodic': {}, 'samples': [], 'improvements': [],
              'proof': 'util/uniform_bounds.md',
              'low_predicate_exact_bdd_input_range': [1, 80],
              'large_checks': 'sampled rows; not exhaustive',
              'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    # These finite checks are the base cases of the two analytic envelopes
    # proved in uniform_bounds.md; the remaining cases follow by induction.
    assert all(max(0, grid_bound(n)-2*n)**2 <= 36*n for n in range(1, 256))
    assert all(max(0, low_bound(n, 4)-4*n)**2 <= 400*n for n in range(1, 32))
    report['induction_base_checks'] = {'grid_bound_2n_plus_6sqrt_n': [1, 255],
                                      'joint4_bound_4n_plus_20sqrt_n': [1, 31]}
    for name in PERIODIC:
        cert = periodic_certificate(name)
        f, basis = name.split('_')
        lib = json.loads((Path(REPO) / 'util/blocks' / (name + '.json')).read_text())
        used = sorted(set(cert['cycle'] + [k for s in cert['seeds'] for k in s['keys']]))
        for key in used:
            c = deser(lib[key]['c'])
            assert c.size() == lib[key]['size']
            assert basis != 'u2' or c.is_aig()
            assert check_rows(c, list(block_rows(f, key))), (name, key)
        cert['exhaustively_verified_blocks'] = used
        for n in [*range(cert['start'], 81), 127, 128, 129]:
            c = build_periodic(cert, n)
            verify(c, spec(f, n))
            assert c.size() <= PERIODIC[name][1](n)
        report['periodic'][name] = cert
        print(name, 'period', cert['period'], 'cost', cert['increment'], 'certified', flush=True)
    for k in (3, 4):
        for n in range(1, 81):
            c = build_low(n, k)
            assert c.is_aig() and c.topo_ok() and c.size() <= low_bound(n, k)
            tables = [spec('threshold%d' % j, n)[0] for j in range(1, k+1)]
            verify(c, tables)
            if n <= 10:
                assert check_rows(c, [(xs, tuple(t[sum(xs)] for t in tables))
                                      for xs in itertools.product((0, 1), repeat=n)])
        for n in [63, 64, 65, 127, 128, 255, 256, 1000, 1024, 4096]:
            c = build_low(n, k)
            assert c.is_aig() and c.topo_ok() and c.size() <= low_bound(n, k)
            tables = [spec('threshold%d' % j, n)[0] for j in range(1, k+1)]
            assert check_rows(c, list(sampled_rows(n, tables)))
            path = args.out / ('joint1to%d_u2_n%d_size%d.bench' % (k, n, c.size()))
            write_bench(c, str(path), output_names=['t%d' % j for j in range(1, k+1)])
            assert read_bench(str(path)).size() == c.size()
            report['samples'].append({'n': n, 'thresholds': k, 'size': c.size(),
                                      'recurrence_bound': low_bound(n, k), 'file': path.name})
        print('Joint thresholds 1..%d checked' % k, flush=True)
    for j in (2, 3):
        for n in range(1, 81):
            c = build_exact(n, j)
            verify(c, spec('exact%d' % j, n))
            if j == 2:
                assert c.size() <= exact2_bound(n)
            if n not in NS:
                continue
            f = 'exact%d' % j
            for basis in BASES:
                old = best_size(f, basis, n)
                if old is None:
                    continue
                if c.size() < old:
                    record = {'function': f, 'basis': basis, 'n': n, 'old_size': old,
                              'size': c.size()}
                    report['improvements'].append(record)
                    write_bench(c, str(args.out / file_name(f, basis, n, c.size())),
                                output_names=output_names(f, n))
                    if args.install:
                        save(c, f, basis, n, 'uniform_bounds.py: joint thresholds by pairing')
        print('EXACT%d checked' % j, flush=True)
    report['exact2_b2_bound']='3n+2*ceil(log2(n))-9 for n>=3; 1 at n=2'
    for n in list(range(1,81))+[127,128,255,256]:
        c=build_exact2_b2(n);verify(c,spec('exact2',n));assert c.size()<=exact2_b2_bound(n)
        if n in NS:
            old=best_size('exact2','b2',n)
            if old is not None and c.size()<old:
                report['improvements'].append(dict(function='exact2',basis='b2',n=n,old_size=old,size=c.size()))
                write_bench(c,str(args.out/file_name('exact2','b2',n,c.size())))
                if args.install:save(c,'exact2','b2',n,'uniform_bounds.py: XOR terminal for EXACT2')
    report['exact2_b2_full_bdd_checks']=[1,80,127,128,255,256]
    print('EXACT2/B2 XOR terminal checked',flush=True)
    for n in range(2, 1025):
        m, threshold = n.bit_length(), n//2 + 1
        c = XAIG(m)
        c.outputs = [compare_constant(c, c.inputs(), threshold)]
        z = (threshold & -threshold).bit_length() - 1
        assert c.size() == m-z-1
        rows = [(xs, (int(sum(x << i for i, x in enumerate(xs)) >= threshold),))
                for xs in itertools.product((0, 1), repeat=m)]
        assert check_rows(c, rows)
    report['majority_comparators_exhaustively_checked'] = [2, 1024]
    path = args.out / 'results.json'
    path.write_text(json.dumps(report, indent=2) + '\n')
    print(len(report['improvements']), 'finite improvements;', path, flush=True)


if __name__ == '__main__':
    main()
