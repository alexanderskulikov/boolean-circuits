# Nonlinear three-wire count encodings

The seven linear encodings in encoded_wide.md are a small part of the
possible three-wire representations. Here preparations may be nonlinear
and may select any valid alias for each input weight. These are additional
conditional search targets; no stronger leading coefficient is asserted.

## The representation family

Start with all encodings on the eight physical codes having multiplicities
1,3,3,1 for values 0,1,2,3. There are 1120 labelled encodings. Complementing
output wires puts the unique zero at code000; then permuting the three
wires leaves exactly30 classes. `all_encodings` enumerates them directly.
Seven are the earlier linear classes; the other23 supply new targets.

Checked fallback preparations come from reversible three-bit maps. CNOT
replaces one wire by its XOR with another. Toffoli replaces one wire by
its XOR with the AND of the other two. They cost1 and2 B2 gates, or3 and4
U2 gates before possible sharing. Both preserve000. Dijkstra visits all
5040 permutations of the seven other codes. It returns explicit paths
and output permutations for every one of the30 count-encoding classes.
Reversing the path gives a checked actual inverse. This establishes
coverage and supplies upper bounds, without asserting Boolean optimality.

The relation for a preparation is weaker than being a permutation:
every raw assignment may map to any alias of its count. Exact synthesis
on three raw inputs exploits this freedom. A bounded refinement first
tries six B2 or eight U2 gates, or one fewer than the fallback, whichever
is smaller, and descends while SAT. Every returned preparation is checked
on all eight raw assignments. UNKNOWN and a restricted initial target
do not establish a minimum size. The first run improved38 of46 nonlinear
preparations relative to reversible paths.

## Macros and all-n certificates

The same seven-input/four-output macro relation, proof of coefficient
(a+t)/3, generator and exact full-circuit composition certificate from
encoded_wide.md apply without change. A macro is checked on ALL128 codes,
including preparation aliases never actually used on the bottom column.
Every used value remains nonnegative and all generated sum bits have
an independently replayable exact certificate.

The fallback macro decodes each token with a value-correct reversible
decoder, applies three full adders, then prepares the carry token.
U2 uses the seven-gate U2 full adder directly. Expanding an arbitrary
small B2 full adder can cost more; the raw U2 fallback is explicitly
checked to cost21, the known baseline. The new relation-refined preparation
need not be invertible; the decoder still preserves the token's value
on every code, which is all the composition proof needs.

The46 nonlinear targets use a+t<=13 in B2 or<=20 in U2. For every positive,
the actual preparation and macro sizes are charged and the entire family
is checked as described in encoded_wide.md. Exact composition proves the
whole circuit at all generated sizes; BDD checks supplement it through18.
Separate eSLIM, ABC and local
improvement jobs also optimize checked21-gate raw U2 fallback seeds.

Reproduce preparation refinement with `encoded_wide_reversible.py
--refine-preparations-out FILE`. Then generate jobs with `--tasks-out TASKS
--preparations FILE` and submit them through the existing controller inbox.

## Fixed parity prefixes

`encoded_prefix.py` supports another restricted architecture. All gates of
a chosen prefix are charged, its intermediate values become SAT inputs,
and the remaining outputs are synthesized. Fixed outputs are checked on
every row before solving; the completed macro is checked on the original
relation after composition. A negative result excludes only that prefix.

Initial U2 probes use ordered unary pairs (0,1,unused,2) and the MDFA code
(0,1,2,1). A unary pair's parity is OR_bit AND NOT AND_bit, just one gate
on valid codes; the MDFA token already exposes parity. Two tree shapes
and both standard three-AND XOR expansions give eight prefixes per code.
They have8 or6 gates respectively, leaving3 or4 extra gates at the strict
13/2 coefficient target. These are sixteen conditional experiments.
Wiring-only positive controls and every fixed parity row are verified by
test_encoded_prefix.py. No negative prefix result is a global lower bound.
The raw seven-input tree campaign and cheap partial-code parity decoders
are described separately in [encoded_prefix.md](encoded_prefix.md).

## Closed subsets of reachable codes

A relational preparation can use fewer than all eight physical codes.
`partial_tasks` declares either one unused alias or all unused aliases
invalid, then canonicalizes and deduplicates these representations. Each
macro input is restricted to valid codes; its output must also be valid.
All four values 0,...,3 remain represented because the checked preparation
must handle every raw weight. Restricting only the inputs without requiring
output closure would be insufficient; these tasks enforce both conditions.

The exact composition checker now maintains validity as an invariant of
token terms. A preparation is checked on every assignment and must return
a valid token. A macro is checked on every assignment of its valid input
tokens and must return a valid token. A decoder is checked on every valid
input code. The multiset may consume only previously produced tokens, so
these preconditions hold throughout the actual complete circuit. All
remaining token values are therefore nonnegative, and the same final
integer-weight argument proves the complete SUM specification.

For example, (0,1,1,2,unused,unused,2,3) consists of one ordinary bit and
an ordered OR/AND pair. Its two-gate U2 preparation is
(b,a OR c,a AND c); the macro has72 valid input assignments. The positive
control uses three full adders followed by sorting two carry bits, and
checks complete certificates through127, with additional full BDD checks
through18. The strict target remains a+t<=20, not the larger control cost.
