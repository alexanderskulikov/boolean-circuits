"""More starting points for the mockturtle walk: restrictions of ANY stored
circuit (any function, B2 or U2, N = n+1..n+D inputs) that compute the target
on n inputs.  Because all functions are symmetric, a restriction with o ones
and z zeros computes v[s] = g[s + o], so candidates are found from the
specifications alone.  Single outputs (possibly negated) and, for
multi-output functions, AND of two (possibly negated) outputs are used.

Usage: python mt_seeds2.py targets nmin nmax T [D] [jobs]
"""
import itertools
import multiprocessing as mp
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tools  # noqa: E402
from spec import spec, FUNCTIONS, is_trivial  # noqa: E402
from xaig import XAIG, neg  # noqa: E402
from store import best_circuit, best_size, save  # noqa: E402


def candidates(f, n, D):
    target = spec(f, n)[0]
    res = []
    for g in FUNCTIONS:
        for N in range(n + 1, min(63, n + D) + 1):
            if is_trivial(g, N):
                continue
            G = spec(g, N)
            for o in range(0, N - n + 1):
                outs = [[G[j][s + o] for s in range(n + 1)] for j in range(len(G))]
                found = False
                for j, v in enumerate(outs):
                    for ng in (0, 1):
                        if not found and [x ^ ng for x in v] == target:
                            res.append((g, N, o, ((j, ng),)))
                            found = True
                if not found and len(outs) > 1 and g in ('sort', 'sum', 'aox'):
                    for j1, j2 in itertools.combinations(range(len(outs)), 2):
                        for n1, n2 in itertools.product((0, 1), repeat=2):
                            if not found and [(a ^ n1) & (b ^ n2) for a, b in zip(outs[j1], outs[j2])] == target:
                                res.append((g, N, o, ((j1, n1), (j2, n2))))
                                found = True
    return res


def build(f, n, cand, basis):
    g, N, o, lits = cand
    c = best_circuit(g, basis, N)
    if c is None:
        return None
    d = XAIG(n)
    outs = d.compose(c, d.inputs() + [1] * o + [0] * (N - n - o))
    ls = [outs[j] ^ ng for j, ng in lits]
    out = ls[0] if len(ls) == 1 else d.AND(ls[0], ls[1])
    d.outputs = [out]
    d.output_names = best_circuit(f, 'b2', n).output_names
    return d.cleanup()


def job(a):
    f, n, cand, basis, T = a
    try:
        c = build(f, n, cand, basis)
    except Exception as e:  # noqa: BLE001
        return f, n, cand, basis, None, None, False, repr(e)
    if c is None:
        return f, n, cand, basis, None, None, False, 'none'
    before = best_size(f, 'b2', n)
    name = '%s_%s_%d(x,1^%d,0^%d)[%s]' % (cand[0], basis, cand[1], cand[2], cand[1] - n - cand[2],
                                         '&'.join(('~' if ng else '') + 'y%d' % j for j, ng in cand[3]))
    seed = random.randint(1, 10 ** 6)
    r = tools.mockturtle(c, 'b2', T=T, seed=seed)
    ok = r is not None and save(r, f, 'b2', n, 'mt seeded from %s (T=%d, seed=%d)' % (name, T, seed), verbose=False)
    return f, n, name, basis, before, (c.size(), r.size() if r else None), ok, ''


def main():
    targets = sys.argv[1].split(',')
    n0, n1, T = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    D = int(sys.argv[5]) if len(sys.argv) > 5 else 4
    J = int(sys.argv[6]) if len(sys.argv) > 6 else 4
    jobs = []
    for n in range(n0, n1 + 1):
        for f in targets:
            for cand in candidates(f, n, D):
                for basis in ('b2', 'u2'):
                    jobs.append((f, n, cand, basis, T))
    random.shuffle(jobs)
    print(len(jobs), 'jobs', flush=True)
    with mp.Pool(J) as p:
        for r in p.imap_unordered(job, jobs):
            print(*r[:6], '*' if r[6] else '', r[7], flush=True)


if __name__ == '__main__':
    main()
