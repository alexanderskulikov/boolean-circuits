"""Check README generation, stored sizes, finite bounds and forecasts.

Run with --replay-small-sat to re-run every smaller size for every bold
record. This checks solver outcomes again; it is not DRAT proof checking.
Literature checks and their source levels are recorded in data/bounds.json.
"""

import argparse
import json
from pathlib import Path

from chain import deser
from consequences import block_rows
from exact import SAT, UNSAT, check_rows, synth, symmetric_rows
from make_readme import render
from spec import BASES, FUNCTIONS, NS, spec
from store import REPO, best_path, best_size
from verify import check
from xaig import read_bench


PATTERNS = [
    ('sum', 'u2', 2, '7n-4m-3popcount(n)',
     lambda n: 7 * n - 4 * n.bit_length() - 3 * n.bit_count()),
    ('mod3', 'b2', 2, '3n-5-[3|n]', lambda n: 3 * n - 5 - (n % 3 == 0)),
    ('mod3', 'u2', 7, '(11n-26+[n odd])/2', lambda n: (11 * n - 26 + n % 2) // 2),
    ('mod4', 'b2', 5, 'floor(5n/2)-3-[4|n]', lambda n: 5 * n // 2 - 3 - (n % 4 == 0)),
    ('mod4', 'u2', 7, '5n-8-[n odd]', lambda n: 5 * n - 8 - n % 2),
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
              'finite_bound_checks': 0, 'patterns': [], 'small_sat_replays': []}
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
                if not e:
                    continue
                assert e['lower_bound'] <= size, (fname, basis, n, e)
                if not e.get('optimal'):
                    continue
                assert e['size'] == size == e['lower_bound']
                ok, msg = check(c, fname, n)
                assert ok, msg
                report['bold_functional_checks'] += 1
                if args.replay_small_sat:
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
            assert best_size('sort', b, n) >= 3 * n - 6
            assert best_size('threshold2', b, n) >= 2 * n - 3
            if n >= 3:
                assert best_size('exact2', b, n) >= 2 * n - 3
            if n >= 4:
                assert best_size('exact3', b, n) >= 2 * n - 3
            report['finite_bound_checks'] += 2 + (n >= 3) + (n >= 4)
        assert 2 * best_size('sum', 'b2', n) <= 9 * n - 4 * n.bit_length()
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
