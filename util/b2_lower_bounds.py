"""Certify finite B2 terminals and check b2_lower_bounds.md transformations.

Large certificates stay in ignored work/b2_lower_bounds. Missing certificates
are generated with CaDiCaL, then checked independently by check_lrat.py.
No stored circuit is modified. The all-n conclusions use the written proof.
"""

import argparse
from array import array
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import subprocess

import exact
from check_lrat import check as check_lrat
from lower_bounds import restrict, verified
from spec import NS, spec
from store import REPO, best_path
from threshold_lower_bounds import first_level, generated_circuit, input_degrees, tables
from xaig import AND, XAIG, read_bench


# THR2 on five inputs (>= 10) is certified separately by b2_thr2_terminal.py.
TERMINALS = (('exact2', 3, 3), ('threshold2', 4, 6), ('exact3', 4, 6),
             ('sort', 3, 5), ('sort', 4, 9))


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def sort_lower(n):
    assert n >= 2
    return 2 if n == 2 else 6 if n == 3 else 3 * n - 2


def threshold_lower(n, k):
    if not 1 <= k <= n:
        return 0
    if k in (1, n):
        return n - 1
    if n == 3:
        return 4
    # THR2 on five inputs costs 10 (b2_thr2_terminal.py); MAJ on five costs 9.
    return 2 * n if n >= 6 or (n == 5 and k != 3) else 2 * n - 1


def exact_lower(n, k):
    if not 0 <= k <= n:
        return 0
    if k in (0, n):
        return n - 1
    if n == 2:
        return 1
    if n == 3:
        return 4
    return 6 if (n, k) == (4, 2) else 2 * n - 1


def export_cnf(fname, n, size, path):
    """Export default exact.py CNF, with complete single-choice symmetry.

    Deliberately uses no optional synth arguments added in other work.
    Variable layout is asserted at the end so encoding changes fail closed.
    """
    rows = exact.symmetric_rows(spec(fname, n), n)
    m = len(spec(fname, n))
    captured = []

    def capture(clauses, nvars, timeout, solver):
        # Value variables first, then three truth-table variables per gate.
        top = size * (len(rows) + 3)
        clauses.append([top + 1])  # First gate's pair is (input 1,input 2).
        for gate in range(n, n + size):
            count = gate * (gate - 1) // 2
            clauses.extend([-a, -b] for a, b in itertools.combinations(
                range(top + 1, top + count + 1), 2))
            top += count
        for _ in range(m):
            top += 1  # Output negation variable.
            clauses.extend([-a, -b] for a, b in itertools.combinations(
                range(top + 1, top + n + size + 1), 2))
            top += n + size
        assert top == nvars, 'exact.py variable layout changed'
        data = ('p cnf %d %d\n' % (nvars, len(clauses))
                + ''.join(' '.join(map(str, c)) + ' 0\n' for c in clauses))
        captured.append(data)

    previous = exact._solve
    exact._solve = capture
    try:
        exact.synth(n, m, rows, size, 'b2')
    finally:
        exact._solve = previous
    assert len(captured) == 1
    path.write_text(captured[0])


def trim_rup(cnf, proof, target):
    """Keep the empty clause's ancestors; this is not a trusted checker."""
    initial = int(cnf.open().readline().split()[3])
    offsets = array('q', [-1]) * (initial + 1)
    empty = None
    with proof.open('rb') as source:
        while True:
            position = source.tell()
            line = source.readline()
            if not line:
                break
            fields = line.split()
            if fields[1] == b'd':
                continue
            cid = int(fields[0])
            if len(offsets) <= cid:
                offsets.extend([-1] * (cid + 1 - len(offsets)))
            assert offsets[cid] == -1
            offsets[cid] = position
            if fields[1] == b'0':
                empty = cid
        assert empty is not None, 'solver produced no empty clause'
        needed = bytearray(len(offsets))
        needed[empty] = 1
        for cid in range(empty, initial, -1):
            if not needed[cid]:
                continue
            assert offsets[cid] >= 0
            source.seek(offsets[cid])
            integers = list(map(int, source.readline().split()))
            end = integers.index(0, 1)
            for hint in integers[end + 1:-1]:
                assert 0 < hint < cid, 'only positive-hint LRAT is supported'
                needed[hint] = 1
        with target.open('wb') as output:
            with gzip.GzipFile(filename='', fileobj=output, mode='wb', mtime=0) as zipped:
                for cid in range(initial + 1, len(offsets)):
                    if needed[cid]:
                        source.seek(offsets[cid])
                        zipped.write(source.readline())


def certify_terminals(work, solver, timeout, regenerate):
    results = []
    for fname, n, size in TERMINALS:
        stem = '%s_n%d_size%d_onehot' % (fname, n, size)
        cnf = work / (stem + '.cnf')
        proof = work / (stem + '.lrat')
        trimmed = work / (stem + '.checked.lrat.gz')
        old_digest = sha256(cnf) if cnf.exists() else None
        export_cnf(fname, n, size, cnf)
        changed = old_digest != sha256(cnf)
        if regenerate or changed or not (proof.exists() or trimmed.exists()):
            with (work / (stem + '.log')).open('w') as log:
                result = subprocess.run([solver, '--lrat', '--no-binary', '-t', str(timeout),
                                         str(cnf), str(proof)], stdout=log, stderr=log)
            assert result.returncode == 20, (stem, 'no UNSAT proof', result.returncode)
            trim_rup(cnf, proof, trimmed)
        elif not trimmed.exists():
            trim_rup(cnf, proof, trimmed)
        checked = check_lrat(cnf, trimmed)
        upper, witness = best_path(fname, 'b2', n)
        assert upper == size + 1
        verified(read_bench(witness), spec(fname, n))
        checked.update(function=fname, n=n, lower_bound=size + 1,
                       excluded_size=size, cnf_sha256=sha256(cnf),
                       certificate_sha256=sha256(trimmed),
                       certificate_bytes=trimmed.stat().st_size,
                       witness=str(Path(witness).relative_to(REPO)),
                       witness_sha256=sha256(witness))
        results.append(checked)
        print('independently checked terminal', fname, n, '>=', size + 1, flush=True)
    return results


def classification_checks(max_n=10):
    cases = 0
    gates = [g for g in itertools.product((0, 1), repeat=4)
             if g[0:2] != g[2:4] and (g[0], g[2]) != (g[1], g[3])]
    assert len(gates) == 10
    for n in range(3, max_n + 1):
        simple = set()
        for vector in ((0,) * (n + 1), (0,) * n + (1,),
                       (0,) + (1,) * n, tuple(s % 2 for s in range(n + 1))):
            simple.add(vector)
            simple.add(tuple(1 - v for v in vector))
        assert len(simple) == 8
        for vector in itertools.product((0, 1), repeat=n + 1):
            for gate in gates:
                factorable = True
                for s in range(n - 1):
                    response = (vector[s], vector[s + 1], vector[s + 1], vector[s + 2])
                    if any(gate[i] == gate[j] and response[i] != response[j]
                           for i, j in itertools.combinations(range(4), 2)):
                        factorable = False
                        break
                if factorable:
                    assert vector in simple, (n, vector, gate)
                cases += 1
    return cases


def padding_checks():
    for x, y in itertools.product((0, 1), repeat=2):
        b = x ^ y
        assert (x & y, x & (1 - y), (1 - x) & y, x | y) == (
            x & (1 - b), x & b, (1 - x) & b, x | b)
    return 16


def prescribed(c, value):
    degrees = input_degrees(c)
    first = first_level(c)[0]
    candidates = [literal >> 1 for literal in c.nodes[first][1:]
                  if degrees[(literal >> 1) - 1] >= 2]
    assert candidates, 'first-level pair does not satisfy the structural lemma'
    variable = candidates[0]
    after = restrict(c, variable, value)
    assert c.size() - after.size() >= 2
    return after, variable


def scalar_walk(c, kind, k):
    verified(c, tables(kind, c.n, k))
    initial = c.n
    steps = []
    if kind == 'threshold':
        # Finish at T(5,2) or its dual T(5,4) (cost 10) when possible,
        # otherwise at T(5,3) or a four-input threshold (as before).
        n = c.n
        if n >= 5 and k <= n - 3:
            values = [1] * (k - 2) + [0] * (n - k - 3)
        elif n >= 5 and k >= 4:
            values = [1] * (k - 4) + [0] * (n - k - 1)
        else:
            values = [int(k == n - 1)] if n > 4 else []
    elif c.n > 4:
        target = 1 if k <= c.n - 3 else 3
        values = [1] * (k - target) + [0] * (c.n - 4 - k + target)
        assert len(values) == c.n - 4
    else:
        values = []
    for value in values:
        before = c.size()
        after, variable = prescribed(c, value)
        steps.append({'n': c.n, 'k': k, 'input': variable, 'value': value,
                      'gate_deletions': before - after.size()})
        k -= value
        c = after
        verified(c, tables(kind, c.n, k))
    lower = threshold_lower(c.n, k) if kind == 'threshold' else exact_lower(c.n, k)
    assert c.size() >= lower
    if initial >= 5 and kind == 'exact':
        assert c.n == 4 and k in (1, 3)
    return {'steps': steps, 'terminal': {'n': c.n, 'k': k, 'size': c.size()}}


def restrict_sort(c, original_tables, variable, value):
    """Also propagate semantically constant output gates throughout the DAG."""
    new_tables = [t[value:value + c.n] for t in original_tables]
    constants = {}
    for literal, table in zip(c.outputs, new_tables):
        if len(set(table)) == 1:
            node, result = literal >> 1, table[0] ^ (literal & 1)
            assert node not in constants or constants[node] == result
            constants[node] = result
    new = XAIG(c.n - 1)
    inputs = iter(new.inputs())
    mapping = {0: 0}
    mapping.update({i: value if i == variable else next(inputs)
                    for i in range(1, c.n + 1)})
    for node in range(c.n + 1, len(c.nodes)):
        if node in constants:
            mapping[node] = constants[node]
        else:
            kind, a, b = c.nodes[node]
            a, b = mapping[a >> 1] ^ (a & 1), mapping[b >> 1] ^ (b & 1)
            mapping[node] = new.AND(a, b) if kind == AND else new.XOR(a, b)
    new.outputs = [mapping[l >> 1] ^ (l & 1) for l in c.outputs]
    return new.cleanup(), new_tables


def sort_walk(c):
    original_tables = spec('sort', c.n)
    verified(c, original_tables)
    steps = []
    while c.n > 4:
        first = first_level(c)[0]
        degrees = input_degrees(c)
        variable = next(l >> 1 for l in c.nodes[first][1:]
                        if degrees[(l >> 1) - 1] >= 2)
        chosen = None
        for value in (0, 1):
            after, new_tables = restrict_sort(c, original_tables, variable, value)
            if c.size() - after.size() >= 3:
                chosen = after, new_tables, value
                break
        assert chosen is not None, 'three-gate SORT step failed'
        after, original_tables, value = chosen
        steps.append({'n': c.n, 'input': variable, 'value': value,
                      'gate_deletions': c.size() - after.size()})
        c = after
        verified(c, original_tables)
    assert c.size() >= sort_lower(c.n)
    return {'steps': steps, 'terminal': {'n': c.n, 'size': c.size()}}


def transformation_checks():
    paths = []
    stored = 0
    sample = set(range(3, 11)) | {12, 16}
    for fname in ('sort', 'majority', 'threshold2', 'threshold3', 'threshold4', 'exact2', 'exact3'):
        for n in NS:
            bp = best_path(fname, 'b2', n)
            if bp is None:
                continue
            size, path = bp
            k = n // 2 + 1 if fname == 'majority' else int(fname[-1]) if fname != 'sort' else None
            lower = sort_lower(n) if fname == 'sort' else (
                exact_lower(n, k) if fname.startswith('exact') else threshold_lower(n, k))
            assert size >= lower, (fname, n, size, lower)
            stored += 1
            if n not in sample or lower < 2 * n - 2:
                continue
            c = read_bench(path)
            result = sort_walk(c) if fname == 'sort' else scalar_walk(
                c, 'exact' if fname.startswith('exact') else 'threshold', k)
            result.update(function=fname, n=n, source='stored',
                          original_size=size, lower_bound=lower,
                          circuit=str(Path(path).relative_to(REPO)),
                          circuit_sha256=sha256(path))
            paths.append(result)
            print('BDD-verified path', fname, n, len(result['steps']), flush=True)
    for kind in ('threshold', 'exact'):
        for n in range(4, 11):
            for k in range(1 if kind == 'exact' else 2, n):
                c = generated_circuit(n, k, kind)
                lower = exact_lower(n, k) if kind == 'exact' else threshold_lower(n, k)
                assert c.size() >= lower
                result = scalar_walk(c, kind, k)
                result.update(function=kind, n=n, k=k, source='generated')
                paths.append(result)
    return stored, paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--solver', default=exact.CADICAL)
    parser.add_argument('--timeout', type=int, default=120)
    parser.add_argument('--regenerate', action='store_true')
    args = parser.parse_args()
    root = Path(REPO)
    work = root / 'work/b2_lower_bounds'
    work.mkdir(parents=True, exist_ok=True)
    report = {'proof': 'util/b2_lower_bounds.md',
              'scope': 'Certified terminals and finite checks supplement the all-n proof; coefficients unchanged.',
              'script_sha256': sha256(__file__),
              'proof_sha256': sha256(root / 'util/b2_lower_bounds.md'),
              'dependency_sha256': {name: sha256(root / 'util' / name) for name in (
                  'check_lrat.py', 'lower_bounds.py', 'threshold_lower_bounds.py',
                  'spec.py', 'verify.py', 'xaig.py')},
              'terminal_certificates': certify_terminals(work, args.solver, args.timeout, args.regenerate),
              'classification_cases_checked': classification_checks(),
              'padding_identities_checked': padding_checks()}
    report['stored_bounds_checked'], report['paths'] = transformation_checks()
    report['bdd_verified_steps'] = sum(len(p['steps']) for p in report['paths'])
    target = root / 'util/data/b2_lower_bounds.json'
    target.write_text(json.dumps(report, indent=2) + '\n')
    print('stored bounds:', report['stored_bounds_checked'],
          'BDD steps:', report['bdd_verified_steps'], flush=True)
    print(target)


if __name__ == '__main__':
    main()
