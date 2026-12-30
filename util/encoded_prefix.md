# Charged parity prefixes for arithmetic macros

This is a restricted synthesis campaign, with no improved coefficient
asserted. A fixed prefix computes the actual parity output of a macro.
All prefix gates are charged. Every intermediate prefix wire is exposed
to the remaining synthesis problem; the other macro outputs retain their
full relational freedom. The completed circuit is checked against the
original macro relation after composition.

A negative answer excludes only the prescribed prefix and target size.
It is not a lower bound for arbitrary arithmetic circuits. Decoder
timeouts likewise do not establish decoder optimality.

## Raw seven-input tokens

For the raw three-wire representation, the macro counts seven ordinary
input bits and returns parity together with three redundant carry bits.
Its relation is invariant under every permutation of the seven inputs.
Consequently one can enumerate unordered binary parity trees and assign
their leaves consecutively. There are eleven tree shapes with seven
leaves. Over U2, independently choose at each internal node either

```
(x OR y) AND NOT(x AND y)
(x AND NOT y) OR (NOT x AND y).
```

Canonicalizing unordered decorated trees gives 616 prefixes. Each has
18 gates, leaving two gates at target size20. Native B2 XOR gives eleven
six-gate prefixes, leaving seven gates at target size13. All prefix
outputs are checked on all128 macro input assignments before submission.
These are 627 additional restricted targets, rather than a complete
enumeration of all small parity circuits.

Reproduce the task file with

```
.venv/bin/python util/encoded_prefix.py --raw-trees --tasks-out TASKS
```

## Partial three-wire representations

For a checked encoding E, synthesize a small unary decoder of
`V_E(code) mod 2`. Only valid input codes constrain this decoder. Each
actual decoder is checked exhaustively on every valid code and its gates
are charged twice, once for each macro input token. Compose the two
decoded parities and the ordinary input bit using both binary tree
shapes, and both U2 XOR expansions at each node.

The initial selection uses preparation size at most2 in B2 or3 in U2.
All23 selected representations have checked decoders: B2 has two size1
and nine size2; U2 has two size3 and ten size4. The resulting campaign
has22 B2 and96 U2 targets. Its portable decoder witnesses and search
statuses are in [data/encoded_parity_decoders.json](data/encoded_parity_decoders.json).
Any earlier timeout is retained, and no optimality claim is made.

For example E=(0,1,1,2,invalid,invalid,2,3) has preparation
`(b, a OR c, a AND c)` of size2. Its value parity is
`b XOR (OR_bit AND NOT AND_bit)`, of size2 B2 or4 U2. A U2 macro prefix
therefore has14 gates and leaves four extra gates at the strict target18.
Every fixed output is checked on all72 valid macro input assignments.
The remaining outputs must themselves be valid codes.

Generate these jobs from the nonlinear and partial task files with

```
.venv/bin/python util/encoded_prefix.py --wide-tasks INPUT1 INPUT2 \
  --decoders-out DECODERS --tasks-out TASKS
```

Submit task files through the running controller's `enqueue` command.
Positive witnesses use the full verification and uniform-family proof
from [encoded_wide.md](encoded_wide.md). A prefix restriction does not
weaken the final specification. Tests check every prescribed parity row,
including partial-code aliases, and a genuine SAT composition control.
