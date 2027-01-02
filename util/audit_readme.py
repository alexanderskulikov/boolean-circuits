"""Check README generation, stored sizes, finite bounds and forecasts.

Run with --replay-small-sat to re-run every smaller size for entries in
exact_small.json marked optimal without a literature reference (the all-n
MOD3 and MOD4 theorems are not replayed). This checks solver outcomes again;
it is not DRAT proof checking.
Literature checks and their source levels are recorded in data/bounds.json.
"""

import argparse
import hashlib
import json
from pathlib import Path

from chain import deser
from consequences import block_rows
from exact import SAT, UNSAT, check_rows, synth, symmetric_rows
from known_bounds import sum_b2_lower
from make_readme import render
from mod3_bounds import mod3_b2_size
from optimality import is_optimal
from lower_bounds import sort_lower, sum_lower
from threshold_lower_bounds import exact_lower, majority_lower, threshold_lower
from b2_lower_bounds import (exact_lower as b2_exact_lower,
                             threshold_lower as b2_threshold_lower,
                             sort_lower as b2_sort_lower)
from sum_columns import sum_bound as mdfa_sum_bound
from mdfa_terminals import majority_bound as mdfa_majority_bound
from uniform_sort import sort_bound
from partial_sum import majority_bound
from spec import BASES, FUNCTIONS, NS, spec
from store import REPO, best_path, best_size
from uniform_bounds import exact2_bound, exact2_b2_bound, periodic_certificate
from verify import check
from xaig import read_bench


PATTERNS = [
    ('sum', 'u2', 2, '7n-4m-3popcount(n)',
     lambda n: 7 * n - 4 * n.bit_length() - 3 * n.bit_count()),
    ('mod3', 'b2', 2, '3n-5-[3|n]', lambda n: 3 * n - 5 - (n % 3 == 0)),
    ('mod3', 'u2', 7, '(11n-26+[n odd])/2', lambda n: (11 * n - 26 + n % 2) // 2),
    ('mod4', 'b2', 5, 'floor(5n/2)-3-[4|n]', lambda n: 5 * n // 2 - 3 - (n % 4 == 0)),
    ('mod4', 'u2', 9, '5n-8-[n odd]', lambda n: 5 * n - 8 - n % 2),
    ('aox', 'b2', 2, 'floor(5n/2)-2+[n odd]', lambda n: 5 * n // 2 - 2 + n % 2),
    ('aox', 'u2', 2, '4n-5+[n odd]', lambda n: 4 * n - 5 + n % 2),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay-small-sat', action='store_true')
    parser.add_argument('--sat-timeout', type=int, default=15)
    args = parser.parse_args()
    root = Path(REPO)
    assert (root / 'README.md').read_text() == render(), 'README differs from generator'
    assert '{{' not in render(), 'unexpanded README placeholder'
    report = {'stored_sizes_checked': 0, 'bold_functional_checks': 0,
              'finite_bound_checks': 0, 'patterns': [], 'small_sat_replays': [],
              'mod3_b2_witness_checks': 0}
    exact = json.loads((root / 'util/data/exact_small.json').read_text())
    target = root / 'util/data/readme_audit.json'
    if not args.replay_small_sat and target.exists():
        previous = json.loads(target.read_text())
        for d in previous.get('small_sat_replays', []):
            key = '%s %s %d' % (d['function'], d['basis'], d['n'])
            e = exact.get(key, {})
            if e.get('optimal') and e.get('size') == d['size']:
                report['small_sat_replays'].append(d)
    bounds = json.loads((root / 'util/data/bounds.json').read_text())['functions']
    uniform = json.loads((root / 'util/data/uniform_bounds.json').read_text())
    assert uniform['script_sha256'] == hashlib.sha256(
        (root / 'util/uniform_bounds.py').read_bytes()).hexdigest()
    for name, saved in uniform['periodic'].items():
        current = periodic_certificate(name)
        assert all(saved[k] == v for k, v in current.items()), name
        fname, basis = name.split('_')
        lib = json.loads((root / 'util/blocks' / (name + '.json')).read_text())
        for key in saved['exhaustively_verified_blocks']:
            c = deser(lib[key]['c'])
            assert basis != 'u2' or c.is_aig()
            assert c.size() == lib[key]['size']
            assert check_rows(c, list(block_rows(fname, key)))
    report['uniform_bounds'] = {'proof': 'util/uniform_bounds.md',
                                'periodic_families_rechecked': list(uniform['periodic'])}
    additional=[]
    for stem in ('uniform_multipartite','partial_sum','mdfa_bounds','mdfa_offset','mdfa_terminals','sum_columns','uniform_sort','uniform_collision','uniform_collision_four','multipartite_expansion','uniform_collision_prefix','lower_bounds','threshold_lower_bounds','b2_lower_bounds'):
        evidence=json.loads((root/'util/data'/('%s.json' % stem)).read_text())
        assert evidence['script_sha256']==hashlib.sha256(
            (root/'util'/('%s.py' % stem)).read_bytes()).hexdigest()
        if 'proof_sha256' in evidence:
            assert evidence['proof_sha256'] == hashlib.sha256(
                (root / evidence['proof']).read_bytes()).hexdigest()
        for dependency,digest in evidence.get('dependency_sha256',{}).items():
            assert digest==hashlib.sha256((root/'util'/dependency).read_bytes()).hexdigest()
        additional.append(evidence['proof'])
    report['uniform_bounds']['additional_proofs_with_checked_source_hashes']=additional
    assert set(bounds) == set(FUNCTIONS)
    for pair in bounds.values():
        for d in pair.values():
            assert 0 <= d['lower_coefficient'] <= d['upper_coefficient']
        assert pair['b2']['lower_coefficient'] <= pair['u2']['lower_coefficient']
        assert pair['b2']['upper_coefficient'] <= pair['u2']['upper_coefficient']
    for fname in FUNCTIONS:
        for basis in BASES:
            for n in NS:
                bp = best_path(fname, basis, n)
                if bp is None:
                    continue
                size, path = bp
                c = read_bench(path)
                assert c.n == n and c.size() == size and c.topo_ok(), path
                assert basis != 'u2' or c.is_aig(), path
                assert best_size(fname, 'b2', n) <= best_size(fname, 'u2', n)
                report['stored_sizes_checked'] += 1
                e = exact.get('%s %s %d' % (fname, basis, n))
                theorem_exact = fname == 'mod3' and basis == 'b2'
                if theorem_exact:
                    # Check the matching stored witness, not the published Lean proof.
                    assert size == mod3_b2_size(n), (fname, basis, n, size)
                    report['mod3_b2_witness_checks'] += 1
                if e:
                    assert e['lower_bound'] <= size, (fname, basis, n, e)
                small_exact = bool(e and e.get('optimal'))
                if small_exact:
                    assert e['size'] == size == e['lower_bound']
                if is_optimal(fname, basis, n, size):
                    ok, msg = check(c, fname, n)
                    assert ok, msg
                    report['bold_functional_checks'] += 1
                if not small_exact:
                    continue
                if args.replay_small_sat and 'reference' not in e:
                    rows = symmetric_rows(spec(fname, n), n)
                    statuses = []
                    for s in range(size):
                        status, witness = synth(n, len(c.outputs), rows, s, basis,
                                                timeout=args.sat_timeout)
                        assert status != SAT, (fname, basis, n, s, 'claimed lower bound violated')
                        statuses.append(status)
                    result = {'function': fname, 'basis': basis, 'n': n, 'size': size,
                              'statuses_for_sizes_0_through_size_minus_1': statuses,
                              'all_unsat': all(s == UNSAT for s in statuses)}
                    report['small_sat_replays'].append(result)
                    print('small SAT', fname, basis, n, result['all_unsat'], flush=True)
    for n in NS:
        for b in BASES:
            assert best_size('sort', b, n) >= (sort_lower(n) if b == 'u2' else b2_sort_lower(n))
            assert best_size('threshold2', b, n) >= b2_threshold_lower(n, 2)
            if n >= 3:
                assert best_size('exact2', b, n) >= b2_exact_lower(n, 2)
            assert best_size('exact2', b, n) <= (exact2_b2_bound(n) if b=='b2' else exact2_bound(n))
            if n >= 4:
                assert best_size('exact3', b, n) >= b2_exact_lower(n, 3)
            report['finite_bound_checks'] += 2 + (n >= 3) + (n >= 4)
        assert best_size('sum', 'b2', n) <= mdfa_sum_bound(n)
        assert best_size('sum', 'b2', n) >= sum_b2_lower(n)
        assert best_size('sum', 'u2', n) >= sum_lower(n)
        report['finite_bound_checks'] += 2
        assert best_size('majority', 'u2', n) >= majority_lower(n)
        report['finite_bound_checks'] += 1
        assert best_size('majority', 'b2', n) >= b2_threshold_lower(n, n // 2 + 1)
        report['finite_bound_checks'] += 1
        for fname in ('threshold2', 'threshold3', 'threshold4', 'exact2', 'exact3'):
            bp = best_path(fname, 'u2', n)
            if bp is None:
                continue
            lower = exact_lower(n, int(fname[-1])) if fname.startswith('exact') else threshold_lower(n, int(fname[-1]))
            assert bp[0] >= lower, (fname, n, bp[0], lower)
            report['finite_bound_checks'] += 1
            if fname.startswith('threshold'):
                bp = best_path(fname, 'b2', n)
                assert bp[0] >= b2_threshold_lower(n, int(fname[-1]))
                report['finite_bound_checks'] += 1
        m, p, k = n.bit_length(), n.bit_count(), n//2 + 1
        z = (k & -k).bit_length() - 1
        assert best_size('majority', 'b2', n) <= mdfa_majority_bound(n)
        assert best_size('majority', 'u2', n) <= majority_bound(n)
        for basis in BASES:
            assert best_size('sort',basis,n)<=sort_bound(n,basis)
    for f, b, start, formula, fn in PATTERNS:
        assert all(best_size(f, b, n) == fn(n) for n in range(start, 64))
        report['patterns'].append({'function': f, 'basis': b, 'range': [start, 63],
                                   'formula': formula, 'matches': True})
    # Check the particular entrance, cycle and exit that establish 11n/2.
    lib = json.loads((root / 'util/blocks/mod3_u2.json').read_text())
    for key, size in [('IN2_-012', 3), ('MID1_-012_0121', 5),
                      ('MID1_0121_-012', 6), ('OUT0_-012', 0)]:
        c = deser(lib[key]['c'])
        assert c.size() == size and c.is_aig()
        assert check_rows(c, list(block_rows('mod3', key)))
    forecasts = json.loads((root / 'util/data/coefficients.json').read_text())
    rows = [r for e in forecasts.values() for f in e['backtest_folds'] for r in f['predictions']]
    for key, e in forecasts.items():
        assert e['backtest_count'] == 40
        for n, d in e['forecasts'].items():
            assert d['low'] - 1e-8 <= d['size'] <= d['high'] + 1e-8, key
        for fold in e['backtest_folds']:
            assert all(fold['train_through'] < r['n'] <= fold['test_through']
                       for r in fold['predictions'])
    report['forecast_evaluation'] = {
        'target': 'continuation of stored upper bounds, not optimal complexity',
        'heldout_predictions': len(rows),
        'new_mae': sum(abs(r['prediction'] - r['actual']) for r in rows) / len(rows),
        'aicc_mae': sum(abs(r['aicc_prediction'] - r['actual']) for r in rows) / len(rows),
        'sequences_improved': sum(e['backtest_mae'] < e['aicc_backtest_mae'] - 1e-7
                                  for e in forecasts.values()),
        'sequences_worse': sum(e['backtest_mae'] > e['aicc_backtest_mae'] + 1e-7
                               for e in forecasts.values()),
    }
    report['small_sat_scope'] = 'Solver outcome replay, not independently checked proof certificates.'
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'small_sat_replays'}, indent=2))
    print(target)


if __name__ == '__main__':
    main()
