"""Check the deductions in lower_bounds.md, without modifying circuits.

Finite transformation checks supplement the all-n mathematical proof;
they are not an exhaustive search over unrestricted circuits.
"""

import hashlib
import itertools
import json
from pathlib import Path

from exact import check_rows
from spec import NS, spec
from store import REPO, best_path
from verify import check_bdd
from xaig import AND, XAIG, read_bench


def sort_lower(n):
    assert n >= 2
    return 4 * n - 6


def sum_lower(n):
    assert n >= 2
    return 4 * n - 5


def normalize_triangles(c):
    """Bypass a triangle made of an input and two AND gates."""
    assert c.is_aig()
    new = XAIG(c.n)
    mapping = {i: 2 * i for i in range(c.n + 1)}
    rewrites = 0
    for node in range(c.n + 1, len(c.nodes)):
        kind, a, b = c.nodes[node]
        assert kind == AND
        a = mapping[a >> 1] ^ (a & 1)
        b = mapping[b >> 1] ^ (b & 1)
        result = None
        for direct, inner in ((a, b), (b, a)):
            if not (1 <= direct >> 1 <= c.n and inner >> 1 > c.n):
                continue
            _, u, v = new.nodes[inner >> 1]
            pair = sorted((u >> 1, v >> 1))
            if not (1 <= pair[0] < pair[1] <= c.n and direct >> 1 in pair):
                continue
            tt = []
            for bits in itertools.product((0, 1), repeat=2):
                def value(literal):
                    return bits[pair.index(literal >> 1)] ^ (literal & 1)
                inside = (value(u) & value(v)) ^ (inner & 1)
                tt.append(str(value(direct) & inside))
            tt = ''.join(tt)
            assert tt not in ('0110', '1001')
            result = new.gate_tt(tt, new.input(pair[0]), new.input(pair[1]))
            rewrites += 1
            break
        mapping[node] = new.AND(a, b) if result is None else result
    new.outputs = [mapping[l >> 1] ^ (l & 1) for l in c.outputs]
    new = new.cleanup()
    assert new.size() <= c.size()
    return new, rewrites


def restrict(c, variable, value):
    new = XAIG(c.n - 1)
    inputs = iter(new.inputs())
    new.outputs = new.compose(c, [value if i == variable else next(inputs)
                                 for i in range(1, c.n + 1)])
    return new.cleanup()


def verified(c, tables):
    ok, message = check_bdd(c, tables)
    assert ok, message


def walk(c, tables):
    """Check an actual four-gate path; not a universal proof checker."""
    verified(c, tables)
    steps = []
    while c.n > 2:
        before = c.size()
        c, rewrites = normalize_triangles(c)
        verified(c, tables)
        live = c.reachable()
        first = next(v for v in range(c.n + 1, len(c.nodes))
                     if v in live and all(1 <= l >> 1 <= c.n
                                          for l in c.nodes[v][1:]))
        pair = {l >> 1 for l in c.nodes[first][1:]}
        # Include the alternative first-level gate in the third proof case.
        firsts = [v for v in range(c.n + 1, len(c.nodes)) if v in live
                  and {l >> 1 for l in c.nodes[v][1:]} == pair]
        chosen = None
        for gate in firsts:
            for literal in c.nodes[gate][1:]:
                variable, value = literal >> 1, literal & 1
                after = restrict(c, variable, value)
                if c.size() - after.size() >= 4:
                    chosen = after, variable, value
                    break
            if chosen:
                break
        assert chosen is not None, ('no syntactic four-gate deletion', c.n)
        after, variable, value = chosen
        tables = [t[value:value + c.n] for t in tables]
        assert len(set(zip(*tables))) == c.n  # distinct remaining weights
        verified(after, tables)
        steps.append({'n': c.n, 'input': variable, 'value': value,
                      'triangle_rewrites': rewrites,
                      'normalization_savings': before - c.size(),
                      'restriction_savings': c.size() - after.size()})
        c = after
    assert c.size() >= 2
    return {'steps': steps, 'terminal_size': c.size()}


def triangle_checks():
    count = 0
    for direct, p, q, r, s in itertools.product(range(2), repeat=5):
        c = XAIG(2)
        x, y = c.inputs()
        inner = c.AND(x ^ p, y ^ q)
        c.outputs = [c.AND((x, y)[direct] ^ r, inner ^ s)]
        normalized, _ = normalize_triangles(c)
        assert normalized.size() <= 1
        rows = [(bits, (((bits[direct] ^ r)
                         & (((bits[0] ^ p) & (bits[1] ^ q)) ^ s)),))
                for bits in itertools.product(range(2), repeat=2)]
        assert check_rows(normalized, rows)
        count += 1
    return count


def square_wave_checks(max_n=128):
    cases = 0
    for n in range(3, max_n + 1):
        for k in range(2, n):
            vector = [(s // k) % 2 for s in range(n + 1)]
            assert all(len(set(vector[a:a + k + 1])) == 2
                       for a in range(n - k + 1))
            assert all(vector[a:a + 3] not in ([0, 1, 0], [1, 0, 1])
                       for a in range(n - 1))
            q = n // k
            for weight, expected in enumerate(vector):
                value = int(weight >= q * k)
                for j in range(q - 1, 0, -1):
                    value = int(weight >= j * k) & (value ^ 1)
                assert value == expected
            cases += 1
    return cases


def main():
    root = Path(REPO)
    report = {'proof': 'util/lower_bounds.md',
              'scope': 'Finite checks of transformations; the all-n lower bounds use the proof.',
              'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'proof_sha256': hashlib.sha256((root / 'util/lower_bounds.md').read_bytes()).hexdigest(),
              'triangle_polarities_checked': triangle_checks(),
              'square_wave_cases_checked': square_wave_checks(),
              'stored_bounds_checked': 0, 'paths': []}
    sample = set(range(2, 13)) | {16, 31, 32}
    for fname, lower in (('sort', sort_lower), ('sum', sum_lower)):
        for n in NS:
            size, path = best_path(fname, 'u2', n)
            assert size >= lower(n), (fname, n, size, lower(n))
            report['stored_bounds_checked'] += 1
            if n not in sample:
                continue
            result = walk(read_bench(path), spec(fname, n))
            if fname == 'sum':
                assert result['terminal_size'] >= 3
            result.update(function=fname, n=n, original_size=size,
                          circuit=str(Path(path).relative_to(root)),
                          circuit_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())
            report['paths'].append(result)
            print(fname, n, 'BDD-verified steps:', len(result['steps']), flush=True)
    report['bdd_verified_steps'] = sum(len(p['steps']) for p in report['paths'])
    target = root / 'util/data/lower_bounds.json'
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'paths'}, indent=2))
    print(target)


if __name__ == '__main__':
    main()
