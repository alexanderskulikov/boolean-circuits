"""Piecewise-residual synthesis of single-output symmetric functions.

The inputs are split into a pivot group A (a inputs) and a residual group B
(b inputs).  The pivot is the best stored SUM_N circuit (N >= a) with o
inputs fixed to 1 and N - a - o to 0, so its outputs are the bits of
w_A + o (the pivot value o shifts the count, as in from_sum.py).  The residual
is either the raw inputs of B or the bits of the best stored SUM_b circuit on
B.  A common reconstructor R(pivot bits, residual) = f(w_A + w_B) is found by
exact synthesis; codes that never occur are don't cares, and only a minimal
set of pivot bits that still determines f is used (gates of the pivot that
feed no used bit are removed).

  f(x) = R(SUM_N(x_A, 1^o, 0^z), residual(x_B))

The composed circuit is polished with ABC and saved by store.save (which
verifies it on all inputs) only if it is smaller than the stored one.

Usage: python piecewise_residual.py [--funcs f1,f2] [--bases b2,u2]
           [--ns 5-63] [--bmax 3] [--smax 7] [--extra 6] [--jobs 4]
"""

import argparse
import itertools
import multiprocessing as mp
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG, xor_to_and  # noqa: E402
from spec import spec, is_trivial, num_sum_bits, NMAX  # noqa: E402
from store import best_circuit, best_size, save  # noqa: E402
from exact import minimize  # noqa: E402
from verify import check  # noqa: E402

SINGLE = ['majority', 'mod3', 'mod4', 'threshold2', 'threshold3', 'threshold4', 'exact2', 'exact3']

_R_CACHE = {}


def residual_codes(b, kind):
    """List of (code bits tuple, weight) for the residual group."""
    if kind == 'raw':
        return [(bits, sum(bits)) for bits in itertools.product((0, 1), repeat=b)]
    m = num_sum_bits(b)
    return [(tuple((w >> j) & 1 for j in range(m)), w) for w in range(b + 1)]


def min_support(m, o, a, res, table):
    """Greedy minimal set of pivot bits (of the m bits of v = w_A + o) such
    that (bits on the set, residual code) still determines f."""
    keep = list(range(m))

    def consistent(bits):
        seen = {}
        for wa in range(a + 1):
            v = wa + o
            key0 = tuple((v >> j) & 1 for j in bits)
            for code, wb in res:
                k = key0 + code
                val = table[wa + wb]
                if seen.setdefault(k, val) != val:
                    return False
        return True

    # drop high-cost bits first (higher bits sit deeper in the adder)
    for j in sorted(range(m), reverse=True):
        trial = [i for i in keep if i != j]
        if consistent(trial):
            keep = trial
    return keep


def recon(bits, o, a, res, table, basis, limit, timeout):
    rows = {}
    for wa in range(a + 1):
        v = wa + o
        key0 = tuple((v >> j) & 1 for j in bits)
        for code, wb in res:
            rows[key0 + code] = (table[wa + wb],)
    n_in = len(bits) + len(res[0][0])
    key = (n_in, tuple(sorted(rows.items())), basis)
    hit = _R_CACHE.get(key)
    if hit is not None and (hit[0] is not None or hit[1] >= limit):
        return hit[0]
    if limit < 0:
        return None
    lo = 0 if n_in <= 1 else n_in - 1
    if lo > limit:
        return None
    s, c, _ = minimize(n_in, 1, list(rows.items()), basis, start=limit, lo=lo, timeout=timeout)
    _R_CACHE[key] = (c, limit)
    return c


def polish(c, basis):
    try:
        import tools
    except Exception:
        return c
    best = c
    try:
        if basis == 'u2':
            for s in ('resyn', 'rs'):
                r = tools.abc_u2(c, s, timeout=120)
                if r is not None:
                    r = r.cleanup()
                    if r.size() < best.size():
                        best = r
        else:
            for pre in ('dch; resyn2', 'dc2'):
                r = tools.abc_b2(c, pre, timeout=120)
                if r is not None:
                    r = r.cleanup()
                    if r.size() < best.size():
                        best = r
    except Exception:
        pass
    return best


def run_one(args):
    f, basis, n, bmax, smax, extra, timeout = args
    if is_trivial(f, n):
        return []
    table = spec(f, n)[0]
    db = best_size(f, basis, n)
    if db is None:
        return []
    sums = {}

    def S(N):
        if N not in sums:
            sums[N] = best_circuit('sum', basis, N) if N >= 2 else None
        return sums[N]

    found = []
    best_here = db
    configs = [(b, 'raw') for b in range(1, bmax + 1)] + [(b, 'sum') for b in range(2, smax + 1)]
    for b, kind in configs:
        a = n - b
        if a < 2:
            continue
        res = residual_codes(b, kind)
        res_c = None
        if kind == 'sum':
            res_c = S(b)
            if res_c is None:
                continue
        for N in range(a, min(NMAX, a + extra) + 1):
            P = S(N)
            if P is None:
                continue
            m = num_sum_bits(N)
            for o in range(0, N - a + 1):
                z = N - a - o
                bits = min_support(m, o, a, res, table)
                d = XAIG(n)
                xs = d.inputs()
                pbits = d.compose(P, xs[:a] + [1] * o + [0] * z)
                if kind == 'raw':
                    rl = xs[a:]
                else:
                    rl = d.compose(res_c, xs[a:])
                d.outputs = [pbits[j] for j in bits] + list(rl)
                piv = d.cleanup()
                if basis == 'u2' and not piv.is_aig():
                    piv = xor_to_and(piv).cleanup()
                limit = best_here - 1 - piv.size()
                R = recon(bits, o, a, res, table, basis, limit, timeout)
                if R is None:
                    continue
                d.outputs = d.compose(R, [pbits[j] for j in bits] + list(rl))
                d = d.cleanup()
                if basis == 'u2' and not d.is_aig():
                    d = xor_to_and(d).cleanup()
                d = polish(d, basis)
                if d.size() < best_here:
                    src = ('piecewise-residual: pivot SUM_%d(x_A[%d], %d ones, %d zeros) bits %s, '
                           'residual %s on %d inputs, exact reconstructor (%d gates)'
                           % (N, a, o, z, bits, kind, b, R.size()))
                    if save(d, f, basis, n, src):
                        best_here = d.size()
                        found.append((f, basis, n, db, best_here, src))
                        if basis == 'u2':
                            save(d, f, 'b2', n, src)
    return found


def parse_ns(s):
    out = []
    for part in s.split(','):
        if '-' in part:
            lo, hi = part.split('-')
            out += list(range(int(lo), int(hi) + 1))
        else:
            out.append(int(part))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--funcs', default=','.join(SINGLE))
    ap.add_argument('--bases', default='b2,u2')
    ap.add_argument('--ns', default='5-%d' % NMAX)
    ap.add_argument('--bmax', type=int, default=3)
    ap.add_argument('--smax', type=int, default=7)
    ap.add_argument('--extra', type=int, default=6)
    ap.add_argument('--timeout', type=int, default=10)
    ap.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    jobs = [(f, b, n, a.bmax, a.smax, a.extra, a.timeout)
            for n in parse_ns(a.ns) for f in a.funcs.split(',') for b in a.bases.split(',')]
    with mp.Pool(a.jobs) as pool:
        for res in pool.imap_unordered(run_one, jobs):
            for f, b, n, old, new, src in res:
                print('IMPROVED %s %s n=%d %d -> %d  [%s]' % (f, b, n, old, new, src), flush=True)
    print('done', flush=True)




# ------------------------------------------------------------------ cut mode
# Pivot = up to K internal wires of a stored circuit (any function g) on the
# first a = n - b inputs; residual = the b fresh inputs; the reconstructor
# R(wires, x_B) = f(w_A + w_B) is found by exact synthesis.  The wire set must
# separate the classes of w_A that f distinguishes once w_B in 0..b is added.
# Consistency is checked on all 2^a assignments (a <= 14) or on a weight-
# stratified sample; the final circuit is verified exactly by store.save.

import numpy as np  # noqa: E402

FAMILIES = ['majority', 'mod3', 'mod4', 'sort', 'sum', 'threshold2', 'threshold3',
            'threshold4', 'exact2', 'exact3', 'aox']


def samples(a, per_weight=160, seed=1):
    if a <= 16:
        idx = np.arange(1 << a, dtype=np.int64)
        X = ((idx[:, None] >> np.arange(a)) & 1).astype(np.uint8)
        return X
    rng = np.random.default_rng(seed)
    rows = []
    for w in range(a + 1):
        for _ in range(per_weight):
            r = np.zeros(a, dtype=np.uint8)
            r[rng.choice(a, w, replace=False)] = 1
            rows.append(r)
    return np.array(rows)


def simulate(c, X):
    """Values of every live node on the sample rows (bool arrays)."""
    val = {0: np.zeros(len(X), dtype=bool)}
    for i in range(1, c.n + 1):
        val[i] = X[:, i - 1].astype(bool)
    live = c.reachable()
    for v in range(c.n + 1, len(c.nodes)):
        if v not in live:
            continue
        k, la, lb = c.nodes[v]
        x = val[la >> 1] ^ bool(la & 1)
        y = val[lb >> 1] ^ bool(lb & 1)
        val[v] = (x & y) if k == 'AND' else (x ^ y)
    return val, live


def cones(c, live):
    cone = {}
    for v in range(c.n + 1, len(c.nodes)):
        if v not in live:
            continue
        _, la, lb = c.nodes[v]
        s = 1 << v
        for u in (la >> 1, lb >> 1):
            if c.is_gate(u):
                s |= cone[u]
        cone[v] = s
    return cone


def class_ids(tables, a, b):
    """tables: one table (single output) or a list of tables (several)."""
    if not isinstance(tables[0], list):
        tables = [tables]
    sig = {}
    ids = []
    for wa in range(a + 1):
        key = tuple(t[wa + j] for t in tables for j in range(b + 1))
        ids.append(sig.setdefault(key, len(sig)))
    return np.array(ids), len(sig)


TOP = 40
RMAX = 7  # largest reconstructor tried in cut mode


def support_masks(c, live):
    m = {i: 1 << i for i in range(1, c.n + 1)}
    for v in range(c.n + 1, len(c.nodes)):
        if v in live:
            _, la, lb = c.nodes[v]
            m[v] = m.get(la >> 1, 0) | m.get(lb >> 1, 0)
    return m


def sources(basis, a, shift):
    out = []
    for gb in ([basis] if basis == 'u2' else ['b2', 'u2']):
        for sh in range(0, shift + 1):
            if a + sh > NMAX:
                continue
            for ones in range(0, sh + 1):
                out.append((gb, sh, ones))
    return out


def shifted(g, gb, a, sh, ones):
    """Stored circuit of g on a + sh inputs with `ones` inputs fixed to 1 and
    the other sh - ones to 0 (the pivot is shifted by `ones`)."""
    c = best_circuit(g, gb, a + sh)
    if c is None or sh == 0:
        return c
    d = XAIG(a)
    d.outputs = d.compose(c, d.inputs() + [1] * ones + [0] * (sh - ones))
    d.output_names = None
    return d.cleanup()


def run_cut(args):
    f, basis, n, bmax, kmax, timeout, shift = args
    if is_trivial(f, n):
        return []
    tables = spec(f, n)
    best_here = best_size(f, basis, n)
    if best_here is None:
        return []
    found = []
    for b in range(1, bmax + 1):
        a = n - b
        if a < 2:
            continue
        cid, ncls = class_ids(tables, a, b)
        if ncls == 1:
            continue
        X = samples(a)
        W = X.sum(axis=1)
        C = cid[W]
        for g in FAMILIES:
            if is_trivial(g, a) and g not in ('sum', 'sort'):
                continue
            for gb, sh, ones in sources(basis, a, shift):
                src = shifted(g, gb, a, sh, ones)
                if src is None:
                    continue
                val, live = simulate(src, X)
                cone = cones(src, live)
                gates = [v for v in cone]
                # candidate wires: informative ones, cheapest cone first
                cand = []
                seen = set()
                for v in gates:
                    h = val[v].tobytes()
                    if h in seen or val[v].all() or not val[v].any():
                        continue
                    seen.add(h)
                    cand.append(v)
                supp = support_masks(src, live)
                full = (1 << (a + 1)) - 2
                cand.sort(key=lambda v: -bin(cone[v]).count('1'))
                cand = cand[:TOP]
                packed = {v: val[v].astype(np.int64) for v in cand}
                sub = np.arange(min(len(X), 384))
                for k in range(1, kmax + 1):
                    lo_r = k + b - 1
                    for S in itertools.combinations(cand, k):
                        sp = 0
                        for v in S:
                            sp |= supp[v]
                        if sp != full:
                            continue
                        cs = cone[S[0]]
                        for v in S[1:]:
                            cs |= cone[v]
                        cost = bin(cs).count('1')
                        if cost + lo_r >= best_here:
                            continue
                        key = np.zeros(len(X), dtype=np.int64)
                        for i, v in enumerate(S):
                            key |= packed[v] << i
                        ps = key[sub] * ncls + C[sub]
                        us = np.unique(ps)
                        if len(np.unique(us // ncls)) != len(us):
                            continue
                        pair = key * ncls + C
                        u = np.unique(pair)
                        if len(np.unique(u // ncls)) != len(u):
                            continue
                        # rows of R
                        rows = {}
                        for kv, cl in zip((u // ncls).tolist(), (u % ncls).tolist()):
                            wa = int(np.argmax(cid == cl))
                            for xb in itertools.product((0, 1), repeat=b):
                                inp = tuple((kv >> i) & 1 for i in range(k)) + xb
                                rows[inp] = tuple(t[wa + sum(xb)] for t in tables)
                        limit = best_here - 1 - cost
                        rk = (k + b, tuple(sorted(rows.items())), basis)
                        hit = _R_CACHE.get(rk)
                        if hit is not None and hit[0] is None and hit[1] >= limit:
                            continue
                        if hit is not None and hit[0] is not None:
                            R = hit[0] if hit[0].size() <= limit else None
                        else:
                            _, R, _ = minimize(k + b, len(tables), list(rows.items()), basis,
                                               start=min(limit, RMAX), lo=lo_r, timeout=timeout)
                            _R_CACHE[rk] = (R, limit)
                        if R is None or R.size() > limit:
                            continue
                        d = XAIG(n)
                        xs = d.inputs()
                        tmp = XAIG(a)
                        tmp.nodes = src.nodes
                        tmp.strash = src.strash
                        tmp.outputs = [2 * v for v in S]
                        wires = d.compose(tmp, xs[:a])
                        d.outputs = d.compose(R, wires + xs[a:])
                        d = d.cleanup()
                        if basis == 'u2' and not d.is_aig():
                            continue
                        if d.size() >= best_here:
                            continue
                        if not check(d, f, n)[0]:
                            continue
                        d = polish(d, basis)
                        desc = ('piecewise-residual (cut): pivot = %d wires of %s %s n=%d%s, residual = %d '
                                'fresh inputs, exact reconstructor (%d gates)'
                                % (k, g, gb, a + sh, (' with %d inputs fixed to 1, %d to 0' % (ones, sh - ones)) if sh else '',
                                   b, R.size()))
                        if save(d, f, basis, n, desc):
                            found.append((f, basis, n, best_here, d.size(), desc))
                            best_here = d.size()
                            if basis == 'u2':
                                save(d, f, 'b2', n, desc)
    return found


def main_cut():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cut', action='store_true')
    ap.add_argument('--funcs', default=','.join(SINGLE))
    ap.add_argument('--bases', default='b2,u2')
    ap.add_argument('--ns', default='5-%d' % NMAX)
    ap.add_argument('--bmax', type=int, default=2)
    ap.add_argument('--kmax', type=int, default=3)
    ap.add_argument('--timeout', type=int, default=10)
    ap.add_argument('--shift', type=int, default=0)
    ap.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    jobs = [(f, b, n, a.bmax, a.kmax, a.timeout, a.shift)
            for n in parse_ns(a.ns) for f in a.funcs.split(',') for b in a.bases.split(',')]
    with mp.Pool(a.jobs) as pool:
        for res in pool.imap_unordered(run_cut, jobs):
            for f, b, n, old, new, src in res:
                print('IMPROVED %s %s n=%d %d -> %d  [%s]' % (f, b, n, old, new, src), flush=True)
    print('done', flush=True)


if __name__ == '__main__':
    if '--cut' in sys.argv:
        main_cut()
    else:
        main()
