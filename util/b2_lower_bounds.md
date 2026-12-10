# Stronger constant terms in B2 lower bounds

NOT gates and constants are free. All bounds below concern unrestricted
circuits over the complete binary basis, including XOR. They improve the
repository's previous table; literature novelty is not asserted. **The
leading coefficients remain unchanged.**

Write T(n,k)=[|x| >= k] and E(n,k)=[|x| = k]. The deductions are:

* SORT: at least 3n-2 gates for n>=4 (and exactly 6 for n=3).
* Every interior threshold T(n,k), 2<=k<=n-1: at least 2n-1 for n>=4.
* Every interior exact weight E(n,k), 1<=k<=n-1: at least 2n-1 for n>=5.
  For n=4 the bounds are 7, 6, 7 for k=1,2,3 respectively;
  for n=3 the two interior exact weights cost 4.

In particular, the B2 rows for THR2, THR3, THR4, EXACT2 and EXACT3
can all use 2n-1 in their indicated domains. THR4 needs n>=5;
EXACT2 needs n>=5, with its smaller cases stated separately.

## Two deletions with a prescribed value

Take a reduced circuit for a symmetric scalar function f on n>=3 inputs.
Suppose f is neither a constant, an AND, an OR, a parity, nor the complement
of one of these. There is an input of fanout at least two. Consequently,
for **either prescribed value** a in {0,1}, an input can be fixed to a
while deleting at least two gates:

$$C_{B_2}(f)\ge C_{B_2}(f\vert_{x=a})+2.$$

Here is a useful stronger structural statement. Choose any first-level
gate g(x,y). At least one of x,y has fanout at least two. Otherwise all
information about this pair reaches the outputs through g alone.
Write f_s for the value of f on weight s. For each fixed assignment of
the other variables, of weight s, the values
(f_s,f_{s+1},f_{s+1},f_{s+2}) must factor through g.

If g(0,1) differs from g(1,0), the downstream one-bit response takes
the same value on both possible bits, by symmetry. It is constant for
every context; since f depends on x this is impossible. Otherwise g,
up to output complementation, is AND, OR or XOR (degenerate gates have
already been removed). AND identifies pair weights 0 and 1, forcing
f_0=...=f_{n-1}; OR forces f_1=...=f_n; XOR forces f_s=f_{s+2}.
These are precisely the excluded families.

Fix the input whose fanout is at least two to the requested value.
Each of its successor gates becomes a constant or a unary function of
its other input. All those gates can be removed, since unary functions
are free. This works for XOR as well as for canalyzing gates; there is
no transfer of the U2 blocking lemma here.

## Three deletions for SORT

Consider a SORT circuit with n>=3 inputs. A first-level gate B(x,y)
cannot be the only successor of both x and y: with the remaining inputs
fixed, the full output vector distinguishes the three pair weights,
whereas a single bit cannot. Choose x of fanout at least two.

If its fanout is at least three, either restriction deletes three gates.
Otherwise its two successor gates are B and A. Neither extreme sorted
output is B, since each depends on all n inputs. The AND and OR outputs
are distinct gates, even up to complementation. At most one is A.
Choose x=0 if the AND output is not A; otherwise choose x=1, so that
the OR output is not A.

In either case A and B become unary and disappear, and the selected
extreme output gate becomes constant and disappears as well. These are
three distinct gates. The constant assertion is semantic: it follows
from the specified output function, even when purely syntactic constant
propagation would not discover it. Replacing that gate by its constant
throughout the restricted circuit is valid, including at shared uses.
The remaining nonconstant outputs are exactly SORT on n-1 inputs. Thus

$$C_{B_2}(\mathrm{SORT}_n)\ge C_{B_2}(\mathrm{SORT}_{n-1})+3.$$

The terminal bound SORT4>=10 gives 3(n-4)+10=3n-2 for n>=4.
Using SORT3>=6 instead already gives 3n-3 for n>=3; the elementary
two-input terminal bound gives 3n-4 for n>=2 without a SAT terminal.

## Choosing terminal restrictions

For thresholds, while n>4 keep the threshold interior: fix 0 if k<n-1
and fix 1 if k=n-1. Every step meets the scalar lemma's hypothesis
and costs at least two gates. At n=4 the remaining threshold is 2 or 3.
These are dual under complementation of all inputs and the output,
and both have complexity 7. Hence T(n,k)>=2(n-4)+7=2n-1.

For exact weights with n>=5, one can finish at E(4,1) or E(4,3),
both of complexity 7. Explicitly:

* If k<=n-3, fix k-1 inputs to 1 and n-k-3 inputs to 0,
  finishing at E(4,1).
* If k>=n-2, fix k-3 inputs to 1 and n-k-1 inputs to 0,
  finishing at E(4,3).

In the first case k>=1; in the second k>=3 because n>=5. All counts
are nonnegative and total n-4. Applying the ones first and then the
zeros keeps 1<=k<=n-1 throughout, so every intermediate function is
outside the excluded simple families. This proves E(n,k)>=2n-1.
Notice that E(4,2) only costs 6: fixing a 1 rather than a 0 when starting
from E(5,2) is essential for the stronger uniform bound.

The separate bound E(4,2)>=6 follows from E(3,2)>=4 and one prescribed
zero restriction. Input complementation handles E(3,1) and E(4,1).

## Certified finite terminals and encoding completeness

The terminal lower bounds are obtained by UNSAT certificates for these
sizes, over B2:

| function | inputs | excluded gate count | resulting lower bound |
|---|---:|---:|---:|
| EXACT2 | 3 | 3 | 4 |
| THR2 | 4 | 6 | 7 |
| EXACT3 | 4 | 6 | 7 |
| SORT | 3 | 5 | 6 |
| SORT | 4 | 9 | 10 |

They match independently verified stored upper-bound witnesses.
EXACT3 on four inputs is the input complement of EXACT1, **not** THR3;
the two scalar seven-gate terminals have separate certificates.

The script exports the unrestricted default encoding from `exact.py`:
all truth-table rows, all nondegenerate zero-preserving binary gates,
all predecessor pairs and arbitrary complemented output selections.
Any circuit with free NOTs can be normalized this way by complementing
internal signals and moving the complement onto subsequent truth tables.
Adjacent independent gates may be topologically ordered by their
predecessor pairs, which justifies the encoding's ordering constraints.
We additionally require exactly one predecessor pair and one source per
output, and put the first gate on inputs 1 and 2. Every actual circuit
has single choices, and input permutation gives this first pair because
all target outputs are symmetric. No gate type or output order is fixed.

The encoding requires every gate to be used. To see why excluding just
the largest indicated size excludes **all smaller sizes**, use padding.
Each target has a nonaffine output, so every circuit has a nonaffine gate.
In normalized form this gate is xy, x AND NOT y, NOT x AND y, or x OR y.
Put b=x XOR y. Replace the gate respectively by

$$x\land\neg b,\quad x\land b,\quad\neg x\land b,\quad x\lor b.$$

Together with the gate computing b, each is a two-gate replacement of
the original one-gate function. Both new gates are used, nondegenerate
and zero-preserving, and a nonaffine gate remains for further padding.
Thus any smaller circuit can be padded to the excluded size.

## Reproduction

Run `.venv/bin/python util/b2_lower_bounds.py`. CaDiCaL must be available
at the path configured in `exact.py`, or supplied with `--solver`.
The command exports the five CNFs, generates any missing text LRAT
proofs, trims unused derivations, and checks every retained addition
with the separate, solver-free [check_lrat.py](check_lrat.py).
The checker supports only positive-hint unit-propagation steps;
unsupported RAT steps are rejected. A verified empty clause is required.
Certificates are cached in ignored `work/b2_lower_bounds/` because the
larger proof is sizeable; they can be regenerated with `--regenerate`.

The same command exhaustively checks the first-gate classification for
small value vectors, checks the padding identities, compares the bounds
with all stored relevant B2 circuits, and follows restriction paths with
exact BDD verification at every step. It also checks all interior
thresholds and exact weights at small n using generated circuits.
The report [data/b2_lower_bounds.json](data/b2_lower_bounds.json) records
the source, CNF and certificate hashes and verification counts.

The universal claims use the elimination proofs above. Finite circuit
checks alone would not prove them, and a synthesis timeout supplies no
lower bound.
