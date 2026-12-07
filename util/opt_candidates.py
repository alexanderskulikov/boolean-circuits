"""Optimize alternative starting circuits (not the stored best): circuits for
single-output functions derived from the best SUM_N circuits (from_sum.py).
Runs ABC (U2) and eSLIM on each candidate and stores improvements.

Usage: python opt_candidates.py <function> [jobs] [eslim seconds]
"""

import multiprocessing as mp
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import is_trivial, NMAX  # noqa: E402
from store import best_circuit, best_size, save  # noqa: E402
from from_sum import derive  # noqa: E402
import tools  # noqa: E402


def work(args):
    f, basis, n, T = args
    sums = {N: best_circuit('sum', basis, N) for N in range(n, NMAX + 1)}
    r = derive(f, n, basis, sums)
    if not r:
        return None
    c, src = r
    start = c.size()
    cands = [c]
    if basis == 'u2':
        for s in ('deep', 'dch'):
            a = tools.abc_u2(c, s, T=60)
            if a is not None:
                cands.append(a)
    c = min(cands, key=lambda x: x.size())
    e = tools.eslim(c, basis, T=T)
    if e is not None:
        cands.append(e)
    c = min(cands, key=lambda x: x.size())
    src = src + ' + ABC/eSLIM'
    if c.is_aig():
        save(c, f, 'u2', n, src, verbose=False)
    save(c, f, 'b2', n, src, verbose=False)
    return f, basis, n, start, c.size(), best_size(f, basis, n)


if __name__ == '__main__':
    f = sys.argv[1]
    jobs = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    T = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    todo = [(f, b, n, T) for n in range(NMAX, 1, -1) for b in ('b2', 'u2') if not is_trivial(f, n)]
    with mp.Pool(jobs) as p:
        for r in p.imap_unordered(work, todo):
            if r:
                print('%s %s n=%d: derived %d -> optimized %d; best now %d' % r, flush=True)
