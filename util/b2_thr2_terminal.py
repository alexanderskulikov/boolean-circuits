"""Prove C_B2(THR2 on 5 inputs) >= 10 by SAT; see util/b2_lower_bounds.md.

A minimal circuit with at most 9 gates would have exactly 9 gates, every
input of fanout at most 2, and both successors of a fanout-2 input
nonconstant under that input = 0 (written proof). The script adds these
constraints to the default exact.py encoding (complete single-choice
symmetry, first gate on inputs 1 and 2), takes input 1 of fanout 2, splits
on its second successor gate (and, when that is the second gate, on that
gate's pair and truth table), and checks every cube is UNSAT.

Solvers: kissat (default if found), or 'cadical' (python-sat CaDiCaL 1.9.5),
or a CaDiCaL binary path with --lrat, whose proofs are then checked by
check_lrat.py. CNF files stay in work/b2_thr2_terminal (ignored).
"""

import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exact  # noqa: E402
from spec import spec  # noqa: E402
from store import REPO, best_path  # noqa: E402

N, SIZE = 5, 9


def strong_cnf(fname, n, size):
    """Return (header nvars, clauses, sel, f) for the constrained encoding."""
    rows = exact.symmetric_rows(spec(fname, n), n)
    m = len(spec(fname, n))
    R = len(rows)
    captured = []

    def capture(clauses, nvars, timeout, solver):
        captured.append((list(clauses), nvars))
        return False

    previous = exact._solve
    exact._solve = capture
    try:
        exact.synth(n, m, rows, size, 'b2')
    finally:
        exact._solve = previous
    clauses, nvars = captured[0]
    top = size * R
    f = {}
    for i in range(n, n + size):
        f[i] = (top + 1, top + 2, top + 3)  # f(0,1), f(1,0), f(1,1)
        top += 3
    sel = {}
    for i in range(n, n + size):
        for j, k in itertools.combinations(range(i), 2):
            top += 1
            sel[i, j, k] = top
    # Single choices, first gate on inputs 1 and 2 (as b2_lower_bounds.export_cnf).
    clauses.append([sel[n, 0, 1]])
    for i in range(n, n + size):
        pairs = [sel[i, j, k] for j, k in itertools.combinations(range(i), 2)]
        clauses.extend([-a, -b] for a, b in itertools.combinations(pairs, 2))
    for _ in range(m):
        top += 1  # output negation
        clauses.extend([-a, -b] for a, b in itertools.combinations(range(top + 1, top + n + size + 1), 2))
        top += n + size
    assert top == nvars, 'exact.py variable layout changed'
    gates = range(n, n + size)
    for j in range(n):
        used, uses = {}, {}
        for i in gates:
            nvars += 1
            used[i] = nvars
            # Using j as first input, x_j = 0 leaves (0, f01); as second, (0, f10).
            uses[i] = [(sel[i, a, b], f[i][0] if a == j else f[i][1])
                       for a, b in itertools.combinations(range(i), 2) if j in (a, b)]
            clauses.append([-used[i]] + [s for s, _ in uses[i]])
            clauses.extend([-s, used[i]] for s, _ in uses[i])
        for a, b, c in itertools.combinations(gates, 3):  # fanout <= 2
            clauses.append([-used[a], -used[b], -used[c]])
        for i1, i2 in itertools.permutations(gates, 2):  # fanout 2 => nonconstant at 0
            for s, nonconstant in uses[i1]:
                clauses.append([-s, -used[i2], nonconstant])
    return nvars, clauses, sel, f


def cubes(n, size, sel, f):
    first = n
    for second in range(n + 1, n + size):
        base = [[sel[second, a, b] for a, b in itertools.combinations(range(second), 2) if a == 0]]
        for i in range(n + 1, second):
            base += [[-sel[i, a, b]] for a, b in itertools.combinations(range(i), 2) if a == 0]
        if second > first + 1:
            yield 'second%d' % second, base
            continue
        for k in range(1, second):
            for table in itertools.product((0, 1), repeat=3):
                if table == (0, 0, 0):
                    continue
                units = [[sel[second, 0, k]]] + [[f[second][p] if table[p] else -f[second][p]]
                                                  for p in range(3)]
                yield 'second%d_pair0%d_tt%d%d%d' % ((second, k) + table), base + units


def write(path, nvars, clauses):
    with open(path, 'w') as out:
        out.write('p cnf %d %d\n' % (nvars, len(clauses)))
        for c in clauses:
            out.write(' '.join(map(str, c)) + ' 0\n')


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def solve(path, solver, timeout):
    if solver == 'cadical':
        from pysat.formula import CNF
        from pysat.solvers import Solver
        with Solver(name='cadical195', bootstrap_with=CNF(from_file=str(path)).clauses) as s:
            return 'SAT' if s.solve() else 'UNSAT', None
    if 'cadical' in os.path.basename(solver):
        proof = str(path) + '.lrat'
        r = subprocess.run([solver, '-q', '--lrat', '--no-binary', '-t', str(timeout), str(path), proof])
        status = {10: 'SAT', 20: 'UNSAT'}.get(r.returncode, 'UNKNOWN')
        if status == 'UNSAT':
            from check_lrat import check
            return status, check(Path(path), Path(proof))
        return status, None
    r = subprocess.run(['timeout', str(timeout), solver, '-q', str(path)], stdout=subprocess.DEVNULL)
    return {10: 'SAT', 20: 'UNSAT'}.get(r.returncode, 'UNKNOWN'), None


def positive_control():
    """The added constraints are satisfiable and decode correctly on THR2(4), 7 gates."""
    nvars, clauses, sel, f = strong_cnf('threshold2', 4, 7)
    from pysat.solvers import Solver
    with Solver(name='cadical195', bootstrap_with=clauses) as s:
        assert s.solve()
        model = set(l for l in s.get_model() if l > 0)
    for j in range(4):
        succ = [(i, a == j) for (i, a, b), v in sel.items() if v in model and j in (a, b)]
        assert len(succ) <= 2
        if len(succ) == 2:
            assert all(f[i][0 if first else 1] in model for i, first in succ)
    return True


def main():
    default = next((p for p in (os.environ.get('KISSAT', ''), '/usr/local/bin/kissat',
                                '/usr/local/lib/python3.13/dist-packages/sage_wheels/bin/kissat')
                    if p and os.path.exists(p)), 'cadical')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--solver', default=default)
    parser.add_argument('--timeout', type=int, default=36000)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    work = Path(REPO) / 'work/b2_thr2_terminal'
    work.mkdir(parents=True, exist_ok=True)
    nvars, clauses, sel, f = strong_cnf('threshold2', N, SIZE)
    jobs = []
    for name, extra in cubes(N, SIZE, sel, f):
        path = work / (name + '.cnf')
        write(path, nvars, clauses + extra)
        jobs.append((name, path))
    from concurrent.futures import ThreadPoolExecutor
    def run(job):
        start = time.time()
        status, lrat = solve(job[1], args.solver, args.timeout)
        print(job[0], status, '%.0fs' % (time.time() - start), flush=True)
        return {'cube': job[0], 'status': status, 'seconds': round(time.time() - start),
                'cnf_sha256': sha256(job[1]), 'lrat_check': lrat}
    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(run, jobs))
    assert all(r['status'] == 'UNSAT' for r in results), 'not every cube is UNSAT'
    upper, witness = best_path('threshold2', 'b2', N)
    assert upper == SIZE + 1
    report = {'claim': 'C_B2(THR2 on 5 inputs) >= 10, hence = 10',
              'proof': 'util/b2_lower_bounds.md',
              'solver': os.path.basename(args.solver),
              'script_sha256': sha256(__file__),
              'positive_control_thr2_n4_size7': positive_control(),
              'cubes': results,
              'witness': str(Path(witness).relative_to(REPO))}
    target = Path(REPO) / 'util/data/b2_thr2_terminal.json'
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(target)


if __name__ == '__main__':
    main()
