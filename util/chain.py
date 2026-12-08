"""Chains of blocks for symmetric functions given by a small counter.

The count of ones is abstracted to a state: c mod 3 (mod3) or min(c, K)
(threshold/exact).  A state is passed between blocks on two wires; an
encoding maps each of the 4 codes to a state or to "unused" (several codes
may encode the same state).  Blocks (all found by exact synthesis):
  IN_j(F):     j inputs -> code of F
  MID_k(E, F): code of E + k inputs -> code of F
  OUT_l(E):    code of E + l inputs -> the output bit
A dynamic program picks the best chain IN + MID* + OUT for every n.  Negating
or swapping the two wires is free, so only one encoding per class is used.

Usage: python chain.py <function> <basis> [max_mid_k] [timeout]
"""

import itertools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG  # noqa: E402
from exact import minimize, synth, SAT, UNSAT  # noqa: E402
from store import save  # noqa: E402

CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blocks')

COUNTERS = {
    # name: (number of states, step(state, add), output(state))
    'mod3': (3, lambda s, a: (s + a) % 3, lambda s: int(s == 0)),
    'mod4': (4, lambda s, a: (s + a) % 4, lambda s: int(s == 0)),
    'threshold2': (3, lambda s, a: min(s + a, 2), lambda s: int(s >= 2)),
    'threshold3': (4, lambda s, a: min(s + a, 3), lambda s: int(s >= 3)),
    'exact2': (4, lambda s, a: min(s + a, 3), lambda s: int(s == 2)),
}

TRANSFORMS = []
for sw in (0, 1):
    for n0 in (0, 1):
        for n1 in (0, 1):
            def t(c, sw=sw, n0=n0, n1=n1):
                w0, w1 = c & 1, c >> 1
                if sw:
                    w0, w1 = w1, w0
                return (w0 ^ n0) | ((w1 ^ n1) << 1)
            TRANSFORMS.append(t)


def canon(E):
    best = None
    for t in TRANSFORMS:
        F = [None] * 4
        for c in range(4):
            F[t(c)] = E[c]
        key = tuple(-1 if x is None else x for x in F)
        if best is None or key < best:
            best = key
    return tuple(None if x == -1 else x for x in best)


def encodings(S):
    res = set()
    for E in itertools.product([None] + list(range(S)), repeat=4):
        if set(x for x in E if x is not None) == set(range(S)):
            res.add(canon(E))
    return sorted(res, key=lambda E: tuple(-1 if x is None else x for x in E))


def enc_name(E):
    return ''.join('-' if x is None else str(x) for x in E)


def codes(E, s):
    return frozenset((c & 1, c >> 1) for c in range(4) if E[c] == s)


def ser(c):
    return {'n': c.n, 'nodes': c.nodes[c.n + 1:], 'outputs': c.outputs}


def deser(d):
    c = XAIG(d['n'])
    for k, a, b in d['nodes']:
        c.nodes.append((k, a, b))
    c.outputs = d['outputs']
    return c.cleanup()


class Library:
    def __init__(self, fname, basis, timeout=20, max_size=12):
        self.fname, self.basis = fname, basis
        self.S, self.step, self.out = COUNTERS[fname]
        self.encs = encodings(self.S)
        self.timeout, self.max_size = timeout, max_size
        os.makedirs(CACHE_DIR, exist_ok=True)
        self.path = os.path.join(CACHE_DIR, '%s_%s.json' % (fname, basis))
        self.cache = json.load(open(self.path)) if os.path.exists(self.path) else {}

    def _get(self, key, n_in, m, rows, ub=None):
        """ub: (size, XAIG) of a known block (a composition of smaller
        blocks).  With ub, sizes are scanned downward from ub - 1."""
        if key not in self.cache:
            # last input is the constant 0 (lets a block output a constant wire)
            rows = [(inp + (0,), o) for inp, o in rows]
            res = None
            if ub is None:
                s, c, proven = minimize(n_in + 1, m, rows, self.basis, start=self.max_size, timeout=self.timeout)
                if c is not None:
                    res = (c, proven)
            else:
                res = None
                for size in range(ub[0] - 1, -1, -1):
                    st, c = synth(n_in + 1, m, rows, size, self.basis, self.timeout)
                    if st == SAT:
                        res = (c, False)
                        continue
                    if st == UNSAT and res is not None:
                        res = (res[0], True)
                    if st == UNSAT and res is None:
                        res = 'ub_optimal'
                    break
                if res is None or res == 'ub_optimal':
                    proven = res == 'ub_optimal'
                    d = ub[1]
                    self.cache[key] = {'size': d.size(), 'proven': proven, 'c': ser(d)}
                    res = 'stored'
            if res is None:
                self.cache[key] = None
            elif res != 'stored':
                c, proven = res
                # substitute the constant input
                d = XAIG(n_in)
                outs = d.compose(c, d.inputs() + [0])
                d.outputs = outs
                d = d.cleanup()
                self.cache[key] = {'size': d.size(), 'proven': proven, 'c': ser(d)}
            with open(self.path + '.tmp', 'w') as f:
                json.dump(self.cache, f)
            os.replace(self.path + '.tmp', self.path)
        return self.cache[key]

    def _compose_ub(self, parts, n_in, n_wires_in):
        """Upper bound from a sequence of blocks: parts = list of (block dict,
        number of new inputs).  The first block takes n_wires_in wires."""
        c = XAIG(n_in)
        xs = c.inputs()
        wires = xs[:n_wires_in]
        pos = n_wires_in
        for b, k in parts:
            wires = c.compose(deser(b['c']), wires + xs[pos:pos + k])
            pos += k
        c.outputs = wires
        c = c.cleanup()
        return (c.size(), c)

    def _best_ub(self, options):
        best = None
        for parts, n_in, nw in options:
            if any(p is None for p, _ in parts):
                continue
            u = self._compose_ub(parts, n_in, nw)
            if best is None or u[0] < best[0]:
                best = u
        return best

    def IN(self, j, F):
        key = 'IN%d_%s' % (j, enc_name(F))
        if key in self.cache:
            return self.cache[key]
        rows = []
        for xs in itertools.product((0, 1), repeat=j):
            s = self.step(0, sum(xs))
            rows.append((xs, codes(F, s)))
        ub = None
        if j >= 3:
            ub = self._best_ub([([(self.IN(j - 1, G), 0), (self.MID(1, G, F), 1)], j, j - 1) for G in self.encs])
        return self._get(key, j, 2, rows, ub)

    def MID(self, k, E, F):
        key = 'MID%d_%s_%s' % (k, enc_name(E), enc_name(F))
        if key in self.cache:
            return self.cache[key]
        rows = []
        for c in range(4):
            if E[c] is None:
                continue
            for xs in itertools.product((0, 1), repeat=k):
                s = self.step(E[c], sum(xs))
                rows.append(((c & 1, c >> 1) + xs, codes(F, s)))
        ub = None
        if k >= 2:
            ub = self._best_ub([([(self.MID(k - 1, E, G), k - 1), (self.MID(1, G, F), 1)], 2 + k, 2)
                                for G in self.encs])
        return self._get(key, 2 + k, 2, rows, ub)

    def OUT(self, l, E):
        key = 'OUT%d_%s' % (l, enc_name(E))
        if key in self.cache:
            return self.cache[key]
        rows = []
        for c in range(4):
            if E[c] is None:
                continue
            for xs in itertools.product((0, 1), repeat=l):
                rows.append(((c & 1, c >> 1) + xs, (self.out(self.step(E[c], sum(xs))),)))
        ub = None
        if l >= 2:
            ub = self._best_ub([([(self.MID(1, E, G), 1), (self.OUT(l - 1, G), l - 1)], 2 + l, 2)
                                for G in self.encs])
        return self._get(key, 2 + l, 1, rows, ub)

    def ALL(self, n):
        key = 'ALL%d' % n
        if key in self.cache:
            return self.cache[key]
        rows = []
        for xs in itertools.product((0, 1), repeat=n):
            rows.append((xs, (self.out(self.step(0, sum(xs))),)))
        ub = None
        if n >= 4:
            opts = []
            for j in range(2, n - 1):
                for G in self.encs:
                    # IN_j then OUT_{n-j}
                    opts.append(([(self.IN(j, G), 0), (self.OUT(n - j, G), n - j)], n, j))
            ub = self._best_ub(opts)
        return self._get(key, n, 1, rows, ub)


def best_chains(lib, N, max_in=4, max_mid=2, max_out=3, max_all=5):
    INF = 10 ** 9
    # best[m][E] = (cost, plan)
    best = [dict() for _ in range(N + 1)]
    for j in range(1, max_in + 1):
        for F in lib.encs:
            b = lib.IN(j, F)
            if b and j <= N and b['size'] < best[j].get(F, (INF,))[0]:
                best[j][F] = (b['size'], [('IN', j, F)])
    mids = {}
    for k in range(1, max_mid + 1):
        for E in lib.encs:
            for F in lib.encs:
                b = lib.MID(k, E, F)
                if b:
                    mids[k, E, F] = b['size']
    for m in range(1, N + 1):
        for E, (cost, plan) in list(best[m].items()):
            for (k, E1, F), sz in mids.items():
                if E1 != E or m + k > N:
                    continue
                if cost + sz < best[m + k].get(F, (INF,))[0]:
                    best[m + k][F] = (cost + sz, plan + [('MID', k, E, F)])
    result = {}
    for n in range(2, N + 1):
        cands = []
        if n <= max_all:
            b = lib.ALL(n)
            if b:
                cands.append((b['size'], [('ALL', n)]))
        for l in range(0, max_out + 1):
            m = n - l
            if m < 1:
                continue
            for E, (cost, plan) in best[m].items():
                b = lib.OUT(l, E)
                if b:
                    cands.append((cost + b['size'], plan + [('OUT', l, E)]))
        if cands:
            result[n] = min(cands, key=lambda x: x[0])
    return result


def build(lib, n, plan):
    c = XAIG(n)
    xs = c.inputs()
    pos = 0
    wires = None
    for step in plan:
        if step[0] == 'ALL':
            c.outputs = c.compose(deser(lib.ALL(n)['c']), xs)
            return c
        if step[0] == 'IN':
            _, j, F = step
            wires = c.compose(deser(lib.IN(j, F)['c']), xs[pos:pos + j])
            pos += j
        elif step[0] == 'MID':
            _, k, E, F = step
            wires = c.compose(deser(lib.MID(k, E, F)['c']), wires + xs[pos:pos + k])
            pos += k
        else:
            _, l, E = step
            c.outputs = c.compose(deser(lib.OUT(l, E)['c']), wires + xs[pos:pos + l])
            pos += l
    assert pos == n
    return c


def run(fname, basis, max_mid=2, timeout=20, N=63):
    lib = Library(fname, basis, timeout=timeout)
    print('%s %s: %d encodings' % (fname, basis, len(lib.encs)), flush=True)
    res = best_chains(lib, N, max_mid=max_mid)
    for n, (cost, plan) in sorted(res.items()):
        c = build(lib, n, plan)
        desc = ' + '.join('%s%d%s' % (p[0], p[1], ''.join('(%s)' % enc_name(e) for e in p[2:])) for p in plan)
        print(n, cost, c.size(), desc, flush=True)
        save(c, fname, basis, n, 'chain of exact blocks: ' + desc)
        if basis == 'u2':
            save(c, fname, 'b2', n, 'chain of exact U2 blocks: ' + desc)


if __name__ == '__main__':
    f, b = sys.argv[1], sys.argv[2]
    mm = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    to = int(sys.argv[4]) if len(sys.argv) > 4 else 20
    run(f, b, mm, to)
