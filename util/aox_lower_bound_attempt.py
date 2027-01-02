"""Checks accompanying aox_lower_bound_attempt.md; no general 2.5n claim.

Run with the repository's Python environment.  --sat additionally checks
small unrestricted instances, writing solver statuses rather than treating
timeouts as lower bounds.  The mathematical lower bounds are in the note.
"""

import argparse
import itertools
import json
from pathlib import Path
import random
import time

from xaig import XAIG


def rank(rows):
    basis = {}
    for row in rows:
        while row:
            pivot = row.bit_length() - 1
            if pivot not in basis:
                basis[pivot] = row
                break
            row ^= basis[pivot]
    return len(basis)


def labels(n, gates):
    values = [1 << i for i in range(n)]
    for a, b in gates:
        assert 0 <= a < len(values) and 0 <= b < len(values)
        values.append(values[a] ^ values[b])
    return values


def cone(n, gates, output):
    result = set()
    pending = [output]
    while pending:
        v = pending.pop()
        if v < n or v in result:
            continue
        result.add(v)
        pending.extend(gates[v - n])
    return result


def check_cone_lemma(n, gates, output):
    values = labels(n, gates)
    live = cone(n, gates, output)
    p = q = u = 0
    even = []
    for v in live:
        a, b = gates[v - n]
        pa, pb = values[a].bit_count() % 2, values[b].bit_count() % 2
        if pa != pb:
            u += 1
        else:
            even.append(values[v])
            if pa:
                p += 1
            else:
                q += 1
    # t counts even GATE outputs of this one-output cone.
    t = int(output >= n and values[output].bit_count() % 2 == 0)
    r = rank(even)
    assert p + q - t <= 2 * q + u
    assert r <= p
    assert 2 * r <= len(live) + t
    assert len(live) == p + q + u
    return len(live), r


def linear_front(n):
    gates = [(i, i + 1) for i in range(n - 1)]
    qs = list(range(n, 2 * n - 1))
    parts = qs[::2] + ([n - 1] if n % 2 else [])
    output = parts[0]
    for v in parts[1:]:
        gates.append((output, v))
        output = n + len(gates) - 1
    return gates, qs, output


def aox(n):
    c = XAIG(n)
    xs = c.inputs()
    qs = [c.XOR(xs[i], xs[i + 1]) for i in range(n - 1)]
    equality = qs[0] ^ 1
    for q in qs[1:]:
        equality = c.AND(equality, q ^ 1)
    parts = qs[::2] + ([xs[-1]] if n % 2 else [])
    parity = parts[0]
    for v in parts[1:]:
        parity = c.XOR(parity, v)
    c.outputs = [c.AND(equality, xs[0]),
                 c.AND(equality, xs[0] ^ 1) ^ 1, parity]
    return c


def evaluate(c, xs):
    values = [0] + list(xs)
    for kind, a, b in c.nodes[c.n + 1:]:
        av, bv = values[a >> 1] ^ (a & 1), values[b >> 1] ^ (b & 1)
        values.append(av & bv if kind == 'AND' else av ^ bv)
    return tuple(values[v >> 1] ^ (v & 1) for v in c.outputs)


def contraction_obstruction():
    """An explicit obstruction to purely local three-gate contractions.

    This nine-gate circuit is NOT optimal; it does not refute an induction
    restricted to optimal circuits or allowing additional transformations.
    """
    c = XAIG(4)
    a, b, d, e = c.inputs()
    c.outputs = [c.AND(c.AND(a, b), c.AND(d, e)),
                 c.OR(c.OR(a, d), c.OR(b, e)),
                 c.XOR(c.XOR(a, e), c.XOR(b, d))]
    assert c.size() == 9
    assert all(evaluate(c, xs) == (int(all(xs)), int(any(xs)), sum(xs) % 2)
               for xs in itertools.product((0, 1), repeat=4))
    results = []
    for i, j in itertools.combinations(range(4), 2):
        reduced = XAIG(3)
        kept = [v for v in range(4) if v != j]
        mapping = dict(zip(kept, reduced.inputs()))
        mapping[j] = mapping[i]
        reduced.outputs = reduced.compose(c, [mapping[v] for v in range(4)])
        reduced = reduced.cleanup()
        removed = c.size() - reduced.size()
        assert removed < 3
        results.append(dict(pair=[i + 1, j + 1], removed=removed))
    return results


def checks():
    checked = 0
    # Exhaust every ordered three-input XOR straight-line program with up
    # to four gates, and inspect every internal gate as the output.
    def exhaustive(gates):
        nonlocal checked
        if gates:
            check_cone_lemma(3, gates, 3 + len(gates) - 1)
            checked += 1
        if len(gates) == 4:
            return
        for pair in itertools.combinations(range(3 + len(gates)), 2):
            exhaustive(gates + [pair])
    exhaustive([])

    rng = random.Random(20261210)
    random_cones = 0
    for n in range(2, 17):
        for _ in range(100):
            gates = []
            for _ in range(30):
                gates.append(tuple(rng.sample(range(n + len(gates)), 2)))
                check_cone_lemma(n, gates, n + len(gates) - 1)
                random_cones += 1

    assignments = 0
    for n in range(2, 257):
        gates, qs, parity = linear_front(n)
        values = labels(n, gates)
        m, r = check_cone_lemma(n, gates, parity)
        t = int(n % 2 == 0)
        assert values[parity] == (1 << n) - 1
        assert rank(values[v] for v in qs) == n - 1
        assert len(gates) >= m + n - 1 - r
        assert 2 * r <= m + t
        assert len(gates) == n + (n + 1) // 2 - 2
        c = aox(n)
        assert c.size() == 2 * n + (n + 1) // 2 - 2
        if n <= 10:
            for xs in itertools.product((0, 1), repeat=n):
                assert evaluate(c, xs) == (int(all(xs)), int(any(xs)), sum(xs) % 2)
                assignments += 1
    return dict(exhaustive_cones=checked, random_cones=random_cones,
                seed=20261210, construction_range=[2, 256],
                truth_table_assignments=assignments,
                local_contraction_obstruction=contraction_obstruction())


def sat_checks(timeout):
    from exact import SAT, check_rows, synth
    result = []
    for name, instances in [('aox', [(2, 2), (3, 5), (4, 7), (5, 10), (6, 12)]),
                            ('equality_parity', [(2, 0), (3, 3), (4, 5), (5, 8), (6, 10)])]:
        for n, size in instances:
            rows = []
            for xs in itertools.product((0, 1), repeat=n):
                parity = sum(xs) % 2
                outputs = ((int(all(xs)), int(any(xs)), parity) if name == 'aox'
                           else (int(all(x == xs[0] for x in xs)), parity))
                rows.append((xs, outputs))
            started = time.monotonic()
            status, c = synth(n, len(rows[0][1]), rows, size, timeout=timeout,
                              first_gate_pair=(0, 1) if size else None,
                              selection_onehot=True)
            item = dict(function=name, n=n, size=size, status=status,
                        seconds=time.monotonic() - started)
            if status == SAT:
                assert check_rows(c, rows)
                item.update(nodes=c.nodes, outputs=c.outputs)
            print(json.dumps(item), flush=True)
            result.append(item)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sat', action='store_true')
    parser.add_argument('--timeout', type=int, default=30)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    report = dict(unrestricted_status='OPEN: no 2.5n lower bound proved', checks=checks())
    if args.sat:
        report['sat'] = sat_checks(args.timeout)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
