"""Reproducible consequences of the stored symmetric circuits.

Run: .venv/bin/python util/consequences.py
Results and independently checked candidate circuits go to work/consequences/.
The canonical circuit directories are read only.  No SAT search is performed.

Mathematical observations (NOT claims of novelty):

* A full k-input, m-output sum block of size t gives coefficient t/(k-m).
  A weighted average of such additive block costs cannot improve the minimum.
* Let Q_k compute the two low sum bits, with size q.  Chaining it on one
  parity input and k-1 fresh inputs, then XORing its carries, computes mod 4
  with coefficient (q+1)/(k-1).  Stockmeyer's lower bound 2.5n-O(1) implies
  q >= ceil((5k-7)/2).  The stored 9-gate Q_5 thus proves
  C_B2(Q_(4r+1)) = 10r-1 for every r >= 1 (chain r copies and r-1 XORs).
* One column of full adders gives |x| = p + 2 sum(g_i).  Joint OR and THR2
  of the g_i cost 2m+O(sqrt(m)), using the AND/OR grid construction.  This
  yields all first four thresholds and exact predicates 0..3 jointly in
  3.5n+O(sqrt(n)) B2 or 4.5n+O(sqrt(n)) U2 gates.
* A shared decoder of m sum bits into all 2^m-1 thresholds costs
  D_m = D_(m-1) + 2^m-2 = 2^(m+1)-2m-2 gates.

Cycle certificates concern sums of stored block costs, not the size after
composition: gate sharing/pruning across block boundaries can improve it.
"""

import argparse
from fractions import Fraction
import hashlib
import itertools
import json
from pathlib import Path
import re
import subprocess

from chain import COUNTERS, codes, deser
from exact import check_rows
from special import th2
from spec import BASES, FUNCTIONS, NS, file_name, output_names, spec
from store import REPO, best_circuit, best_path, best_size
from sumtree import ge_decoder
from verify import check_bdd, verify_file
from xaig import XAIG, read_bench, write_bench


def checked(c, tables):
    """Use exact BDD equivalence, including for small input counts."""
    assert len(c.outputs) == len(tables)
    ok, msg = check_bdd(c, tables)
    assert ok, msg


def with_or(block):
    """Keep THR2 and recover shared ORs syntactically, then cover the inputs.

    Every entry in forms is exactly the OR of its indicated input subset.
    The greedy cover affects area only; correctness does not depend on it.
    """
    c = block.cleanup()
    forms = {2 * i: 1 << (i - 1) for i in range(1, c.n + 1)}
    for v in range(c.n + 1, len(c.nodes)):
        kind, a, b = c.nodes[v]
        if kind == 'AND' and (a ^ 1) in forms and (b ^ 1) in forms:
            forms[(2 * v) ^ 1] = forms[a ^ 1] | forms[b ^ 1]
    uncovered = (1 << c.n) - 1
    out = 0
    while uncovered:
        lit = max(forms, key=lambda x: (forms[x] & uncovered).bit_count())
        out = c.OR(out, lit)
        uncovered &= ~forms[lit]
    c.outputs = [out, c.outputs[0]]
    return c.cleanup()


def joint_carry_predicates(n, basis):
    """Return p=parity, q=[floor(|x|/2)>=1], r=[floor(|x|/2)>=2]."""
    c = XAIG(n)
    xs = c.inputs()
    p, carries, pos = xs[0], [], 1
    while pos < n:
        k = min(3, n - pos + 1)
        p, g = c.compose(best_circuit('sum', basis, k),
                         [p] + xs[pos:pos + k - 1])
        carries.append(g)
        pos += k - 1
    m = len(carries)
    if m == 1:
        q, r = carries[0], 0
    else:
        grid = XAIG(m)
        grid.outputs = [th2(grid, grid.inputs())]
        options = [with_or(best_circuit('threshold2', basis, m)), with_or(grid)]
        block = min(options, key=lambda a: a.size())
        q, r = c.compose(block, carries)
    return c, p, q, r


def low_predicates(n, basis):
    """Joint THR1..4 and EXACT0..3 (LSB/count convention in spec.py)."""
    c, p, q, r = joint_carry_predicates(n, basis)
    one = c.OR(p, q)
    middle = c.AND(q, r ^ 1)
    c.outputs = [one, q, c.OR(r, c.AND(p, q)), r,
                 one ^ 1, c.AND(p, q ^ 1),
                 c.AND(p ^ 1, middle), c.AND(p, middle)]
    return c.cleanup()


def derived_sort(n, basis):
    c = XAIG(n)
    bits = c.compose(best_circuit('sum', basis, n), c.inputs())
    c.outputs = ge_decoder(c, bits, range(n, 0, -1), n)
    return c.cleanup()


def derived_exact3(n, basis):
    c, p, q, r = joint_carry_predicates(n, basis)
    c.outputs = [c.AND(p, c.AND(q, r ^ 1))]
    return c.cleanup()


def repeated_q5(repetitions):
    n = 4 * repetitions + 1
    c = XAIG(n)
    q5 = best_circuit('sum', 'b2', 5)
    q5.outputs = q5.outputs[:2]
    p, carries = c.input(1), []
    for pos in range(2, n, 4):
        p, g = c.compose(q5, [p] + [c.input(i) for i in range(pos, pos + 4)])
        carries.append(g)
    z = 0
    for g in carries:
        z = c.XOR(z, g)
    c.outputs = [p, z]
    return c.cleanup()


def block_rows(fname, key):
    """Regenerate the entire specified relation, without invoking synthesis."""
    _, step, out = COUNTERS[fname]
    tag, *encs = key.split('_')
    encs = [tuple(None if ch == '-' else int(ch) for ch in e) for e in encs]
    kind, length = re.fullmatch(r'(ALL|IN|MID|OUT)(\d+)', tag).groups()
    k = int(length)
    if kind in ('ALL', 'IN'):
        for xs in itertools.product((0, 1), repeat=k):
            state = step(0, sum(xs))
            yield xs, (out(state),) if kind == 'ALL' else codes(encs[0], state)
    else:
        for code, state in enumerate(encs[0]):
            if state is None:
                continue
            for xs in itertools.product((0, 1), repeat=k):
                s = step(state, sum(xs))
                yield ((code & 1, code >> 1) + xs,
                       (out(s),) if kind == 'OUT' else codes(encs[1], s))


def parse_mids(data):
    edges = []
    for key, block in sorted(data.items()):
        if block and key.startswith('MID'):
            tag, u, v = key.split('_')
            edges.append((u, v, int(tag[3:]), block['size'], key))
    return edges


def potentials(vertices, edges, ratio):
    """Bellman-Ford from a zero-cost super source; None means negative cycle."""
    dist = {v: 0 for v in vertices}
    num, den = ratio.numerator, ratio.denominator
    for _ in vertices:
        changed = False
        for u, v, k, cost, _ in edges:
            d = dist[u] + cost * den - num * k
            if d < dist[v]:
                dist[v] = d
                changed = True
        if not changed:
            return dist
    return None


def tight_cycle(vertices, edges, ratio, h):
    adj = {v: [] for v in vertices}
    for e in edges:
        u, v, k, cost, _ = e
        if cost * ratio.denominator - ratio.numerator * k + h[u] - h[v] == 0:
            adj[u].append(e)
    seen, parent = {}, {}

    def visit(u):
        seen[u] = 1
        for e in adj[u]:
            v = e[1]
            if seen.get(v) == 1:
                result, w = [e], u
                while w != v:
                    result.append(parent[w])
                    w = parent[w][0]
                return list(reversed(result))
            if not seen.get(v):
                parent[v] = e
                result = visit(v)
                if result:
                    return result
        seen[u] = 2
        return None

    for v in vertices:
        if not seen.get(v):
            result = visit(v)
            if result:
                return result
    raise AssertionError('no tight cycle')


def cycle_certificate(data):
    edges = parse_mids(data)
    vertices = sorted({v for e in edges for v in e[:2]})
    lo, hi = 0., max(cost / k for _, _, k, cost, _ in edges) + 1
    for _ in range(55):
        mid = (lo + hi) / 2
        if potentials(vertices, edges, Fraction(mid)) is None:
            hi = mid
        else:
            lo = mid
    # A simple cycle uses <= |V| edges and each consumes <= max k inputs.
    bound = len(vertices) * max(e[2] for e in edges)
    ratio = Fraction((lo + hi) / 2).limit_denominator(bound)
    h = potentials(vertices, edges, ratio)
    assert h is not None
    cycle = tight_cycle(vertices, edges, ratio, h)
    assert all(cycle[i][1] == cycle[(i + 1) % len(cycle)][0]
               for i in range(len(cycle)))
    assert Fraction(sum(e[3] for e in cycle), sum(e[2] for e in cycle)) == ratio
    # Exact, independently checkable lower certificate for every cycle.
    assert all(cost * ratio.denominator - ratio.numerator * k + h[u] - h[v] >= 0
               for u, v, k, cost, _ in edges)
    return {'ratio': str(ratio), 'potentials': h, 'cycle': [e[4] for e in cycle],
            'cycle_inputs': sum(e[2] for e in cycle),
            'cycle_cost': sum(e[3] for e in cycle), 'edges': len(edges)}


def mod3_chain_certificate(data):
    """Certify minimum residual size-3n in each residue for all chain lengths."""
    edges = parse_mids(data)
    encs = sorted({v for e in edges for v in e[:2]})
    states = [(v, r) for v in encs for r in range(3)]
    inf = 10 ** 9
    dist = {v: inf for v in states}
    for key, b in data.items():
        if b and key.startswith('IN'):
            tag, v = key.split('_')
            k = int(tag[2:])
            dist[v, k % 3] = min(dist[v, k % 3], b['size'] - 3 * k)
    for _ in states:
        changed = False
        for u, v, k, cost, _ in edges:
            for r in range(3):
                if dist[u, r] == inf:
                    continue
                target = (v, (r + k) % 3)
                d = dist[u, r] + cost - 3 * k
                if d < dist[target]:
                    dist[target] = d
                    changed = True
        if not changed:
            break
    assert not changed, 'negative cycle'
    constants = [inf] * 3
    for key, b in data.items():
        if not b:
            continue
        if key.startswith('OUT'):
            tag, u = key.split('_')
            k = int(tag[3:])
            for r in range(3):
                constants[(r + k) % 3] = min(constants[(r + k) % 3],
                                            dist[u, r] + b['size'] - 3 * k)
        elif key.startswith('ALL'):
            k = int(key[3:])
            if k >= 2:
                constants[k % 3] = min(constants[k % 3], b['size'] - 3 * k)
    assert constants == [-6, -5, -5], constants
    return {'minimum_size_minus_3n_by_residue': constants,
            'prefix_distances': {f'{u}:{r}': d for (u, r), d in dist.items()},
            'model': 'sum of stored block sizes; no inter-block gate sharing'}


def self_checks():
    """Functional checks cover the joint predicates and the full decoder."""
    for basis in BASES:
        for n in range(2, 13):
            c = low_predicates(n, basis)
            tables = [spec('threshold%d' % k, n)[0] for k in range(1, 5)]
            tables += [spec('exact%d' % k, n)[0] for k in range(4)]
            rows = [(xs, tuple(t[sum(xs)] for t in tables))
                    for xs in itertools.product((0, 1), repeat=n)]
            assert check_rows(c, rows), (basis, n)
            assert basis != 'u2' or c.is_aig()
    for m in range(1, 9):
        c = XAIG(m)
        c.outputs = ge_decoder(c, c.inputs(), range(1, 1 << m), (1 << m) - 1)
        assert c.size() == (1 << (m + 1)) - 2 * m - 2
        rows = [(xs, tuple(sum(x << i for i, x in enumerate(xs)) >= k
                          for k in range(1, 1 << m)))
                for xs in itertools.product((0, 1), repeat=m)]
        assert check_rows(c, rows)
    for n in range(1, 129):
        m = n.bit_length()
        c = XAIG(m)
        c.outputs = ge_decoder(c, c.inputs(), range(1, n + 1), n)
        assert c.size() == n + (1 << m) - 2 * m - 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(REPO) / 'work/consequences')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    results = {'model': 'NOT and constants free; B2=AND/XOR, U2=AND, complemented edges',
               'database_revision': subprocess.check_output(
                   ['git', 'rev-parse', 'HEAD'], cwd=REPO, text=True).strip(),
               'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'references': {
                   'Stockmeyer_MOD4_lower_bound': 'https://doi.org/10.1007/BF01683282',
                   'SUM5_MOD4_and_known_B2_threshold_bounds': 'https://arxiv.org/abs/2102.12579',
                   'SUM_upper_bounds_4.5_B2_7_U2': 'https://arxiv.org/abs/2412.14933'},
               'snapshot': [], 'sum_ratios': {}, 'truncated_sums': {},
               'cycles': {}, 'candidates': [], 'optimal_Q_family_samples': [],
               'joint_predicate_samples': []}
    for fname in FUNCTIONS:
        for basis in BASES:
            for n in NS:
                best = best_path(fname, basis, n)
                if best:
                    size, path = best
                    results['snapshot'].append({'function': fname, 'basis': basis,
                                                'n': n, 'size': size,
                                                'path': str(Path(path).relative_to(REPO)),
                                                'sha256': hashlib.sha256(Path(path).read_bytes()).hexdigest()})
    self_checks()
    print('Exhaustive small joint-predicate / decoder checks passed.', flush=True)
    for basis in BASES:
        ratios, cones = [], []
        for n in range(3, 64):
            c = best_circuit('sum', basis, n)
            m, t = n.bit_length(), c.size()
            assert t == best_size('sum', basis, n)
            assert basis != 'u2' or c.is_aig()
            checked(c, spec('sum', n))
            baseline = Fraction(9, 2) if basis == 'b2' else Fraction(7)
            target = (baseline.numerator * (n - m) - 1) // baseline.denominator
            ratios.append({'k': n, 'size': t, 'outputs': m,
                           'ratio': str(Fraction(t, n - m)),
                           'baseline': str(baseline), 'target_below_baseline': target,
                           'gates_to_target': t - target})
            c.outputs = c.outputs[:2]
            c = c.cleanup()
            q = c.size()
            lower = (5 * n - 6) // 2  # ceil((5n-7)/2)
            if basis == 'b2':
                assert q >= lower
                if n % 4 == 1:
                    assert q == lower
            checked(c, spec('sum', n)[:2])
            cones.append({'k': n, 'size': q,
                          'mod4_coefficient': str(Fraction(q + 1, n - 1)),
                          'B2_lower_bound': lower, 'BDD_verified': True})
            if basis == 'b2' and n == 5:
                write_bench(c, str(args.out / 'Q5_b2_size9.bench'),
                            comments=['Two least significant bits of SUM5; exactly verified.'],
                            output_names=['s0', 's1'])
        results['sum_ratios'][basis] = sorted(ratios, key=lambda d: Fraction(d['ratio']))
        results['truncated_sums'][basis] = cones
        print(basis, 'best full SUM ratio:', results['sum_ratios'][basis][0], flush=True)
    results['knuth'] = [{'n': n, 'size': best_size('mod3', 'b2', n),
                         'conjectured': 3 * n - 5 - (n % 3 == 0)} for n in NS]
    assert all(d['size'] == d['conjectured'] for d in results['knuth'])
    for d in results['knuth']:
        c = best_circuit('mod3', 'b2', d['n'])
        assert c.size() == d['size']
        checked(c, spec('mod3', d['n']))
        d['BDD_verified'] = True
    for path in sorted((Path(REPO) / 'util/blocks').glob('*.json')):
        fname, basis = path.stem.rsplit('_', 1)
        data = json.loads(path.read_text())
        count = 0
        for key, block in data.items():
            if block is None:
                continue
            c = deser(block['c'])
            assert c.size() == block['size'], (path, key)
            assert basis != 'u2' or c.is_aig(), (path, key)
            assert check_rows(c, list(block_rows(fname, key))), (path, key)
            count += 1
        certificate = cycle_certificate(data)
        certificate['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        certificate['verified_blocks'] = count
        if path.stem == 'mod3_b2':
            results['knuth_additive_chain_certificate'] = mod3_chain_certificate(data)
        results['cycles'][path.stem] = certificate
        print(path.stem, certificate['ratio'], 'verified blocks:', count, flush=True)
    for fname, builder in [('sort', derived_sort), ('exact3', derived_exact3)]:
        for basis in BASES:
            for n in NS:
                if fname == 'exact3' and n < 3:
                    continue
                c = builder(n, basis)
                old = best_size(fname, basis, n)
                if c.size() >= old:
                    continue
                assert basis != 'u2' or c.is_aig()
                checked(c, spec(fname, n))
                target = args.out / file_name(fname, basis, n, c.size())
                write_bench(c, str(target), output_names=output_names(fname, n),
                            comments=['Derived by util/consequences.py; exact BDD check passed.',
                                      'Previous database size: %d' % old])
                # Verify the serialized witness too, using the repository verifier.
                ok, msg = verify_file(str(target))
                assert ok, (target, msg)
                results['candidates'].append({'function': fname, 'basis': basis,
                                              'n': n, 'old_size': old,
                                              'size': c.size(), 'file': target.name,
                                              'verified': True})
                print(fname, basis, n, old, '->', c.size(), 'BDD verified', flush=True)
    for repetitions in [1, 2, 4, 8, 15, 32]:
        c = repeated_q5(repetitions)
        assert c.size() == 10 * repetitions - 1
        target = args.out / ('Q%d_b2_size%d.bench' % (c.n, c.size()))
        write_bench(c, str(target), output_names=['s0', 's1'],
                    comments=['Optimal two-low-bit counter from repeated Q5 blocks.'])
        checked(read_bench(str(target)), spec('sum', c.n)[:2])
        results['optimal_Q_family_samples'].append({'n': c.n, 'size': c.size(),
                                                     'file': target.name,
                                                     'BDD_verified': True})
    for basis in BASES:
        c = low_predicates(63, basis)
        target = args.out / ('low_predicates_%s_n63_size%d.bench' % (basis, c.size()))
        write_bench(c, str(target), output_names=['threshold%d' % k for k in range(1, 5)]
                    + ['exact%d' % k for k in range(4)],
                    comments=['Joint thresholds 1..4 and exact predicates 0..3.'])
        checked(read_bench(str(target)), [spec('threshold%d' % k, 63)[0] for k in range(1, 5)]
                + [spec('exact%d' % k, 63)[0] for k in range(4)])
        results['joint_predicate_samples'].append({'n': 63, 'basis': basis,
                                                  'size': c.size(), 'file': target.name,
                                                  'BDD_verified': True})
    result_path = args.out / 'results.json'
    result_path.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n')
    cs = results['candidates']
    print('Verified improvements:', len(cs), 'gates saved:',
          sum(d['old_size'] - d['size'] for d in cs), flush=True)
    print(result_path, flush=True)


if __name__ == '__main__':
    main()
