"""SUM_n over B2: MDFA columns that start odd columns with a Stockmeyer block.

The MDFA construction of mdfa_bounds.py ends a column with an odd number
of tokens and no ordinary bit by a four-gate Stockmeyer block.  Starting
that column with a one-gate Stockmeyer block instead (z=0) makes an
ordinary bit for the first MDFA, which then costs 8 rather than 6 gates:
one gate is saved in every such column with at least three tokens.  This
gives SUM_n <= 4n + floor(n/2) - 2m - 2p - t, where t is the number of
occurrences of "10" in the binary representation of n; see
sum_columns.md.

The module also contains a search that mixes six known blocks optimally
column by column (token preparation, MDFA, Stockmeyer, full adder, half
adder, token splitting).  It found the rule above and, through n=80,
does no better than it.

Usage: python sum_columns.py [--install] [--nmax N] [--dp-max N]
"""

import argparse
import functools
import hashlib
import heapq
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mdfa_bounds import mdfa, stockmeyer, sum_bound as mdfa_sum_bound  # noqa: E402
from xaig import XAIG  # noqa: E402


def ten_count(n):
    """Number of occurrences of the digits 10 in the binary form of n."""
    s = bin(n)[2:]
    return sum(1 for i in range(len(s) - 1) if s[i:i + 2] == '10')


def sum_bound(n):
    assert n >= 1
    if n == 1:
        return 0
    return 4 * n + n // 2 - 2 * n.bit_length() - 2 * n.bit_count() - ten_count(n)


def high_sum(c, xs):
    """All sum bits of xs (LSB first)."""
    n = len(xs)
    m = n.bit_length()
    full = n // 2 * 2
    pairs = [[c.XOR(xs[i], xs[i + 1]), xs[i]] for i in range(0, full, 2)]
    single = xs[-1] if n % 2 else 0
    outputs = []
    for _ in range(m):
        next_pairs = []
        carry = 0
        if single == 0 and len(pairs) % 2 == 1 and len(pairs) >= 3:
            single, carry = stockmeyer(c, 0, pairs.pop())  # one gate
        while len(pairs) >= 2:
            a, b = pairs[-2:]
            del pairs[-2:]
            single, token = mdfa(c, single, a, b)
            next_pairs.append(token)
        if pairs:
            assert carry == 0
            single, carry = stockmeyer(c, single, pairs[0])
        outputs.append(single)
        pairs = next_pairs
        single = carry
    assert not pairs and single == 0
    return outputs


def build_sum(n):
    c = XAIG(n)
    c.outputs = high_sum(c, c.inputs())
    return c.cleanup()


# name: (d tokens, d bits, carry tokens, carry bits, gates, needs tokens, needs bits)
OPS = {
    'prep': (+1, -2, 0, 0, 1, 0, 2),
    'mdfa': (-2, 0, 1, 0, 8, 2, 1),
    'mdfa0': (-2, +1, 1, 0, 6, 2, 0),
    'stock': (-1, 0, 0, 1, 4, 1, 1),
    'stock0': (-1, +1, 0, 1, 1, 1, 0),
    'fa': (0, -2, 0, 1, 5, 0, 3),
    'ha': (0, -1, 0, 1, 2, 0, 2),
    'split': (-1, +2, 0, 0, 1, 1, 0),
}


@functools.lru_cache(maxsize=None)
def column(t, b):
    """Cheapest ways to reduce a column with t tokens and b bits to at most
    one bit.  Returns {(carry tokens, carry bits): (gates, ops)}."""
    start = (t, b, 0, 0)
    best = {start: (0, ())}
    pq = [(0, start)]
    res = {}
    while pq:
        cost, s = heapq.heappop(pq)
        if best[s][0] < cost:
            continue
        tt, bb, ct, cb = s
        if tt == 0 and bb <= 1:
            if (ct, cb) not in res or res[(ct, cb)][0] > cost:
                res[(ct, cb)] = best[s]
            continue
        for name, (dt, db, dct, dcb, g, nt, nb) in OPS.items():
            if tt >= nt and bb >= nb:
                ns = (tt + dt, bb + db, ct + dct, cb + dcb)
                if ns[0] + ns[1] > t + b + 2:
                    continue
                nc = cost + g
                if ns not in best or best[ns][0] > nc:
                    best[ns] = (nc, best[s][1] + (name,))
                    heapq.heappush(pq, (nc, ns))
    return res


@functools.lru_cache(maxsize=None)
def plan(t, b, cols):
    """(gates, per-column op lists) for a column with t tokens and b bits
    and `cols` output columns available from here on."""
    if t == 0 and b <= 1:
        return 0, ()
    if cols <= 1:
        return None
    best = None
    for (ct, cb), (g, ops) in column(t, b).items():
        r = plan(ct, cb, cols - 1)
        if r is not None and (best is None or g + r[0] < best[0]):
            best = (g + r[0], (ops,) + r[1])
    return best


def dp_size(n):
    return plan(0, n, n.bit_length())[0] if n >= 2 else 0


def build_dp(n):
    c = XAIG(n)
    m = n.bit_length()
    _, cols = plan(0, n, m)
    bits, toks, outs = list(c.inputs()), [], []
    for ops in cols:
        cbits, ctoks = [], []
        for op in ops:
            if op == 'prep':
                x, y = bits.pop(), bits.pop()
                toks.append([c.XOR(x, y), x])
            elif op in ('mdfa', 'mdfa0'):
                z = bits.pop() if op == 'mdfa' else 0
                a, b2 = toks.pop(), toks.pop()
                p, tok = mdfa(c, z, a, b2)
                bits.append(p)
                ctoks.append(tok)
            elif op in ('stock', 'stock0'):
                z = bits.pop() if op == 'stock' else 0
                lo, hi = stockmeyer(c, z, toks.pop())
                bits.append(lo)
                cbits.append(hi)
            elif op == 'fa':
                x, y, z = bits.pop(), bits.pop(), bits.pop()
                t = c.XOR(x, y)
                bits.append(c.XOR(t, z))
                cbits.append(c.OR(c.AND(x, y), c.AND(t, z)))
            elif op == 'ha':
                x, y = bits.pop(), bits.pop()
                bits.append(c.XOR(x, y))
                cbits.append(c.AND(x, y))
            elif op == 'split':
                xy, x = toks.pop()
                bits += [x, c.XOR(xy, x)]
        assert not toks and len(bits) <= 1
        outs.append(bits[0] if bits else 0)
        bits, toks = cbits, ctoks
    assert not toks and len(bits) <= 1
    if bits:
        outs.append(bits[0])
    outs += [0] * (m - len(outs))
    c.outputs = outs[:m]
    return c.cleanup()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--install', action='store_true')
    ap.add_argument('--nmax', type=int, default=160, help='exact BDD checks up to this n')
    ap.add_argument('--dp-max', type=int, default=64, help='compare with the block search up to this n')
    args = ap.parse_args()
    from spec import spec
    from verify import check_bdd
    from store import REPO, best_size, save
    from exact import check_rows
    from uniform_bounds import sampled_rows
    report = {'proof': 'util/sum_columns.md',
              'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'exact_bdd_input_range': [2, args.nmax], 'larger_checks': 'sampled',
              'block_search_range': [2, args.dp_max], 'block_search_beats_rule': [],
              'literature_novelty_established': False, 'improvements': [], 'sizes': {}}
    for n in list(range(2, args.nmax + 1)) + [255, 256, 511, 512, 1023, 1024, 4095]:
        c = build_sum(n)
        assert c.size() <= sum_bound(n), (n, c.size(), sum_bound(n))
        tables = spec('sum', n)
        if n <= args.nmax:
            assert check_bdd(c, tables)[0], n
        else:
            assert check_rows(c, list(sampled_rows(n, tables))), n
        report['sizes'][n] = c.size()
        if n <= args.dp_max:
            d = dp_size(n)
            assert d <= c.size()
            if d < c.size():
                report['block_search_beats_rule'].append(dict(n=n, rule=c.size(), search=d))
        if n <= 63:
            before = best_size('sum', 'b2', n)
            if before is not None and c.size() < before:
                if args.install:
                    save(c, 'sum', 'b2', n, 'MDFA columns, odd columns start with a Stockmeyer block (util/sum_columns.py)')
                report['improvements'].append(dict(n=n, old_size=before, size=c.size()))
    (Path(REPO) / 'util/data/sum_columns.json').write_text(json.dumps(report, indent=1) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'sizes'}, indent=1))


if __name__ == '__main__':
    main()
