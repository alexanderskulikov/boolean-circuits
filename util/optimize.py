"""Improve the stored circuits with ABC and eSLIM, in parallel.

Each job takes the current best circuit for (function, basis, n), runs one
tool on it and stores the result if it is smaller (after exhaustive
verification).  A U2 result is also tried as a B2 circuit.

Usage: python optimize.py [--jobs J] [--rounds R] [--eslim T] [--abc-T T]
                          [--mt T] [--funcs f1,f2] [--bases b2,u2] [--nmin a] [--nmax b]
"""

import argparse
import multiprocessing as mp
import os
import random
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import FUNCTIONS, is_trivial  # noqa: E402
from store import best_circuit, best_size, save  # noqa: E402
import tools  # noqa: E402


def job(args):
    fname, basis, n, tool, T, seed = args
    try:
        c = best_circuit(fname, basis, n)
        if c is None and basis == 'u2':
            return None
        if c is None:
            return None
        before = c.size()
        t0 = time.time()
        if tool == 'eslim':
            r = tools.eslim(c, basis, T=T, seed=seed)
        elif tool == 'eslim_from_u2':
            cu = best_circuit(fname, 'u2', n)
            r = tools.eslim(cu, 'b2', T=T, seed=seed) if cu is not None else None
        elif tool == 'mt':
            r = tools.mockturtle(c, basis, T=T, seed=seed)
        elif tool == 'mt_eslim':
            # perturb with mockturtle, then reoptimize with eSLIM
            r0 = tools.mockturtle(c, basis, T=max(10, T // 6), seed=seed, alt=True)
            r = tools.eslim(r0, basis, T=T, seed=seed) if r0 is not None else None
            if r is not None and r0.size() < r.size():
                r = r0
        elif tool == 'mt_from_b2':
            cb = best_circuit(fname, 'b2', n)
            r = tools.mockturtle(cb, 'u2', T=T, seed=seed) if cb is not None else None
        elif tool == 'mt_from_u2':
            cu = best_circuit(fname, 'u2', n)
            r = tools.mockturtle(cu, 'b2', T=T, seed=seed) if cu is not None else None
        elif tool == 'ci':
            r = tools.circuit_improvement(c, basis, T=T)
        elif tool.startswith('abc_u2:'):
            r = tools.abc_u2(c, tool.split(':', 1)[1], T=T, seed=seed)
        elif tool.startswith('abc_b2:'):
            r = tools.abc_b2(c, tool.split(':', 1)[1])
        else:
            raise ValueError(tool)
        if r is None:
            return (fname, basis, n, tool, before, None, time.time() - t0)
        src = '%s (T=%s, seed=%s)' % (tool, T, seed)
        ok = False
        if r.is_aig():
            ok |= save(r, fname, 'u2', n, src)
        ok |= save(r, fname, 'b2', n, src)
        return (fname, basis, n, tool, before, r.size(), time.time() - t0)
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        return None


def make_jobs(funcs, bases, ns, eslim_T, abc_T, rnd, ci_T=0, mt_T=0, mte_T=0):
    jobs = []
    for f in funcs:
        for n in ns:
            if is_trivial(f, n):
                continue
            for b in bases:
                seed = random.randint(1, 10 ** 6)
                if mte_T:
                    jobs.append((f, b, n, 'mt_eslim', mte_T, seed))
                if mt_T:
                    jobs.append((f, b, n, 'mt', mt_T, seed))
                    if b == 'b2' and rnd == 0:
                        jobs.append((f, b, n, 'mt_from_u2', mt_T, seed))
                    if b == 'u2' and rnd == 0:
                        jobs.append((f, b, n, 'mt_from_b2', mt_T, seed))
                if b == 'u2':
                    if abc_T:
                        jobs.append((f, b, n, 'abc_u2:deep', abc_T, seed))
                        if rnd == 0:
                            jobs.append((f, b, n, 'abc_u2:resyn', abc_T, seed))
                            jobs.append((f, b, n, 'abc_u2:dch', abc_T, seed))
                    if eslim_T:
                        jobs.append((f, b, n, 'eslim', eslim_T, seed))
                    if ci_T:
                        jobs.append((f, b, n, 'ci', ci_T, seed))
                else:
                    if ci_T:
                        jobs.append((f, b, n, 'ci', ci_T, seed))
                    if eslim_T:
                        jobs.append((f, b, n, 'eslim', eslim_T, seed))
                        if rnd == 0:
                            jobs.append((f, b, n, 'eslim_from_u2', eslim_T, seed))
                    if rnd == 0 and abc_T:
                        jobs.append((f, b, n, 'abc_b2:dch; resyn2', abc_T, seed))
    return jobs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jobs', type=int, default=8)
    ap.add_argument('--rounds', type=int, default=1)
    ap.add_argument('--eslim', type=int, default=120)
    ap.add_argument('--abc-T', type=int, default=30)
    ap.add_argument('--ci', type=int, default=0, help='circuit_improvement time limit (0 = off)')
    ap.add_argument('--mt', type=int, default=0, help='mockturtle random-walk time limit (0 = off)')
    ap.add_argument('--mt-eslim', type=int, default=0, help='mockturtle perturbation + eSLIM time limit')
    ap.add_argument('--funcs', default=','.join(FUNCTIONS))
    ap.add_argument('--bases', default='b2,u2')
    ap.add_argument('--nmin', type=int, default=2)
    ap.add_argument('--nmax', type=int, default=63)
    a = ap.parse_args()
    funcs = a.funcs.split(',')
    bases = a.bases.split(',')
    ns = list(range(a.nmin, a.nmax + 1))
    for rnd in range(a.rounds):
        jobs = make_jobs(funcs, bases, ns, a.eslim, a.abc_T, rnd, a.ci, a.mt, a.mt_eslim)
        # larger n first: they take longest
        jobs.sort(key=lambda j: -j[2])
        print('round %d: %d jobs' % (rnd, len(jobs)), flush=True)
        with mp.Pool(a.jobs) as pool:
            for res in pool.imap_unordered(job, jobs):
                if res:
                    f, b, n, tool, before, after, dt = res
                    mark = ' *' if after is not None and after < before else ''
                    print('%s %s n=%d %s: %s -> %s (%.0fs)%s' % (f, b, n, tool, before, after, dt, mark), flush=True)


if __name__ == '__main__':
    main()
