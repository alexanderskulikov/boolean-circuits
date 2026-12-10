"""Finite checks for the all-n arguments in threshold_lower_bounds.md.

No SAT solver is used and no stored circuits are changed. Universal lower
bounds use the two elimination lemmas, not the sampled elimination paths.
"""

import hashlib
import itertools
import json
from pathlib import Path

from lower_bounds import normalize_triangles, restrict, verified
from spec import NS, spec
from store import REPO, best_path
from xaig import XAIG, read_bench


def input_degrees(c):
    degrees = [0] * (c.n + 1)
    for node in c.reachable():
        if node > c.n:
            for literal in c.nodes[node][1:]:
                if 1 <= literal >> 1 <= c.n:
                    degrees[literal >> 1] += 1
    return degrees[1:]


def potential(c):
    return c.size() - input_degrees(c).count(1)


def threshold_lower(n, k):
    if not 1 <= k <= n:
        return 0
    r = min(k, n - k + 1)
    return n - 1 if r == 1 else 2 * n + 2 * r - 7


def exact_lower(n, k):
    if not 0 <= k <= n:
        return 0
    r = min(k, n - k)
    return n - 1 if r == 0 else 2 * n + 2 * r - 3


def majority_lower(n):
    return threshold_lower(n, n // 2 + 1)


def tables(kind, n, k):
    return [[int(s >= k) if kind == 'threshold' else int(s == k)
             for s in range(n + 1)]]


def first_level(c):
    return [v for v in sorted(c.reachable()) if v > c.n
            and all(1 <= a >> 1 <= c.n for a in c.nodes[v][1:])]


def free_restriction(c):
    before = potential(c)
    c, rewrites = normalize_triangles(c)
    assert potential(c) <= before
    firsts = first_level(c)
    pair = {a >> 1 for a in c.nodes[firsts[0]][1:]}
    # Zwick's third case may switch to the other gate on the same pair.
    for v in firsts:
        if {a >> 1 for a in c.nodes[v][1:]} != pair:
            continue
        for literal in c.nodes[v][1:]:
            variable, value = literal >> 1, literal & 1
            after = restrict(c, variable, value)
            if potential(c) - potential(after) >= 4:
                return c, after, variable, value, rewrites
    raise AssertionError(('four-unit step failed', c.n, c.size(), potential(c)))


def prescribed_restriction(c, value):
    first = first_level(c)[0]
    pair = sorted({a >> 1 for a in c.nodes[first][1:]})
    degrees = input_degrees(c)
    assert all(degrees[x - 1] >= 2 for x in pair)
    candidates = []
    # The proof allows either input of any first-level gate, with the
    # prescribed value. Check both choices for the selected gate.
    for variable in pair:
        after = restrict(c, variable, value)
        assert potential(c) - potential(after) >= 2
        candidates.append((after, variable))
    after, variable = candidates[0]
    return c, after, variable, value, 0


def check_potential_bound(c, kind, k):
    n = c.n
    r = min(k, n - k + (kind == 'threshold'))
    if (kind == 'threshold' and r >= 2) or (kind == 'exact' and r >= 1):
        lower = threshold_lower(n, k) if kind == 'threshold' else exact_lower(n, k)
        assert potential(c) >= lower, (kind, n, k, potential(c), lower)


def walk(c, kind, k):
    verified(c, tables(kind, c.n, k))
    original = {'n': c.n, 'k': k, 'size': c.size(), 'potential': potential(c)}
    steps = []

    def step(prescribed=None):
        nonlocal c, k
        initial = potential(c)
        before, after, variable, value, rewrites = (
            free_restriction(c) if prescribed is None
            else prescribed_restriction(c, prescribed))
        required = 4 if prescribed is None else 2
        assert potential(before) - potential(after) >= required
        entry = {'n': c.n, 'k': k, 'mode': 'free' if prescribed is None else 'prescribed',
                 'input': variable, 'value': value, 'triangle_rewrites': rewrites,
                 'normalization_potential_drop': initial - potential(before),
                 'gate_deletions': before.size() - after.size(),
                 'degree_one_before': input_degrees(before).count(1),
                 'degree_one_after': input_degrees(after).count(1),
                 'potential_drop': potential(before) - potential(after)}
        k -= value
        c = after
        verified(c, tables(kind, c.n, k))
        check_potential_bound(c, kind, k)
        steps.append(entry)
        return value

    check_potential_bound(c, kind, k)
    if kind == 'threshold':
        while min(k, c.n - k + 1) >= 3:
            a = step()
            step(1 - a)
        while min(k, c.n - k + 1) == 2 and c.n > 3:
            step(0 if k == 2 else 1)
    else:
        while min(k, c.n - k) >= 2:
            step()
        while min(k, c.n - k) == 1 and c.n > 2:
            step(0 if k == 1 else 1)
    return {'original': original, 'steps': steps,
            'terminal': {'n': c.n, 'k': k, 'size': c.size(), 'potential': potential(c)}}


def terminal_enumeration(n, max_gates, target):
    """Exhaust all normalized AND/complement circuits up to max_gates.

    A minimal circuit has distinct gate inputs and no constants/copies.
    Every nondegenerate U2 gate is AND up to input/output complements.
    Output complements can be moved onto subsequent input wires.
    """
    assignments = list(itertools.product((0, 1), repeat=n))
    full = (1 << len(assignments)) - 1
    inputs = tuple(sum(bits[j] << i for i, bits in enumerate(assignments))
                   for j in range(n))
    wanted = sum(target(bits) << i for i, bits in enumerate(assignments))
    count = 0

    def visit(signals, remaining):
        nonlocal count
        count += 1
        assert wanted not in signals and (wanted ^ full) not in signals
        if not remaining:
            return
        for a, b in itertools.combinations(signals, 2):
            for p, q in itertools.product((0, 1), repeat=2):
                value = (a ^ (full if p else 0)) & (b ^ (full if q else 0))
                visit(signals + (value,), remaining - 1)

    visit(inputs, max_gates)
    return count


def generated_circuit(n, k, kind):
    c = XAIG(n)
    previous = [1] + [0] * n
    for i, x in enumerate(c.inputs(), 1):
        current = [1] + [0] * n
        for j in range(1, i + 1):
            current[j] = c.OR(previous[j], c.AND(x, previous[j - 1]))
        previous = current
    c.outputs = [previous[k] if kind == 'threshold'
                 else c.AND(previous[k], previous[k + 1] ^ 1)]
    return c.cleanup()


def zwick_class_checks(max_n=64):
    cases = 0
    for kind in ('threshold', 'exact'):
        for n in range(3, max_n + 1):
            for k in range(1, n):
                r = min(k, n - k + (kind == 'threshold'))
                if r < (3 if kind == 'threshold' else 2):
                    continue
                capital_k = max(k, n - k + (kind == 'threshold'))
                ell = 2 if kind == 'threshold' else 3
                vector = tables(kind, n, k)[0]
                assert n > max(capital_k + 1, ell)
                assert all(len(set(vector[a:a + capital_k + 1])) == 2
                           for a in range(n - capital_k + 1))
                assert all(any(vector[a + j] == vector[a + j + 1]
                               for j in range(ell)) for a in range(n - ell + 1))
                cases += 1
    return cases


def main():
    root = Path(REPO)
    proof = root / 'util/threshold_lower_bounds.md'
    report = {'proof': str(proof.relative_to(root)),
              'scope': 'Finite checks supplement the all-n elimination proof.',
              'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'proof_sha256': hashlib.sha256(proof.read_bytes()).hexdigest(),
              'terminal_enumerations': {
                  'xor2_at_most_two_gates': terminal_enumeration(2, 2, lambda b: sum(b) % 2),
                  'majority3_at_most_three_gates': terminal_enumeration(3, 3, lambda b: int(sum(b) >= 2))},
              'zwick_classes_checked': zwick_class_checks(),
              'stored_bounds_checked': 0, 'paths': []}
    sample = set(range(2, 11)) | {12, 16}
    for fname in ('majority', 'threshold2', 'threshold3', 'threshold4', 'exact2', 'exact3'):
        kind = 'exact' if fname.startswith('exact') else 'threshold'
        for n in NS:
            k = n // 2 + 1 if fname == 'majority' else int(fname[-1])
            lower = threshold_lower(n, k) if kind == 'threshold' else exact_lower(n, k)
            best = best_path(fname, 'u2', n)
            if best is None:
                assert lower == 0 and len(set(tables(kind, n, k)[0])) == 1
                continue
            size, path = best
            assert size >= lower, (fname, n, size, lower)
            c = read_bench(path)
            check_potential_bound(c, kind, k)
            report['stored_bounds_checked'] += 1
            if n not in sample:
                continue
            assert tables(kind, n, k) == spec(fname, n)
            result = walk(c, kind, k)
            result.update(function=fname, source='stored',
                          circuit=str(Path(path).relative_to(root)),
                          circuit_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())
            report['paths'].append(result)
        print(fname, 'stored circuits checked', flush=True)
    for kind in ('threshold', 'exact'):
        for n in range(3, 11):
            for k in range(2 if kind == 'threshold' else 1, n):
                result = walk(generated_circuit(n, k, kind), kind, k)
                result.update(source='generated', function=kind)
                report['paths'].append(result)
    report['bdd_verified_steps'] = sum(len(p['steps']) for p in report['paths'])
    report['prescribed_steps'] = sum(s['mode'] == 'prescribed' for p in report['paths'] for s in p['steps'])
    report['free_steps'] = sum(s['mode'] == 'free' for p in report['paths'] for s in p['steps'])
    target = root / 'util/data/threshold_lower_bounds.json'
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'paths'}, indent=2))
    print(target)


if __name__ == '__main__':
    main()
