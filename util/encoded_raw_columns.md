# Four-bit raw tokens and nine-input arithmetic macros

This is a conditional search campaign. No stronger leading coefficient
is asserted. The code is [encoded_raw_columns.py](encoded_raw_columns.py),
using the dimension-independent generator and exact composition checker
in [encoded_wide.py](encoded_wide.py).

Let a token consist of four raw bits, with value their Hamming weight
in0,...,4. Preparing this representation costs zero gates. A macro takes
two such tokens and a bit z, and returns parity p and four carry wires C:

```
z + sum(A) + sum(B) = p + 2 sum(C).
```

The four carry outputs may have any individual functions satisfying this
relation on all512 inputs. Four ordinary full adders supply checked
20-gate B2 and28-gate U2 witnesses. The strict targets17 and27 would give
uniform SUM coefficients17/4 and27/4, respectively. Neither is achieved
by the baseline witness.

## Restricted parity architectures

There are46 unordered binary trees with nine leaves and9908 decorated
trees if each U2 XOR uses either of its two standard three-gate forms.
Since this raw macro is symmetric in all nine inputs, leaf labels can
be assigned in traversal order without repeating input permutations.
The default U2 selection contains128 decorated trees: every shape with
all XOR forms identical (92 trees), then36 more ranked by a fixed SHA256
of their structure. All46 native-XOR B2 shapes are included.

The U2 parity prefix costs24 gates, leaving three additional gates at
target27. The B2 prefix costs eight, leaving nine at target17. Every
intermediate prefix gate is exposed to synthesis and charged. The four
remaining outputs keep their full relational freedom. All fixed parity
outputs are checked on all512 input assignments before jobs are admitted.

An UNSAT result excludes its chosen prefix and target size only. A timeout
does not exclude that architecture. This sampling does not exhaust all
decorated trees or all possible parity circuits.

## Uniform proof and exact verification

Prepare floor(n/4) tokens, retaining up to three ordinary inputs. Apply
the macro to pairs of tokens while threading the ordinary low bit, then
retain the last low bit as the current sum output. Send each carry token
to the next column. Decode a leftover token to its four unary thresholds
and combine the bounded ordinary remainder by full and half adders.

Token counts halve, there are O(log n) columns, and at most floor(n/4)
macros in total. Thus a macro of cost t gives `(t/4)n+O(log n)` for every
n. Every operation preserves a nonnegative weighted sum. The exact
trace verifier checks the actual small gate cones on all512 local
assignments and cancels these identities in an integer-weight multiset.
After subtracting the m output bits, every remainder weight is a multiple
of2^m. Since the input sum is at most n<2^m, the remainder is zero.
This is a full SUM specification proof, independent of finite tests.

Tests check both baseline macros, every remainder case through32 inputs
and selected sizes through127 by this exact checker. Full BDD checks
additionally cover sizes through18. A genuine SAT suffix control starts
with the28-gate macro as its charged prefix and returns coefficient7;
this prevents treating an uncharged prefix as an improvement. Actual
improving workers use the same certificate path as three-wire macros.

Generate the174 default targets with

```
.venv/bin/python util/encoded_raw_columns.py --tasks-out TASKS
```

Submit through the existing controller's `enqueue` command. Jobs retain
`wide_tokens=true`; never load them into the two-wire layer graph.
