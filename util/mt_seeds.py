"""New starting points for the mockturtle walk (util/mtx).

For a target (f, n) over B2, build equivalent but structurally different
circuits from other stored circuits and let mtx compress them:
  * restrictions: g_{n+j}(x, consts) for g in {f, the next threshold/exact
    function} and j = 1, 2 (e.g. THR4_{n+1}(x, 1) = THR3_n);
  * SORT cones: [s >= k] is an output of SORT_n, EXACT_k = y_k & ~y_{k+1};
  * cross formulas: EXACT_k = THR_k & ~THR_{k+1}, THR_{k+1} = THR_k & ~EXACT_k.
Each candidate is checked before the walk; results go through store.save.

Usage: python mt_seeds.py funcs nmin nmax T [jobs]
"""
import itertools
import multiprocessing as mp
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tools  # noqa: E402
from xaig import XAIG, neg  # noqa: E402
from store import best_circuit, best_size, save  # noqa: E402
from verify import check  # noqa: E402

KTH = {'threshold2': 2, 'threshold3': 3, 'threshold4': 4}
EXK = {'exact2': 2, 'exact3': 3}
THR_NAME = {1: None, 2: 'threshold2', 3: 'threshold3', 4: 'threshold4'}
EX_NAME = {2: 'exact2', 3: 'exact3'}


def restrict(c, n, consts):
    d = XAIG(n)
    outs = d.compose(c, d.inputs() + list(consts))
    d.outputs = outs
    return d


def single(d, lit, names):
    d.outputs = [lit]
    d.output_names = names
    return d.cleanup()


def sort_lit(d, sc, n, k):
    """[s >= k] from the SORT_n circuit composed in d (y_i = [s >= n+1-i])."""
    outs = d.compose(sc, d.inputs())
    return outs[n - k]


def seeds(f, n):
    names = best_circuit(f, 'b2', n).output_names
    res = []
    # restrictions of f and of the next function in the family
    srcs = [f]
    if f in KTH and THR_NAME.get(KTH[f] + 1):
        srcs.append(THR_NAME[KTH[f] + 1])
    if f in EXK and EX_NAME.get(EXK[f] + 1):
        srcs.append(EX_NAME[EXK[f] + 1])
    for g in srcs:
        for j in (1, 2):
            c = best_circuit(g, 'b2', n + j)
            if c is None:
                continue
            for consts in itertools.product((0, 1), repeat=j):
                d = restrict(c, n, consts)
                if len(d.outputs) == 1:
                    res.append(('%s_%d(x,%s)' % (g, n + j, ''.join(map(str, consts))), single(d, d.outputs[0], names)))
    # SORT cone
    sc = best_circuit('sort', 'b2', n)
    k = KTH.get(f) or EXK.get(f) or (n // 2 + 1 if f == 'majority' else None)
    if sc is not None and k is not None and k <= n:
        d = XAIG(n)
        a = sort_lit(d, sc, n, k)
        if f in EXK:
            b = d.compose(sc, d.inputs())[n - k - 1] if k + 1 <= n else 0
            a = d.AND(a, neg(b))
        res.append(('SORT_%d cone' % n, single(d, a, names)))
    # cross formulas
    if f in EXK:
        k = EXK[f]
        A, B = THR_NAME[k], THR_NAME.get(k + 1)
        if A and B:
            d = XAIG(n)
            a = d.compose(best_circuit(A, 'b2', n), d.inputs())[0]
            b = d.compose(best_circuit(B, 'b2', n), d.inputs())[0]
            res.append(('%s&~%s' % (A, B), single(d, d.AND(a, neg(b)), names)))
    if f in KTH and EX_NAME.get(KTH[f] - 1):
        k = KTH[f]
        A, B = THR_NAME[k - 1], EX_NAME[k - 1]
        d = XAIG(n)
        a = d.compose(best_circuit(A, 'b2', n), d.inputs())[0]
        b = d.compose(best_circuit(B, 'b2', n), d.inputs())[0]
        res.append(('%s&~%s' % (A, B), single(d, d.AND(a, neg(b)), names)))
    return [(name, c) for name, c in res if check(c, f, n)[0]]


def job(a):
    f, n, name, T = a
    try:
        cands = dict(seeds(f, n))
    except Exception as e:  # noqa: BLE001
        return f, n, name, None, None, False, repr(e)
    if name not in cands:
        return f, n, name, None, None, False, 'n/a'
    c = cands[name]
    seed = random.randint(1, 10 ** 6)
    before = best_size(f, 'b2', n)
    r = tools.mockturtle(c, 'b2', T=T, seed=seed)
    ok = r is not None and save(r, f, 'b2', n, 'mt seeded from %s (T=%d, seed=%d)' % (name, T, seed), verbose=False)
    return f, n, name, before, (c.size(), r.size() if r else None), ok, ''


def main():
    funcs = sys.argv[1].split(',')
    n0, n1, T = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    J = int(sys.argv[5]) if len(sys.argv) > 5 else 4
    jobs = []
    for n in range(n0, n1 + 1):
        for f in funcs:
            for name, _ in seeds(f, n):
                if name.endswith(',10)'):
                    continue
                jobs.append((f, n, name, T))
    print(len(jobs), 'jobs', flush=True)
    with mp.Pool(J) as p:
        for r in p.imap_unordered(job, jobs):
            print(*r[:5], '*' if r[5] else '', r[6], flush=True)


if __name__ == '__main__':
    main()
