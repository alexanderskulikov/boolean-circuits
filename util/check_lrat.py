"""Independent checker for the positive-hint (RUP) subset of text LRAT.

No SAT solver is imported. Unsupported RAT steps are rejected, never trusted.
Usage: python util/check_lrat.py input.cnf proof.lrat[.gz]
"""

import argparse
import gzip
import json
from pathlib import Path


def open_text(path):
    path = Path(path)
    return gzip.open(path, 'rt') if path.suffix == '.gz' else path.open()


def read_dimacs(path):
    clauses = {}
    pending = []
    header = None
    with open_text(path) as source:
        for line in source:
            if not line.strip() or line.startswith('c'):
                continue
            if line.startswith('p'):
                _, kind, variables, count = line.split()
                assert header is None and kind == 'cnf'
                header = int(variables), int(count)
                continue
            assert header is not None, 'missing DIMACS header'
            for literal in map(int, line.split()):
                assert abs(literal) <= header[0]
                if literal:
                    pending.append(literal)
                else:
                    clauses[len(clauses) + 1] = tuple(set(pending))
                    pending = []
    assert header is not None and not pending
    assert len(clauses) == header[1], 'DIMACS clause count differs'
    return header[0], clauses


def rup(clause, hints, clauses):
    """Negate the new clause, then replay ordered unit-propagation hints."""
    assert all(h > 0 for h in hints), 'RAT steps are unsupported'
    values = {}
    for literal in clause:
        variable, value = abs(literal), literal < 0
        if variable in values and values[variable] != value:
            return  # The proposed clause is a tautology.
        values[variable] = value
    for hint in hints:
        assert hint in clauses, ('missing/deleted hint', hint)
        unassigned = set()
        for literal in clauses[hint]:
            variable = abs(literal)
            if variable not in values:
                unassigned.add(literal)
            elif values[variable] == (literal > 0):
                raise AssertionError(('satisfied propagation hint', hint))
        if not unassigned:
            return  # Conflict proves the new clause by RUP.
        assert len(unassigned) == 1, ('non-unit propagation hint', hint)
        literal = next(iter(unassigned))
        values[abs(literal)] = literal > 0
    raise AssertionError('hint chain does not reach a conflict')


def check(cnf, proof):
    variables, clauses = read_dimacs(cnf)
    initial = len(clauses)
    maximum_id = initial
    additions = deletions = 0
    empty = any(not c for c in clauses.values())
    with open_text(proof) as source:
        for number, line in enumerate(source, 1):
            if not line.strip() or line.startswith('c'):
                continue
            fields = line.split()
            if fields[1] == 'd':
                assert fields[-1] == '0'
                for cid in map(int, fields[2:-1]):
                    assert cid in clauses, ('delete missing clause', number, cid)
                    del clauses[cid]
                    deletions += 1
                continue
            integers = list(map(int, fields))
            cid = integers[0]
            assert cid > maximum_id, ('non-increasing addition id', number)
            end = integers.index(0, 1)
            assert integers[-1] == 0 and 0 not in integers[end + 1:-1]
            clause = integers[1:end]
            hints = integers[end + 1:-1]
            assert all(0 < abs(l) <= variables for l in clause)
            try:
                rup(clause, hints, clauses)
            except AssertionError as error:
                raise AssertionError(('LRAT line', number, cid, str(error))) from error
            clauses[cid] = tuple(set(clause))
            maximum_id = cid
            additions += 1
            empty |= not clause
    assert empty, 'no verified empty clause'
    return {'variables': variables, 'initial_clauses': initial,
            'rup_additions_checked': additions, 'clauses_deleted': deletions,
            'empty_clause_verified': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cnf')
    parser.add_argument('proof')
    args = parser.parse_args()
    print(json.dumps(check(args.cnf, args.proof), indent=2))
