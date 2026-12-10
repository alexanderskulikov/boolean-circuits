# Stronger constant terms in B2 lower bounds

NOT gates and constants are free. All bounds below concern unrestricted
circuits over the complete binary basis, including XOR. They improve the
repository's previous table; literature novelty is not asserted. **The
leading coefficients remain unchanged.**

Write T(n,k)=[|x| >= k] and E(n,k)=[|x| = k]. The deductions are:

* SORT: at least 3n-2 gates for n>=4 (and exactly 6 for n=3).
* Every interior threshold T(n,k), 2<=k<=n-1: at least 2n-1 for n>=4,
  and at least **2n** for n>=6 and for n=5, k in {2,4}
  (T(5,3) = MAJ on five inputs costs 9). This uses the new SAT terminal
  C(T(5,2)) = 10 below.
* AOX (AND, OR, XOR together): at least 2n-1 for n>=2.
* Every interior exact weight E(n,k), 1<=k<=n-1: at least 2n-1 for n>=5.
  For n=4 the bounds are 7, 6, 7 for k=1,2,3 respectively;
  for n=3 the two interior exact weights cost 4.

In particular, the B2 rows for EXACT2 and EXACT3 can use 2n-1 in their
indicated domains (EXACT2 needs n>=5, with its smaller cases stated
separately), and the rows for THR2, THR3 and THR4 can use 2n for
n>=5, n>=6 and n>=5 respectively.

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

Better, finish at T(5,2) or at its dual T(5,4), both of complexity 10
(next section), whenever 5<=n and k is not the middle threshold of five:

* If k<=n-3, fix k-2 inputs to 1 and then n-k-3 inputs to 0,
  finishing at T(5,2).
* If k>=4, fix k-4 inputs to 1 and then n-k-1 inputs to 0,
  finishing at T(5,4).

For n>=6 every interior k satisfies one of the two conditions. Fixing
the ones first and the zeros second keeps every intermediate threshold
interior, so each of the n-5 steps deletes at least two gates and

$$C_{B_2}(T(n,k))\ge 2(n-5)+10=2n\qquad(n\ge6,\ 2\le k\le n-1),$$

and also for n=5, k in {2,4}. Only T(5,3), majority of five, costs 9.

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

## THR2 on five inputs costs 10

Suppose a B2 circuit with at most 9 gates computes T(5,2); take a minimal
one, of size s<=9. It has no degenerate gate and every gate is used.
Fixing any input x to 0 makes all successors of x unary or constant;
removing them leaves a circuit for T(4,2), which needs 7 gates. Hence:

1. s=9, by the two-deletion lemma (s-2>=7).
2. Every input has fanout at most 2 (otherwise s-3>=7).
3. If x has fanout 2, with successors g and h, then neither becomes
   constant under x=0. Say g did. If g had a successor other than h,
   that successor would also degenerate, deleting three gates. Otherwise
   g's only successor is h=h(x,g), and then h(0,const) is constant too.
   It is not the output, since T(4,2) is not constant, so a successor of h
   degenerates as well: again three deleted gates.

In the normalized encoding (zero-preserving gates, free NOTs pushed to
gate tables and outputs) condition 3 says f(0,1)=1 when x is the first
input of the gate and f(1,0)=1 when it is the second; constancy under a
restriction is unchanged by complementing the other input or the output.

By symmetry the first gate is on x_1,x_2 and x_1 has fanout 2 (if only x_2
has, swap them; the greedy lexicographic topological order still starts
with this gate). [b2_thr2_terminal.py](b2_thr2_terminal.py) adds
conditions 2 and 3 for every input to the default encoding below,
and splits on the second successor of x_1: the gates 3,...,9 give seven
cases, and when it is gate 2 the case is split further by that gate's
pair (x_1,v) and truth table, 35 cases. Kissat 4.0.4 reports all 42
cubes UNSAT (the slowest, gate 2, in about half an hour on one core) and
CaDiCaL 1.9.5 (python-sat) confirms. So T(5,2) needs 10 gates, matching
the stored 10-gate circuit. By duality T(5,4) also costs 10.

A positive control checks that the added constraints are satisfiable and
decode correctly on T(4,2) with 7 gates. These runs have no proof
certificate yet; with a CaDiCaL binary, `--solver path/to/cadical`
writes LRAT proofs and checks them with check_lrat.py.

## AOX: one more gate from a constant extreme output

Let n>=3 and let C be a minimal B2 circuit for AOX = (AND, OR, XOR) of
x_1,...,x_n. Every output depends on all inputs, so it is neither an
input nor a gate with two variable inputs. AND and OR are different gates,
being neither equal nor complementary.

Take a gate g with two variable inputs x and y. They cannot both have
fanout 1: with the other inputs set to 1, the pair weights 0, 1, 2 give
three different output vectors, while g carries one bit. Say x has
fanout at least two, with successors g and h != g.

If the AND output is not h, fix x=0; otherwise fix x=1, and then the OR
output is not h. The gates g and h become unary or constant and are
removed. The chosen extreme output (AND for x=0, OR for x=1) is now
identically constant and is removed as well; it is neither g nor h.
Thus three distinct gates disappear, and the rest computes (OR, XOR) or
(AND, NOT XOR) on n-1>=2 inputs, which needs 2(n-1)-2 gates by the
(AND, XOR) / (OR, XOR) gate-elimination bound in the README. Hence

$$C_{B_2}(\mathrm{AOX}_n)\ge 3+2(n-1)-2=2n-1\qquad(n\ge2),$$

where n=2 holds because AOX of two inputs costs 3. It is tight for n=2
and one below the optimal sizes 6 and 8 for n=3,4. Constants alone
cannot give much more: only one extreme output can be killed, and
(OR, XOR) costs exactly 2m-2 (two chains). Reaching the conjectured
2.5n needs a different restriction, such as identifying inputs.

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
