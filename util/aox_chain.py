"""Chains of exact blocks for AOX = (AND, OR, XOR).

After an even number L >= 2 of inputs the prefix is in one of four states:
Z (all zeros), U (all ones; then the parity is even), M0 / M1 (mixed, with
parity 0 / 1).  A state is passed between blocks on two wires in one of the
three essentially different bijective encodings (see chain.py).  Blocks
(found by exact synthesis, cached in util/blocks/aox_<basis>.json):
  IN_j(F):     j inputs (j even) -> code of F
  MID_k(E, F): code of E + k inputs (k even) -> code of F
  OUT_l(E):    code of E + l inputs -> (AND, OR, XOR)
A dynamic program picks the best chain IN + MID* + OUT for every n; the
result is compared with whole-function exact synthesis for small n.

Usage: python aox_chain.py <basis> [max_mid_k] [timeout]
"""

import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chain  # noqa: E402
from chain import Library, enc_name, codes  # noqa: E402
from xaig import XAIG  # noqa: E402
from store import save  # noqa: E402

Z, U, M0, M1 = range(4)


def step(s, xs):
    k, a = len(xs), sum(xs)
    if s == Z and a == 0:
        return Z
    if s in (Z, U) and a == k and k % 2 == 0:
        return U
    p = 0 if s in (Z, U, M0) else 1
    return M0 + (p + a) % 2


def out(s, xs):
    k, a = len(xs), sum(xs)
    p = 0 if s in (Z, U, M0) else 1
    return (int(s == U and a == k), int(not (s == Z and a == 0)), (p + a) % 2)


chain.COUNTERS['aox'] = (4, None, None)


class AOXLibrary(Library):
    def __init__(self, basis, timeout=20, max_size=14):
        super().__init__('aox', basis, timeout, max_size)

    def IN(self, j, F):
        key = 'IN%d_%s' % (j, enc_name(F))
        if key in self.cache:
            return self.cache[key]
        rows = [(xs, codes(F, step(Z if sum(xs) == 0 else U if sum(xs) == j else M0 + sum(xs) % 2, ())))
                for xs in itertools.product((0, 1), repeat=j)]
        ub = None
        if j >= 4:
            ub = self._best_ub([([(self.IN(j - 2, G), 0), (self.MID(2, G, F), 2)], j, j - 2)
                                for G in self.encs])
        return self._get(key, j, 2, rows, ub)

    def MID(self, k, E, F):
        key = 'MID%d_%s_%s' % (k, enc_name(E), enc_name(F))
        if key in self.cache:
            return self.cache[key]
        rows = []
        for c in range(4):
            for xs in itertools.product((0, 1), repeat=k):
                rows.append(((c & 1, c >> 1) + xs, codes(F, step(E[c], xs))))
        ub = None
        if k >= 4:
            ub = self._best_ub([([(self.MID(k - 2, E, G), k - 2), (self.MID(2, G, F), 2)], 2 + k, 2)
                                for G in self.encs])
        return self._get(key, 2 + k, 2, rows, ub)

    def OUT(self, l, E):
        key = 'OUT%d_%s' % (l, enc_name(E))
        if key in self.cache:
            return self.cache[key]
        rows = []
        for c in range(4):
            for xs in itertools.product((0, 1), repeat=l):
                rows.append(((c & 1, c >> 1) + xs, out(E[c], xs)))
        ub = None
        if l >= 2:
            ub = self._best_ub([([(self.MID(2, E, G), 2), (self.OUT(l - 2, G), l - 2)], 2 + l, 2)
                                for G in self.encs])
        return self._get(key, 2 + l, 3, rows, ub)


def best_chains(lib, N, max_in=4, max_mid=2, max_out=3):
    INF = 10 ** 9
    best = [dict() for _ in range(N + 1)]
    for j in range(2, max_in + 1, 2):
        for F in lib.encs:
            b = lib.IN(j, F)
            if b and b['size'] < best[j].get(F, (INF,))[0]:
                best[j][F] = (b['size'], [('IN', j, F)])
    mids = {}
    for k in range(2, max_mid + 1, 2):
        for E in lib.encs:
            for F in lib.encs:
                b = lib.MID(k, E, F)
                if b:
                    mids[k, E, F] = b['size']
    for m in range(2, N + 1, 2):
        for E, (cost, plan) in list(best[m].items()):
            for (k, E1, F), sz in mids.items():
                if E1 == E and m + k <= N and cost + sz < best[m + k].get(F, (INF,))[0]:
                    best[m + k][F] = (cost + sz, plan + [('MID', k, E, F)])
    result = {}
    for n in range(4, N + 1):
        cands = []
        for l in range(0, max_out + 1):
            for E, (cost, plan) in best[n - l].items() if n - l >= 2 else []:
                b = lib.OUT(l, E)
                if b:
                    cands.append((cost + b['size'], plan + [('OUT', l, E)]))
        if cands:
            result[n] = min(cands, key=lambda x: x[0])
    return result


def run(basis, max_mid=2, timeout=20, N=63):
    lib = AOXLibrary(basis, timeout=timeout)
    res = best_chains(lib, N, max_mid=max_mid)
    for n, (cost, plan) in sorted(res.items()):
        c = chain.build(lib, n, plan)
        c.output_names = None
        desc = ' + '.join('%s%d%s' % (p[0], p[1], ''.join('(%s)' % enc_name(e) for e in p[2:])) for p in plan)
        print(n, cost, c.size(), desc, flush=True)
        save(c, 'aox', basis, n, 'chain of exact blocks (aox_chain.py): ' + desc)
        if basis == 'u2':
            save(c, 'aox', 'b2', n, 'chain of exact U2 blocks (aox_chain.py): ' + desc)


if __name__ == '__main__':
    b = sys.argv[1]
    mm = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    to = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    run(b, mm, to)
