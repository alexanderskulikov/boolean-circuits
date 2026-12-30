"""Use weight-preserving substitutions in existing count and sort circuits.

The source sees s+d, or n-s+d for the dual construction. Extra pins
may include complementary copies of live inputs. Optimize pin placements
by their actual cost after structural hashing and output pruning.
"""
from spec import spec, output_names
from store import best_circuit
from xaig import XAIG


def decode(c, wires, source, f, shift, dual):
    n = c.n
    N = len(wires) if source == 'sort' else None
    if source == 'sort' and f == 'sort':
        ys = wires[N - n - shift:N - shift]
        return [v ^ 1 for v in reversed(ys)] if dual else ys
    if source == 'sum' and f == 'sum':
        return [v ^ dual for v in wires[:n.bit_length()]]
    if source not in ('sum', 'sort'):
        return [wires[0] ^ (dual and not f.startswith('exact'))]

    def ge(k):
        if source == 'sort':
            return wires[N-k] if k <= N else 0
        if k >= (1 << len(wires)):
            return 0
        z = 1
        for i, v in enumerate(wires):
            z = (c.AND if (k >> i) & 1 else c.OR)(z, v)
        return z

    k = n // 2 + 1 if f == 'majority' else int(f[-1])
    if f.startswith('exact'):
        t = shift + (n-k if dual else k)
        if source == 'sort':
            return [c.AND(ge(t), ge(t+1) ^ 1)]
        eq = 1
        for i, v in enumerate(wires):
            eq = c.AND(eq, v ^ (1 - ((t >> i) & 1)))
        return [eq]
    return [ge(shift + (n+1-k if dual else k)) ^ dual]


def layouts(f, n, extra, source, dual):
    if source == 'sum' and f == 'sum':
        # Invert the low m bits of (2**m - 1) - s to recover s.
        shift = (1 << n.bit_length()) - 1 - n if dual else 0
        return [shift] if shift <= extra else []
    if source in ('sum', 'sort'):
        return list(range(extra+1))
    target = spec(f, n)[0]
    a = spec(source, n + extra)[0]
    flip = dual and not f.startswith('exact')
    return [d for d in range(extra+1)
            if all(x == (a[d+(n-i if dual else i)] ^ flip)
                   for i, x in enumerate(target))]


def build(source, base, f, n, dual, pins):
    c = XAIG(n)
    m = dict(pins)
    live = iter(v ^ dual for v in c.inputs())
    inputs = [m[i] if i in m else next(live) for i in range(base.n)]
    wires = c.compose(base, inputs)
    shift = sum(v == 1 for v in m.values()) + sum(v >= 2 for v in m.values()) // 2
    c.outputs = decode(c, wires, source, f, shift, dual)
    c.output_names = output_names(f, n)
    return c.cleanup()


def candidates(f, b, n, rng, source=None, trials=32):
    """Yield the cheapest sampled pin layout per source, plus one near tie."""
    if source is None:
        source = rng.choice([f, 'sort', 'sum']) if f not in ('sort', 'sum') else f
    choices = [(extra, dual, d)
               for extra in range(min(7, 63-n)+1) for dual in (0, 1)
               for d in layouts(f, n, extra, source, dual)
               if extra or dual or source != f]
    if not choices:
        return
    extra, dual, d = min((rng.choice(choices) for _ in range(3)), key=lambda a: a[0])
    base = best_circuit(source, b, n+extra)
    if base is None:
        return
    orig = [1]*d + [0]*(extra-d)
    diverse = {}
    best_pos = list(range(n, n+extra))
    low = float('inf')
    for j in range(trials if extra else 1):
        if j == 0:
            pos = best_pos[:]
        elif j % 3:
            pos = rng.sample(range(base.n), extra)
        else:
            pos = best_pos[:]
            i = rng.randrange(extra)
            pos[i] = rng.choice([p for p in range(base.n) if p not in pos])
        values = orig[:]
        if 0 < d < extra and j % 4 == 2:
            x = 2*rng.randint(1, n)
            values[0], values[-1] = x, x^1
        pins = list(zip(pos, values))
        c = build(source, base, f, n, dual, pins)
        s = c.size()
        if s < low:
            low, best_pos = s, pos
        if s <= low + 4:
            name = '%s_%d dual=%d pins=%s' % (source, base.n, dual, pins)
            diverse[tuple(c.nodes), tuple(c.outputs)] = (s, c, name)
    ranked = sorted(diverse.values(), key=lambda t: t[0])
    if ranked:
        yield ranked[0][1:]
        others = [r for r in ranked[1:] if r[0] <= low+3]
        if others:
            yield rng.choice(others)[1:]
