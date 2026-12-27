"""Cross-seeded mockturtle walks: start TARGET from A & ~B built from the stored
B2 circuits (EXACT2 = THR2 & ~THR3, THR3 = THR2 & ~EXACT2, ...), then run util/mtx.
Usage: python mt_cross.py targets nmin nmax T"""
import sys, random, multiprocessing as mp
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tools
from xaig import XAIG, neg
from store import best_circuit, best_size, save
# target = A & ~B
PAIRS = {'exact2': ('threshold2', 'threshold3'), 'threshold3': ('threshold2', 'exact2'),
         'exact3': ('threshold3', 'threshold4'), 'threshold4': ('threshold3', 'exact3')}
def job(a):
    target, n, T = a
    A, B = PAIRS[target]
    ca, cb = best_circuit(A, 'b2', n), best_circuit(B, 'b2', n)
    d = XAIG(n)
    x = d.compose(ca, d.inputs())[0]; y = d.compose(cb, d.inputs())[0]
    d.outputs = [d.AND(x, neg(y))]
    d.output_names = best_circuit(target, 'b2', n).output_names
    d = d.cleanup()
    seed = random.randint(1, 10**6)
    r = tools.mockturtle(d, 'b2', T=T, seed=seed)
    before = best_size(target, 'b2', n)
    ok = r is not None and save(r, target, 'b2', n, 'mt cross-seeded from %s & ~%s (T=%d, seed=%d)' % (A.upper(), B.upper(), T, seed), verbose=False)
    return target, n, before, d.size(), r.size() if r else None, ok
if __name__ == '__main__':
    targets = sys.argv[1].split(','); n0, n1, T = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    jobs = [(t, n, T) for n in range(n0, n1) for t in targets]
    with mp.Pool(4) as p:
        for r in p.imap_unordered(job, jobs):
            print(*r[:5], '*' if r[5] else '', flush=True)
