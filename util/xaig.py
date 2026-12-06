"""XAIG with complemented edges: the common representation of all circuits.

Every non-degenerate binary Boolean function is AND or XOR up to negations of
its inputs and output.  So a circuit over B2 with free NOT gates is the same as
an XAIG with complemented edges, and its size is the number of AND and XOR
nodes.  A circuit over U2 (all binary functions except XOR and XNOR, NOT free)
is an AIG: an XAIG without XOR nodes.

Literals follow the AIGER convention: lit = 2 * node + neg.  Node 0 is the
constant 0, nodes 1..n are the inputs x1..xn, the other nodes are gates.
"""

import os
import re
import struct

AND, XOR = 'AND', 'XOR'


def neg(lit):
    return lit ^ 1


class XAIG:
    def __init__(self, n):
        self.n = n
        self.nodes = [None] * (n + 1)  # gates: (kind, la, lb), la <= lb
        self.strash = {}
        self.outputs = []
        self.output_names = None

    # ---------------------------------------------------------------- build
    def input(self, i):
        """Literal of input x_i, 1-based."""
        assert 1 <= i <= self.n
        return 2 * i

    def inputs(self):
        return [2 * i for i in range(1, self.n + 1)]

    def is_gate(self, node):
        return node > self.n

    def AND(self, a, b):
        if a > b:
            a, b = b, a
        if a == 0:
            return 0
        if a == 1:
            return b
        if a == b:
            return a
        if a == neg(b):
            return 0
        key = (AND, a, b)
        node = self.strash.get(key)
        if node is None:
            node = len(self.nodes)
            self.nodes.append(key)
            self.strash[key] = node
        return 2 * node

    def XOR(self, a, b):
        c = (a & 1) ^ (b & 1)
        a &= ~1
        b &= ~1
        if a > b:
            a, b = b, a
        if a == 0:
            return b ^ c
        if a == b:
            return c
        key = (XOR, a, b)
        node = self.strash.get(key)
        if node is None:
            node = len(self.nodes)
            self.nodes.append(key)
            self.strash[key] = node
        return 2 * node + c

    def OR(self, a, b):
        return neg(self.AND(neg(a), neg(b)))

    def NOT(self, a):
        return neg(a)

    def MUX(self, s, a, b):
        """s ? a : b"""
        return self.OR(self.AND(s, a), self.AND(neg(s), b))

    def gate_tt(self, tt, a, b):
        """Binary gate given by its truth table: tt[i] for (a, b) = 00, 01, 10, 11
        (string like '0110' or int with bit 3 for 00 ... as string order)."""
        if isinstance(tt, str):
            t = [int(c) for c in tt]
        else:
            t = [(tt >> (3 - i)) & 1 for i in range(4)]
        ones = sum(t)
        if ones == 0:
            return 0
        if ones == 4:
            return 1
        if t == [0, 1, 1, 0]:
            return self.XOR(a, b)
        if t == [1, 0, 0, 1]:
            return neg(self.XOR(a, b))
        if t == [0, 0, 1, 1]:
            return a
        if t == [1, 1, 0, 0]:
            return neg(a)
        if t == [0, 1, 0, 1]:
            return b
        if t == [1, 0, 1, 0]:
            return neg(b)
        if ones == 1:
            i = t.index(1)
            return self.AND(a ^ (1 - (i >> 1)), b ^ (1 - (i & 1)))
        i = t.index(0)
        return neg(self.AND(a ^ (1 - (i >> 1)), b ^ (1 - (i & 1))))

    # ------------------------------------------------------------ analysis
    def reachable(self):
        seen = set()
        stack = [l >> 1 for l in self.outputs]
        while stack:
            v = stack.pop()
            if v in seen:
                continue
            seen.add(v)
            if self.is_gate(v):
                _, a, b = self.nodes[v]
                stack.append(a >> 1)
                stack.append(b >> 1)
        return seen

    def size(self):
        return sum(1 for v in self.reachable() if self.is_gate(v))

    def num_xor(self):
        return sum(1 for v in self.reachable()
                   if self.is_gate(v) and self.nodes[v][0] == XOR)

    def is_aig(self):
        return self.num_xor() == 0

    def cleanup(self):
        """Rebuild: drop dead gates, re-run structural hashing and the local
        simplifications of AND/XOR."""
        new = XAIG(self.n)
        new.output_names = self.output_names
        m = {0: 0}
        for i in range(1, self.n + 1):
            m[i] = 2 * i
        live = self.reachable()

        def lit(l):
            return m[l >> 1] ^ (l & 1)

        for v in range(self.n + 1, len(self.nodes)):
            if v not in live:
                continue
            k, a, b = self.nodes[v]
            m[v] = new.AND(lit(a), lit(b)) if k == AND else new.XOR(lit(a), lit(b))
        new.outputs = [lit(l) for l in self.outputs]
        return new

    def topo_ok(self):
        return all(not self.is_gate(v) or (self.nodes[v][1] >> 1 < v and self.nodes[v][2] >> 1 < v)
                   for v in range(len(self.nodes)))

    def compose(self, other, input_lits):
        """Instantiate circuit `other` here with its inputs bound to
        `input_lits`; return the list of its output literals."""
        assert len(input_lits) == other.n
        m = {0: 0}
        for i in range(1, other.n + 1):
            m[i] = input_lits[i - 1]

        def lit(l):
            return m[l >> 1] ^ (l & 1)

        live = other.reachable()
        for v in range(other.n + 1, len(other.nodes)):
            if v not in live:
                continue
            k, a, b = other.nodes[v]
            m[v] = self.AND(lit(a), lit(b)) if k == AND else self.XOR(lit(a), lit(b))
        return [lit(l) for l in other.outputs]


# -------------------------------------------------------------------- parsing
def _finish(c, defs, input_names, output_names):
    """defs: name -> (op, args); op is a callable(c, [lits]) -> lit.
    Resolves in dependency order (files need not be topologically sorted)."""
    lit_of = {name: 2 * (i + 1) for i, name in enumerate(input_names)}
    import sys
    sys.setrecursionlimit(100000)

    def resolve(name):
        if name in lit_of:
            return lit_of[name]
        stack = [name]
        while stack:
            cur = stack[-1]
            if cur in lit_of:
                stack.pop()
                continue
            if cur not in defs:
                raise ValueError('undefined signal %s' % cur)
            op, args = defs[cur]
            missing = [a for a in args if a not in lit_of]
            if missing:
                stack.extend(missing)
                if len(stack) > 10 * (len(defs) + 10):
                    raise ValueError('cycle')
                continue
            lit_of[cur] = op(c, [lit_of[a] for a in args])
            stack.pop()
        return lit_of[name]

    c.outputs = [resolve(o) for o in output_names]
    c.output_names = list(output_names)
    return c


def _multi(fn):
    def op(c, ls):
        r = ls[0]
        for l in ls[1:]:
            r = fn(c, r, l)
        return r
    return op


_BENCH_OPS = {
    'AND': _multi(lambda c, a, b: c.AND(a, b)),
    'OR': _multi(lambda c, a, b: c.OR(a, b)),
    'XOR': _multi(lambda c, a, b: c.XOR(a, b)),
}
_BENCH_OPS['NAND'] = lambda c, ls: neg(_BENCH_OPS['AND'](c, ls))
_BENCH_OPS['NOR'] = lambda c, ls: neg(_BENCH_OPS['OR'](c, ls))
_BENCH_OPS['XNOR'] = lambda c, ls: neg(_BENCH_OPS['XOR'](c, ls))
_BENCH_OPS['NXOR'] = _BENCH_OPS['XNOR']
_BENCH_OPS['NOT'] = lambda c, ls: neg(ls[0])
_BENCH_OPS['GT'] = lambda c, ls: c.AND(ls[0], neg(ls[1]))
_BENCH_OPS['LT'] = lambda c, ls: c.AND(neg(ls[0]), ls[1])
_BENCH_OPS['GEQ'] = lambda c, ls: c.OR(ls[0], neg(ls[1]))
_BENCH_OPS['LEQ'] = lambda c, ls: c.OR(neg(ls[0]), ls[1])
_BENCH_OPS['IFF'] = lambda c, ls: ls[0]
_BENCH_OPS['BUFF'] = lambda c, ls: ls[0]
_BENCH_OPS['BUF'] = _BENCH_OPS['BUFF']


def _lut_op(tt, k):
    def op(c, ls):
        if k == 0:
            return tt & 1
        if k == 1:
            # bit i = value at input i
            t0, t1 = tt & 1, (tt >> 1) & 1
            if t0 == t1:
                return t0
            return ls[0] if t1 else neg(ls[0])
        if k == 2:
            # ABC: bit index = a + 2b (a = first fanin)
            s = ''.join(str((tt >> (ai + 2 * bi)) & 1) for ai in (0, 1) for bi in (0, 1))
            return c.gate_tt(s, ls[0], ls[1])
        raise ValueError('LUT with %d inputs is not a binary gate' % k)
    return op


def read_bench(path):
    inputs, outputs, defs = [], [], {}
    with open(path) as f:
        for line in f:
            line = line.split('#')[0].strip()
            if not line:
                continue
            m = re.match(r'INPUT\s*\(\s*([^)\s]+)\s*\)$', line, re.I)
            if m:
                inputs.append(m.group(1))
                continue
            m = re.match(r'OUTPUT\s*\(\s*([^)\s]+)\s*\)$', line, re.I)
            if m:
                outputs.append(m.group(1))
                continue
            m = re.match(r'(\S+)\s*=\s*LUT\s+0x([0-9a-fA-F]+)\s*\(\s*(.*?)\s*\)$', line)
            if m:
                args = [a.strip() for a in m.group(3).split(',') if a.strip()]
                defs[m.group(1)] = (_lut_op(int(m.group(2), 16), len(args)), args)
                continue
            m = re.match(r'(\S+)\s*=\s*([A-Za-z]+)\s*\(\s*(.*?)\s*\)$', line)
            if m:
                op = m.group(2).upper()
                args = [a.strip() for a in m.group(3).split(',') if a.strip()]
                if op not in _BENCH_OPS:
                    raise ValueError('unknown gate %s in %s' % (op, path))
                defs[m.group(1)] = (_BENCH_OPS[op], args)
                continue
            m = re.match(r'(\S+)\s*=\s*(vdd|gnd|1|0)$', line, re.I)
            if m:
                v = 1 if m.group(2).lower() in ('vdd', '1') else 0
                defs[m.group(1)] = ((lambda vv: lambda c, ls: vv)(v), [])
                continue
            raise ValueError('cannot parse line %r in %s' % (line, path))
    c = XAIG(len(inputs))
    return _finish(c, defs, inputs, outputs)


def read_ckt(path):
    """circuit_improvement format: header 'n gates outputs', input names,
    gate lines 'name a b tttt' (tt for ab = 00 01 10 11), last line outputs."""
    with open(path) as f:
        lines = [l.strip() for l in f if l.strip()]
    n, g, o = map(int, lines[0].split()[:3])
    inputs = lines[1].split()
    assert len(inputs) == n
    defs = {}
    for line in lines[2:2 + g]:
        name, a, b, tt = line.split()
        defs[name] = ((lambda t: lambda c, ls: c.gate_tt(t, ls[0], ls[1]))(tt), [a, b])
    outputs = ' '.join(lines[2 + g:]).split()
    assert len(outputs) == o, path
    c = XAIG(n)
    return _finish(c, defs, inputs, outputs)


def read_blif(path):
    inputs, outputs, defs = [], [], {}
    with open(path) as f:
        text = f.read().replace('\\\n', ' ')
    lines = [l.split('#')[0].rstrip() for l in text.split('\n')]
    i = 0
    while i < len(lines):
        t = lines[i].split()
        i += 1
        if not t:
            continue
        if t[0] == '.inputs':
            inputs += t[1:]
        elif t[0] == '.outputs':
            outputs += t[1:]
        elif t[0] == '.names':
            args, out = t[1:-1], t[-1]
            cubes = []
            while i < len(lines) and lines[i].strip() and not lines[i].strip().startswith('.'):
                cubes.append(lines[i].split())
                i += 1
            k = len(args)
            if k > 2:
                raise ValueError('gate with %d inputs in %s' % (k, path))
            tt = [0] * (1 << k)
            onset = True
            for cube in cubes:
                if k == 0:
                    pat, val = '', cube[0]
                else:
                    pat, val = cube
                onset = val == '1'
                for idx in range(1 << k):
                    bits = [(idx >> (k - 1 - j)) & 1 for j in range(k)]
                    if all(p == '-' or int(p) == bb for p, bb in zip(pat, bits)):
                        tt[idx] = 1
            if not onset:
                tt = [1 - v for v in tt]
            if not cubes:
                tt = [0] * (1 << k)
            if k == 0:
                defs[out] = ((lambda v: lambda c, ls: v)(tt[0]), [])
            elif k == 1:
                defs[out] = ((lambda t: lambda c, ls: (ls[0] if t == [0, 1] else neg(ls[0]) if t == [1, 0] else t[0]))(tt), args)
            else:
                s = ''.join(map(str, tt))
                defs[out] = ((lambda s: lambda c, ls: c.gate_tt(s, ls[0], ls[1]))(s), args)
        elif t[0] in ('.model', '.end', '.default_input_arrival'):
            pass
        else:
            raise ValueError('unsupported blif line %r' % lines[i - 1])
    c = XAIG(len(inputs))
    return _finish(c, defs, inputs, outputs)


def read_aiger(path):
    """Binary (aig) or ASCII (aag) AIGER, combinational."""
    with open(path, 'rb') as f:
        data = f.read()
    nl = data.index(b'\n')
    hdr = data[:nl].split()
    fmt = hdr[0].decode()
    M, I, L, O, A = map(int, hdr[1:6])
    assert L == 0, 'latches not supported'
    pos = nl + 1

    def readline():
        nonlocal pos
        e = data.index(b'\n', pos)
        s = data[pos:e]
        pos = e + 1
        return s

    c = XAIG(I)
    m = {0: 0}
    if fmt == 'aag':
        ins = [int(readline()) for _ in range(I)]
        for k, l in enumerate(ins):
            m[l >> 1] = 2 * (k + 1)
        outs = [int(readline()) for _ in range(O)]
        ands = [tuple(map(int, readline().split())) for _ in range(A)]
    else:
        for k in range(I):
            m[k + 1] = 2 * (k + 1)
        outs = [int(readline()) for _ in range(O)]
        ands = []
        for k in range(A):
            lhs = 2 * (I + L + k + 1)
            vals = []
            for _ in range(2):
                x, sh = 0, 0
                while True:
                    byte = data[pos]
                    pos += 1
                    x |= (byte & 0x7f) << sh
                    sh += 7
                    if not byte & 0x80:
                        break
                vals.append(x)
            r0 = lhs - vals[0]
            r1 = r0 - vals[1]
            ands.append((lhs, r0, r1))

    def lit(l):
        return m[l >> 1] ^ (l & 1)

    pending = list(ands)
    # aag may be unordered
    while pending:
        rest = []
        for lhs, r0, r1 in pending:
            if (r0 >> 1) in m and (r1 >> 1) in m:
                m[lhs >> 1] = c.AND(lit(r0), lit(r1))
            else:
                rest.append((lhs, r0, r1))
        if len(rest) == len(pending):
            raise ValueError('bad aiger')
        pending = rest
    c.outputs = [lit(l) for l in outs]
    return c


def read_any(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == '.bench':
        return read_bench(path)
    if ext == '.ckt':
        return read_ckt(path)
    if ext == '.blif':
        return read_blif(path)
    if ext in ('.aig', '.aag'):
        return read_aiger(path)
    raise ValueError('unknown format ' + path)


# -------------------------------------------------------------------- writing
def write_bench(c, path, comments=(), output_names=None):
    c = c.cleanup()
    out_names = output_names or c.output_names or ['y%d' % i for i in range(len(c.outputs))]
    live = c.reachable()
    name = {0: None}
    for i in range(1, c.n + 1):
        name[i] = 'x%d' % i
    gates = [v for v in range(c.n + 1, len(c.nodes)) if v in live]
    for k, v in enumerate(gates):
        name[v] = 'g%d' % (k + 1)
    lines = ['# ' + s for s in comments]
    lines += ['INPUT(x%d)' % i for i in range(1, c.n + 1)]
    lines += ['OUTPUT(%s)' % o for o in out_names]
    negs = {}
    body = []

    def ref(l):
        v = l >> 1
        if v == 0:
            raise ValueError('constant inside circuit')
        if not l & 1:
            return name[v]
        if v not in negs:
            negs[v] = name[v] + '_n'
            body.append('%s = NOT(%s)' % (negs[v], name[v]))
        return negs[v]

    for v in gates:
        k, a, b = c.nodes[v]
        if k == XOR:
            body.append('%s = XOR(%s, %s)' % (name[v], ref(a), ref(b)))
        elif a & 1 and b & 1:
            body.append('%s = NOR(%s, %s)' % (name[v], name[a >> 1], name[b >> 1]))
        else:
            body.append('%s = AND(%s, %s)' % (name[v], ref(a), ref(b)))
    for o, l in zip(out_names, c.outputs):
        v = l >> 1
        if v == 0:
            raise ValueError('constant output not supported')
        body.append('%s = %s(%s)' % (o, 'NOT' if l & 1 else 'BUFF', name[v]))
    with open(path, 'w') as f:
        f.write('\n'.join(lines + body) + '\n')


def write_blif(c, path):
    """2-input .names per gate; complemented edges folded into the cubes.
    Output negations are folded into the driving gate when possible."""
    c = c.cleanup()
    live = c.reachable()
    gates = [v for v in range(c.n + 1, len(c.nodes)) if v in live]
    # polarity of the signal stored for each gate
    pol = {v: 0 for v in gates}
    outpol = {}
    for l in c.outputs:
        outpol.setdefault(l >> 1, set()).add(l & 1)
    for v, ps in outpol.items():
        if v in pol and ps == {1}:
            pol[v] = 1
    name = {i: 'x%d' % i for i in range(1, c.n + 1)}
    for v in gates:
        name[v] = 'g%d' % v
    lines = ['.model top', '.inputs ' + ' '.join('x%d' % i for i in range(1, c.n + 1))]
    onames = ['o%d' % i for i in range(len(c.outputs))]
    lines.append('.outputs ' + ' '.join(onames))

    def stored_neg(l):
        v = l >> 1
        return (l & 1) ^ pol.get(v, 0)

    for v in gates:
        k, a, b = c.nodes[v]
        na, nb = stored_neg(a), stored_neg(b)
        lines.append('.names %s %s %s' % (name[a >> 1], name[b >> 1], name[v]))
        rows = []
        for x in (0, 1):
            for y in (0, 1):
                xa, yb = x ^ na, y ^ nb
                val = (xa & yb) if k == AND else (xa ^ yb)
                val ^= pol[v]
                if val:
                    rows.append('%d%d 1' % (x, y))
        lines += rows
    for o, l in zip(onames, c.outputs):
        v = l >> 1
        if v == 0:
            lines.append('.names %s' % o)
            if l & 1:
                lines.append('1')
            continue
        s = (l & 1) ^ pol.get(v, 0)
        lines.append('.names %s %s' % (name[v], o))
        lines.append('0 1' if s else '1 1')
    lines.append('.end')
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def write_aag(c, path):
    c = c.cleanup()
    assert c.is_aig()
    live = c.reachable()
    gates = [v for v in range(c.n + 1, len(c.nodes)) if v in live]
    idx = {0: 0}
    for i in range(1, c.n + 1):
        idx[i] = i
    for k, v in enumerate(gates):
        idx[v] = c.n + 1 + k

    def lit(l):
        return 2 * idx[l >> 1] + (l & 1)

    lines = ['aag %d %d 0 %d %d' % (c.n + len(gates), c.n, len(c.outputs), len(gates))]
    lines += [str(2 * i) for i in range(1, c.n + 1)]
    lines += [str(lit(l)) for l in c.outputs]
    for v in gates:
        _, a, b = c.nodes[v]
        lines.append('%d %d %d' % (2 * idx[v], lit(b), lit(a)) if lit(a) < lit(b) else
                     '%d %d %d' % (2 * idx[v], lit(a), lit(b)))
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def xor_to_and(c):
    """Replace every XOR node by three AND nodes (U2 version of the circuit)."""
    new = XAIG(c.n)
    new.output_names = c.output_names
    m = {0: 0}
    for i in range(1, c.n + 1):
        m[i] = 2 * i
    live = c.reachable()

    def lit(l):
        return m[l >> 1] ^ (l & 1)

    for v in range(c.n + 1, len(c.nodes)):
        if v not in live:
            continue
        k, a, b = c.nodes[v]
        a, b = lit(a), lit(b)
        if k == AND:
            m[v] = new.AND(a, b)
        else:
            m[v] = neg(new.AND(neg(new.AND(a, neg(b))), neg(new.AND(neg(a), b))))
    new.outputs = [lit(l) for l in c.outputs]
    return new
