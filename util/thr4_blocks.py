"""Search periodic 3-wire blocks for THR_4 (state min(s, 4), 5 states).

A block takes the 3 state wires and k inputs and outputs the 3 state wires of
min(s + sum, 4) in the same encoding.  Encodings: each state gets one of the 8
codes (up to permuting and negating wires: 140 classes).  For every encoding
the smallest block is found by exact synthesis; the slope of a chain is
size / k.

Usage: python thr4_blocks.py <basis> <k> <max_size> [timeout]
"""

import itertools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from exact import synth, SAT, UNSAT  # noqa: E402

S = 5


def step(s, a):
    return min(s + a, S - 1)


def canon_encodings():
    seen = set()
    res = []
    for E in itertools.permutations(range(8), S):
        best = None
        for perm in itertools.permutations(range(3)):
            for negm in range(8):
                F = []
                for c in E:
                    bits = [(c >> i) & 1 for i in range(3)]
                    nb = [bits[perm[i]] for i in range(3)]
                    d = sum(b << i for i, b in enumerate(nb)) ^ negm
                    F.append(d)
                F = tuple(F)
                if best is None or F < best:
                    best = F
        if best not in seen:
            seen.add(best)
            res.append(best)
    return res


def bits(c):
    return tuple((c >> i) & 1 for i in range(3))


def rows_mid(E, k):
    rows = []
    for s in range(S):
        for xs in itertools.product((0, 1), repeat=k):
            rows.append((bits(E[s]) + xs + (0,), frozenset([bits(E[step(s, sum(xs))])])))
    return rows


def main():
    basis, k, max_size = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    to = int(sys.argv[4]) if len(sys.argv) > 4 else 60
    encs = canon_encodings()
    print(len(encs), 'encodings', flush=True)
    out = 'thr4_blocks_%s_k%d.json' % (basis, k)
    res = json.load(open(out)) if os.path.exists(out) else {}
    for E in encs:
        key = ','.join(map(str, E))
        if key in res:
            continue
        rows = rows_mid(E, k)
        best = None
        status = 'unknown'
        for size in range(max_size, -1, -1):
            st, c = synth(3 + k + 1, 3, rows, size, basis, to)
            if st == SAT:
                best = size
                continue
            status = 'proven' if st == UNSAT else 'timeout'
            break
        res[key] = (best, status)
        if best is not None:
            print(key, best, status, flush=True)
        json.dump(res, open(out, 'w'))
    vals = sorted((v[0], k_) for k_, v in res.items() if v[0] is not None)
    print('best', vals[:10])


if __name__ == '__main__':
    main()
