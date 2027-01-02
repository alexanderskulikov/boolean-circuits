"""SAT-based exact synthesis (Kojevnikov-Kulikov-Yaroslavtsev encoding).

Finds a circuit with exactly `size` gates over B2 or U2 (NOT gates are free,
so all gates are normalized: f(0,0) = 0, outputs may be negated), or proves
that none exists.

A specification is a list of rows (input_tuple, outs), where outs is either
  * a tuple of m values in {0, 1, None} (None = don't care), or
  * a set of allowed m-tuples (a relation, e.g. "any code of state s").
Rows that are not listed are don't cares.
"""

import itertools
from contextvars import ContextVar
import os
import sys
import threading

from pysat.solvers import Solver

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG  # noqa: E402

SAT, UNSAT, UNKNOWN = 'sat', 'unsat', 'unknown'

# Opt-in per worker. Existing synthesis calls retain their original encoding.
SELECTION_ONEHOT = ContextVar('circuit_synthesis_selection_onehot', default=False)


CADICAL = os.environ.get('CADICAL', os.path.expanduser('~/github/cadical/build/cadical'))


def _solve(clauses, nvars, timeout, solver):
    """Returns the set of true variables, False if UNSAT, None if unknown."""
    if solver == 'ext' and not os.path.exists(CADICAL):
        solver = 'glucose4'  # no external binary; python-sat's CaDiCaL cannot be interrupted
    if solver == 'ext':
        import subprocess
        import tempfile
        with tempfile.NamedTemporaryFile('w', suffix='.cnf', delete=False) as f:
            f.write('p cnf %d %d\n' % (nvars, len(clauses)))
            for cl in clauses:
                f.write(' '.join(map(str, cl)) + ' 0\n')
            path = f.name
        try:
            p = subprocess.run([CADICAL, '-q', '-t', str(int(timeout or 0) or 100000), path],
                               stdout=subprocess.PIPE, text=True)
        finally:
            os.remove(path)
        if p.returncode == 20:
            return False
        if p.returncode != 10:
            return None
        model = set()
        for line in p.stdout.split('\n'):
            if line.startswith('v'):
                model.update(int(x) for x in line[1:].split() if int(x) > 0)
        return model
    with Solver(name=solver, bootstrap_with=clauses) as s:
        timer = None
        if timeout:
            timer = threading.Timer(timeout, s.interrupt)
            timer.start()
        try:
            res = s.solve_limited(expect_interrupt=True)
        finally:
            if timer:
                timer.cancel()
        if res is None:
            return None
        if not res:
            return False
        return set(l for l in s.get_model() if l > 0)


class _Vars:
    def __init__(self):
        self.n = 0

    def new(self):
        self.n += 1
        return self.n


def _at_most_one(clauses, variables, literals):
    """Linear-size sequential AMO, with fresh variables from the shared pool."""
    if len(literals)<2:
        return
    previous=variables.new()
    clauses.append([-literals[0],previous])
    for literal in literals[1:-1]:
        current=variables.new()
        clauses.extend(([-literal,current],[-previous,current],[-literal,-previous]))
        previous=current
    clauses.append([-literals[-1],-previous])


def synth(n_in, m, rows, size, basis='b2', timeout=60, solver='ext',
          first_gate_pair=None, ordered_outputs=(), first_gate_tt=None,
          selection_onehot=None):
    """Returns (status, circuit or None).

    Optional symmetry restrictions are caller-supplied. A restricted UNSAT
    result only covers those restrictions unless their completeness has
    been established for the particular relation.

    selection_onehot optionally normalizes fanin/output selectors to exactly
    one choice, using sequential cardinality constraints. Every actual
    circuit of the requested size still has a representation. The default
    is the per-worker SELECTION_ONEHOT context (False unless opted in).
    """
    if selection_onehot is None:
        selection_onehot=SELECTION_ONEHOT.get()
    V = _Vars()
    clauses = []
    R = len(rows)
    N = n_in + size
    # values: for inputs constants, for gates variables
    val = {}
    for i in range(n_in):
        for r, (inp, _) in enumerate(rows):
            val[i, r] = bool(inp[i])
    for i in range(n_in, N):
        for r in range(R):
            val[i, r] = V.new()
    f = {}
    for i in range(n_in, N):
        for p in (1, 2, 3):
            f[i, p] = V.new()
        f01, f10, f11 = f[i, 1], f[i, 2], f[i, 3]
        # non-degenerate: not const 0, not projection a (0,1,1), not projection b (1,0,1)
        clauses.append([f01, f10, f11])
        clauses.append([f01, -f10, -f11])
        clauses.append([-f01, f10, -f11])
        if basis == 'u2':
            clauses.append([-f01, -f10, f11])  # no XOR
    if first_gate_tt is not None:
        assert size>0 and len(first_gate_tt)==4 and first_gate_tt[0]=='0'
        assert set(first_gate_tt)<={'0','1'}
        for p in (1,2,3):
            clauses.append([f[n_in,p] if first_gate_tt[p]=='1' else -f[n_in,p]])
    sel = {}
    for i in range(n_in, N):
        pairs = list(itertools.combinations(range(i), 2))
        for (j, k) in pairs:
            sel[i, j, k] = V.new()
        clauses.append([sel[i, j, k] for (j, k) in pairs])
        if selection_onehot:
            _at_most_one(clauses,V,[sel[i,j,k] for j,k in pairs])
    if first_gate_pair is not None:
        j,k=sorted(first_gate_pair)
        assert size>0 and 0<=j<k<n_in
        clauses.append([sel[n_in,j,k]])

    def lit_eq(node, r, v):
        """Literal 'value of node on row r == v'; True/False for inputs."""
        x = val[node, r]
        if isinstance(x, bool):
            return x == bool(v)
        return x if v else -x

    def add(cl):
        out = []
        for l in cl:
            if l is True:
                return
            if l is False:
                continue
            out.append(l)
        clauses.append(out)

    for i in range(n_in, N):
        for (j, k) in itertools.combinations(range(i), 2):
            s = sel[i, j, k]
            for r in range(R):
                for a in (0, 1):
                    for b in (0, 1):
                        la, lb = lit_eq(j, r, 1 - a), lit_eq(k, r, 1 - b)
                        if la is True or lb is True:
                            continue
                        p = 2 * a + b
                        for c in (0, 1):
                            if p == 0:
                                if c == 1:
                                    add([-s, la, lb, -val[i, r]])
                                continue
                            fl = -f[i, p] if c else f[i, p]
                            add([-s, la, lb, val[i, r] if c else -val[i, r], fl])
    # symmetry breaking: if gate i does not use gate i-1, the pairs of gates
    # i-1 and i are in lexicographic order
    for i in range(n_in + 1, N):
        pi = list(itertools.combinations(range(i), 2))
        pq = list(itertools.combinations(range(i - 1), 2))
        for p in pi:
            if i - 1 in p:
                continue
            for q in pq:
                if q > p:
                    clauses.append([-sel[i, p[0], p[1]], -sel[i - 1, q[0], q[1]]])
    # outputs
    out = {}
    neg = {}
    for h in range(m):
        neg[h] = V.new()
        for i in range(N):
            out[h, i] = V.new()
        clauses.append([out[h, i] for i in range(N)])
        if selection_onehot:
            _at_most_one(clauses,V,[out[h,i] for i in range(N)])
    for a,b in ordered_outputs:
        assert 0<=a<b<m
        for i in range(N):
            for j in range(i):
                clauses.append([-out[a,i],-out[b,j]])
    relation = any(isinstance(o, (set, frozenset)) for _, o in rows)
    if relation:
        y = {}
        for h in range(m):
            for r in range(R):
                y[h, r] = V.new()
                for i in range(N):
                    for v in (0, 1):
                        # out[h,i] & val[i,r]==v -> y == v ^ neg
                        lv = lit_eq(i, r, 1 - v)
                        add([-out[h, i], lv, neg[h], y[h, r] if v else -y[h, r]])
                        add([-out[h, i], lv, -neg[h], -y[h, r] if v else y[h, r]])
        for r, (_, allowed) in enumerate(rows):
            if isinstance(allowed, (set, frozenset)):
                for t in itertools.product((0, 1), repeat=m):
                    if t not in allowed:
                        add([-y[h, r] if t[h] else y[h, r] for h in range(m)])
            else:
                for h, v in enumerate(allowed):
                    if v is not None:
                        clauses.append([y[h, r] if v else -y[h, r]])
    else:
        for r, (_, outs) in enumerate(rows):
            for h, v in enumerate(outs):
                if v is None:
                    continue
                for i in range(N):
                    # val == v ^ neg
                    add([-out[h, i], neg[h], lit_eq(i, r, v)])
                    add([-out[h, i], -neg[h], lit_eq(i, r, 1 - v)])
    # every gate is used
    for i in range(n_in, N):
        cl = [out[h, i] for h in range(m)]
        for l in range(i + 1, N):
            for (j, k) in itertools.combinations(range(l), 2):
                if i in (j, k):
                    cl.append(sel[l, j, k])
        clauses.append(cl)

    model = _solve(clauses, V.n, timeout, solver)
    if model is None:
        return UNKNOWN, None
    if model is False:
        return UNSAT, None

    c = XAIG(n_in)
    lit = {i: 2 * (i + 1) for i in range(n_in)}
    for i in range(n_in, N):
        for (j, k) in itertools.combinations(range(i), 2):
            if sel[i, j, k] in model:
                break
        tt = '0' + ''.join('1' if f[i, p] in model else '0' for p in (1, 2, 3))
        lit[i] = c.gate_tt(tt, lit[j], lit[k])
    outs = []
    for h in range(m):
        i = next(i for i in range(N) if out[h, i] in model)
        outs.append(lit[i] ^ (1 if neg[h] in model else 0))
    c.outputs = outs
    return SAT, c


def minimize(n_in, m, rows, basis='b2', start=None, lo=0, timeout=60, verbose=False):
    """Smallest size found, scanning sizes upward from lo.  Returns
    (size, circuit, proven) where proven means all smaller sizes are UNSAT."""
    proven = True
    for s in range(lo, (start or 40) + 1):
        if s == 0:
            # outputs must be inputs (possibly negated)
            st, c = synth(n_in, m, rows, 0, basis, timeout)
        else:
            st, c = synth(n_in, m, rows, s, basis, timeout)
        if verbose:
            print('  size', s, st, flush=True)
        if st == SAT:
            return s, c, proven
        if st == UNKNOWN:
            proven = False
    return None, None, False


def check_rows(c, rows):
    """Evaluate c on the rows (for testing)."""
    for inp, outs in rows:
        vals = {0: 0}
        for i, x in enumerate(inp):
            vals[i + 1] = x
        for v in range(c.n + 1, len(c.nodes)):
            k, a, b = c.nodes[v]
            x = vals[a >> 1] ^ (a & 1)
            y = vals[b >> 1] ^ (b & 1)
            vals[v] = (x & y) if k == 'AND' else (x ^ y)
        got = tuple(vals[l >> 1] ^ (l & 1) for l in c.outputs)
        if isinstance(outs, (set, frozenset)):
            if got not in outs:
                return False
        elif any(o is not None and o != g for o, g in zip(outs, got)):
            return False
    return True


def symmetric_rows(table_by_count, n):
    """Rows of a symmetric function: table_by_count = list of outputs, each a list over counts."""
    rows = []
    for inp in itertools.product((0, 1), repeat=n):
        c = sum(inp)
        rows.append((inp, tuple(t[c] for t in table_by_count)))
    return rows
