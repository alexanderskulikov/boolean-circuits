"""Small-cut truth-table resynthesis, independent of eSLIM's relation search."""

import hashlib
import json

from exact import SAT, check_rows, synth
from xaig import XAIG


def random_cut(c, root, rng, max_leaves=4):
    leaves = {root}
    for _ in range(24):
        expandable = []
        for v in leaves:
            if v <= c.n:
                continue
            _, a, b = c.nodes[v]
            new = leaves - {v} | {a >> 1, b >> 1}
            new.discard(0)
            if len(new) <= max_leaves:
                expandable.append((v, new))
        if not expandable:
            break
        v, leaves = rng.choice(expandable)
    if root in leaves or len(leaves) < 2:
        return None
    leaves = sorted(leaves)
    k = len(leaves)
    mask = (1 << (1 << k)) - 1
    values = {0: 0}
    values.update({v: sum(((r >> j) & 1) << r for r in range(1 << k))
                   for j, v in enumerate(leaves)})
    cone = set()

    def evaluate(v):
        if v in values:
            return values[v]
        kind, a, b = c.nodes[v]
        x = evaluate(a >> 1) ^ (mask if a & 1 else 0)
        y = evaluate(b >> 1) ^ (mask if b & 1 else 0)
        values[v] = x & y if kind == 'AND' else x ^ y
        cone.add(v)
        return values[v]

    table = evaluate(root)
    return leaves, table, len(cone)


def replace(c, root, leaves, replacement):
    d = XAIG(c.n)
    mapping = {0: 0, **{i: d.input(i) for i in range(1, c.n + 1)}}

    def lit(l):
        return mapping[l >> 1] ^ (l & 1)

    for v in range(c.n + 1, len(c.nodes)):
        if v == root:
            mapping[v] = d.compose(replacement, [mapping[x] for x in leaves])[0]
        else:
            kind, a, b = c.nodes[v]
            mapping[v] = d.AND(lit(a), lit(b)) if kind == 'AND' else d.XOR(lit(a), lit(b))
    d.outputs = [lit(l) for l in c.outputs]
    d.output_names = c.output_names
    return d.cleanup()


def optimize_cuts(c, basis, rng, cache_dir, attempts=8, timeout=3):
    from chain import deser, ser

    for _ in range(attempts):
        roots = [v for v in c.reachable() if v > c.n]
        if not roots:
            break
        root = rng.choice(roots)
        cut = random_cut(c, root, rng, max_leaves=rng.choice((3, 4, 4, 5)))
        if cut is None:
            continue
        leaves, table, cone_size = cut
        target = min(cone_size - 1, 7 if basis == 'u2' else 5)
        if target < 1:
            continue
        k = len(leaves)
        key = '%s:%d:%x:%d' % (basis, k, table, target)
        path = cache_dir / (hashlib.sha256(key.encode()).hexdigest() + '.json')
        rows = [(tuple((r >> j) & 1 for j in range(k)), ((table >> r) & 1,))
                for r in range(1 << k)]
        if path.exists():
            data = json.loads(path.read_text())
            small = deser(data['c']) if data.get('c') else None
        else:
            status, small = synth(k, 1, rows, target, basis, timeout)
            data = {'key': key, 'status': status, 'c': ser(small) if status == SAT else None}
            # UNKNOWN is retried in later passes; only conclusive answers persist.
            if status in ('sat', 'unsat'):
                import os
                tmp = path.with_suffix('.%d.tmp' % os.getpid())
                tmp.write_text(json.dumps(data))
                tmp.replace(path)
        if small is not None:
            if not check_rows(small, rows):
                raise ValueError('invalid SAT cut replacement')
            d = replace(c, root, leaves, small)
            if d.size() < c.size():
                c = d
    return c
