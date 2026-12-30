"""Alternative starting circuits for the deadline-limited search.

No candidates are trusted here: night_search sends every improvement through
store.save's independent exhaustive/BDD specification check.
"""

import functools
import random

from spec import spec
from store import best_circuit
from sumtree import ge_decoder
from xaig import XAIG, xor_to_and


class Constructors:
    def __init__(self, basis, seed):
        self.basis = basis
        self.rng = random.Random(seed)
        self.blocks = {k: best_circuit('sum', basis, k) for k in range(2, 17)}
        self.blocks = {k: v for k, v in self.blocks.items() if v is not None}
        self.known = {}

    def block(self, f, n):
        key = f, n
        if key not in self.known:
            self.known[key] = best_circuit(f, self.basis, n)
        return self.known[key]

    def compress(self, c, columns, variant=0):
        """Random compressor sizes, schedules and local pin permutations.

        Primary inputs retain their order to keep BDD checking inexpensive.
        Only pins inside a small SUM block are permuted.
        """
        cols = [list(col) for col in columns]
        while any(len(col) > 1 for col in cols):
            available = [i for i, col in enumerate(cols) if len(col) > 1]
            i = available[0] if variant % 3 else self.rng.choice(available)
            choices = [k for k in self.blocks if k <= len(cols[i])]
            if variant % 4 == 0:
                # Favour compressors with a low cost per eliminated wire.
                scores = [self.blocks[k].size() / (k - k.bit_length())
                          if k > 2 else self.blocks[k].size() * 2 for k in choices]
                weights = [1 / s ** 4 for s in scores]
                k = self.rng.choices(choices, weights=weights)[0]
            elif variant % 4 == 1:
                k = self.rng.choice([x for x in choices if x <= 5])
            else:
                k = self.rng.choice(choices)
            # FIFO/LIFO and a short contiguous window give different sharing.
            start = 0 if variant % 2 else max(0, len(cols[i]) - k)
            if variant % 5 == 0:
                start = self.rng.randrange(len(cols[i]) - k + 1)
            args = cols[i][start:start + k]
            del cols[i][start:start + k]
            self.rng.shuffle(args)
            out = c.compose(self.blocks[k], args)
            cols[i].append(out[0])
            for j, lit in enumerate(out[1:], 1):
                while len(cols) <= i + j:
                    cols.append([])
                cols[i + j].append(lit)
        return [col[0] if col else 0 for col in cols]

    def arithmetic(self, fname, n, variant):
        c = XAIG(n)
        cols = [c.inputs()]
        threshold = n // 2 + 1 if fname == 'majority' else (
            int(fname[9:]) if fname.startswith('threshold') else None)
        carry = threshold is not None and variant % 2 == 0
        if carry:
            m = n.bit_length()
            offset = (1 << m) - threshold
            for j in range(m):
                while len(cols) <= j:
                    cols.append([])
                if offset >> j & 1:
                    cols[j].insert(0 if variant % 4 else len(cols[j]), 1)
        bits = self.compress(c, cols, variant)
        bits += [0] * (n.bit_length() + 1 - len(bits))
        if carry:
            c.outputs = [bits[n.bit_length()]]
        elif fname == 'sum':
            c.outputs = bits[:n.bit_length()]
        elif fname == 'sort':
            c.outputs = ge_decoder(c, bits, range(n, 0, -1), n)
        elif fname == 'aox':
            # AND and OR are thresholds n and 1. Parity is the low count bit.
            c.outputs = ge_decoder(c, bits, [n, 1], n) + [bits[0]]
        elif threshold is not None:
            c.outputs = ge_decoder(c, bits, [threshold], n)
        elif fname.startswith('exact'):
            k = int(fname[5:])
            eq = 1
            for j, bit in enumerate(bits):
                eq = c.AND(eq, bit if k >> j & 1 else bit ^ 1)
            c.outputs = [eq]
        else:
            # A small Shannon decoder on the count bits (unused counts are 0).
            table = spec(fname, n)[0]
            table = table + [0] * ((1 << len(bits)) - len(table))

            @functools.lru_cache(None)
            def decode(level, values):
                if len(set(values)) == 1:
                    return values[0]
                lo, hi = values[::2], values[1::2]
                a, b = decode(level + 1, lo), decode(level + 1, hi)
                if self.basis == 'b2':
                    return c.XOR(a, c.AND(bits[level], c.XOR(a, b)))
                return c.MUX(bits[level], b, a)

            c.outputs = [decode(0, tuple(table))]
        return c.cleanup()

    def carry_split(self, fname, n, variant):
        """s = parity + 2 * sum(carries), with several compressor shapes.

        Stop compression after column zero. Higher columns are interpreted
        as a weighted integer; if all carries have weight two, reuse the
        repository's best threshold/exact circuits on those carries.
        """
        c = XAIG(n)
        pool = c.inputs()
        carries = []
        while len(pool) > 1:
            k = 3 if len(pool) >= 3 else 2
            start = 0 if variant % 2 else len(pool) - k
            args = pool[start:start + k]
            del pool[start:start + k]
            self.rng.shuffle(args)
            p, g = c.compose(self.blocks[k], args)
            if variant % 3:
                pool.insert(0, p)  # parity chain
            else:
                pool.append(p)  # balanced compression
            carries.append(g)
        parity = pool[0]
        m = len(carries)

        @functools.lru_cache(None)
        def threshold(t):
            if t <= 0:
                return 1
            if t > m:
                return 0
            if t == 1:
                r = 0
                for x in carries:
                    r = c.OR(r, x)
                return r
            if t == m:
                r = 1
                for x in carries:
                    r = c.AND(r, x)
                return r
            f = self.block('threshold%d' % t, m) if t <= 4 else None
            if f is None and t == m // 2 + 1:
                f = self.block('majority', m)
            if f is not None:
                return c.compose(f, carries)[0]
            bits = self.compress(c, [carries], variant)
            return ge_decoder(c, bits, [t], m)[0]

        if fname.startswith('exact'):
            k = int(fname[5:])
            h = k // 2
            if h == 1 and m >= 2:
                # EXACT_1(y) = OR(y) AND NOT THR_2(y).
                eq = c.AND(threshold(1), threshold(2) ^ 1)
            else:
                eq = c.AND(threshold(h), threshold(h + 1) ^ 1)
            c.outputs = [c.AND(parity if k & 1 else parity ^ 1, eq)]
        elif fname in ('threshold2', 'threshold3', 'threshold4', 'majority'):
            k = n // 2 + 1 if fname == 'majority' else int(fname[9:])
            h = k // 2
            c.outputs = [threshold(h) if not k & 1 else
                         c.OR(threshold(h + 1), c.AND(parity, threshold(h)))]
        elif fname == 'mod4':
            r = 0
            for x in carries:
                r = c.XOR(r, x)
            c.outputs = [c.AND(parity ^ 1, r ^ 1)]
            if self.basis == 'u2':
                c = xor_to_and(c)
        else:
            return None
        return c.cleanup()


def restrict_inputs(c, fixed, complement=False):
    """Fix arbitrary primary input positions and optionally dualize inputs."""
    d = XAIG(c.n - len(fixed))
    args = []
    pos = 0
    for i in range(c.n):
        if i in fixed:
            args.append(fixed[i])
        else:
            pos += 1
            args.append(d.input(pos) ^ int(complement))
    d.outputs = d.compose(c, args)
    return d.cleanup()


def identify_outputs(c, source_function, zeros, ones, complement=False):
    """Use symmetric specifications to identify each output without guessing.

    Counts in the original circuit are ones+s, or ones+n-s after duality.
    Single outputs of SORT/SUM are also useful, e.g. threshold -> majority.
    """
    from spec import FUNCTIONS, is_trivial

    source_tables = spec(source_function, c.n + zeros + ones)
    shifted = [tuple(t[ones + (c.n - s if complement else s)]
                     for s in range(c.n + 1)) for t in source_tables]
    lookup = {}
    for fname in FUNCTIONS:
        if not is_trivial(fname, c.n):
            lookup.setdefault(tuple(tuple(t) for t in spec(fname, c.n)), []).append(fname)
    # Removing fixed inputs can make high SUM bits or outer SORT wires
    # constant. Drop these before matching the remaining multi-output map.
    index_sets = [list(range(len(shifted))),
                  [i for i, t in enumerate(shifted) if len(set(t)) > 1]]
    emitted = set()
    for indices in index_sets:
        for reverse in (False, True):
            order = indices[::-1] if reverse else indices
            for polarity in (0, 1):
                key = tuple(tuple(x ^ polarity for x in shifted[i]) for i in order)
                outputs = tuple(c.outputs[i] ^ polarity for i in order)
                for fname in lookup.get(key, []):
                    if (fname, outputs) in emitted:
                        continue
                    emitted.add((fname, outputs))
                    d = XAIG(c.n)
                    all_outputs = d.compose(c, d.inputs())
                    d.outputs = [all_outputs[i] ^ polarity for i in order]
                    yield fname, d.cleanup()
    for index, (lit, table) in enumerate(zip(c.outputs, shifted)):
        for polarity in (0, 1):
            key = (tuple(x ^ polarity for x in table),)
            for fname in lookup.get(key, []):
                d = XAIG(c.n)
                d.outputs = d.compose(c, d.inputs())
                d.outputs = [d.outputs[index] ^ polarity]
                yield fname, d.cleanup()
