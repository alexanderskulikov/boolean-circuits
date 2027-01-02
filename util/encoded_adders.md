# Encoded double adders: a conditional SUM construction

No improved linear coefficient has yet been obtained by this search.
This document states the exact macro specification and its all-n
consequence, so an isolated SAT result can be evaluated correctly.

A pair token has two wires and represents an integer 0,1,2. An encoding
E assigns each two-bit code to one of these values or to unused. Several
codes can represent the same value. Every value must be represented.
There are nine encodings up to complementing and permuting wires.

A preparation circuit on two raw bits a,b outputs any valid E-code of a+b.
Let its cost be a_E. The sought macro takes an ordinary bit z and two
E-tokens of values u,v, and returns an ordinary bit p and an E-token w:

$$
z+u+v=p+2w.
$$

Thus p is the parity and w is floor((z+u+v)/2). All input codes of E are
specified; any output code of w is allowed. In particular, ordinary
unencoded carry bits use E=(0,1,1,2), and their preparation costs zero.
This relational specification is weaker than a full binary SUM5.

If the macro has cost t_E, it gives

$$
C(\mathrm{SUM}_n)\le\frac{a_E+t_E}{2}n+O(\log n)
$$

for every n. A raw-pair macro of size 13 in U2 would therefore improve
the repository's leading coefficient 7 to 6.5. This is a target, not a
claim that such a macro exists.

## The construction and amortization

Prepare floor(n/2) E-tokens on the bottom weight column; retain one
ordinary input if n is odd. At each column keep one running ordinary bit
(zero if absent). Repeatedly consume two tokens and this running bit with
the macro. Retain its ordinary output as the new running bit and put its
encoded token on the next weight column.

If one token remains in the column, decode its value into binary bits
L=[value=1] and H=[value=2]. The column output is running XOR L and the
ordinary carry is H OR (running AND L). This needs a constant number of
gates for any fixed two-wire encoding, in either basis. If no token
remains, output the running bit directly. There is at most one ordinary
carry and one terminal decoding per column.

Each macro consumes two pair tokens and creates one, so the total number
of macro applications is at most floor(n/2). Preparation has the same
upper count. Terminal operations occur in O(log n) columns: if a column
has P pair tokens and at most one ordinary bit, the next column has total
maximum represented value P, at most half the preceding maximum 2P+1.
The arithmetic identity preserves the weighted sum at every operation.
This proves the claimed all-n family and cost; it does not depend on a
finite observed list of sizes.

For raw pairs, two ordinary full adders give t_E=10 over B2 and 14 over
U2. These supply positive controls for the family generator. The search
uses the strict improvement targets a_E+t_E<9 (B2) and <14 (U2).
For each encoding preparation is found separately, fully checked, and
serialized into the task. Its gate count is an achieved upper bound;
no optimality claim about preparation is necessary.

## Changing codes between weight columns

The representation need not be the same in successive columns. A macro
from E to F still satisfies z+u+v=p+2w, but its output token uses F.
All tokens in each column share one representation; decode a leftover
token using that column's input representation. The same terminal argument
then proves the construction for every n.

If the preparation uses E0 and costs a, and the column macros cost
t0,t1,..., the number of tokens entering column j is at most
n/(q*2^j). Thus the leading coefficient is at most

$$
\frac{1}{q}\left(a+\sum_{j\ge0}\frac{t_j}{2^{j+1}}\right).
$$

Terminal circuits still contribute O(log n) gates. The factor 1/2 comes
from consuming two tokens for each macro. This is a discounted path
problem rather than a minimum-mean-cycle problem. For an alternating
cycle E->F of cost t and F->E of cost u, its discounted value starting
at E is (2t+u)/3. A finite prefix followed by an ordinary self loop has
an exact rational value by repeatedly applying V(E)=(t+V(F))/2.

`encoded_layers.py` searches cross-representation macros and checks
discounted paths against explicit verified self-loop fallbacks. The finite
path search first gives a prefix ending in such a self loop. Repeated
states along that path also give explicit periodic continuations; their
geometric series is evaluated exactly. Truncation can only miss an
improvement. Any qualifying prefix and cycle are composed into complete
SUM circuits and checked by exact BDD equivalence before it is saved.
Baseline controls include the known 8-gate MDFA in B2, with one gate of
preparation, and the 14-gate raw-pair double adder in U2. No better leading
coefficient has yet been obtained; these are additional synthesis targets.

To reproduce the cross-code target list from the prepared encodings in a
run, use `encoded_layers.py --run RUN --tasks-out tasks.json`, then submit
it with `uniform_research.py enqueue --run RUN --tasks tasks.json`.
Run `encoded_layers.py --run RUN` to recheck the discounted certificates.
With `--adaptive --tasks-out tasks.json`, checked cheap return edges update
the budgets of cross-code bridges. A known tail of discounted value V at
F justifies looking for an E->F macro of size strictly below
2(q*baseline-a_E)-V, even when that target exceeds the original target
for a self loop. The raw-pair source is symmetric in all five ordinary
input bits, so its first gate may be fixed to the first two bits.

The adaptive generator also propagates relevance through checked prefixes.
Initially R_E=q*baseline-a_E. A checked E->F edge of cost t transfers the
limit to 2R_E-t at F. After finitely many rounds each retained maximum has
an explicit starting encoding and prefix certificate. A new E->F edge is
relevant when t<2R_E-V_F for the certified tail value V_F. This includes
internal states whose own preparation is expensive. Limits and discounted
values use exact rational arithmetic; finite propagation makes no claim
of convergence or global optimality. Candidate costs are also capped below
an already checked witness for the same edge.

The initial graph includes explicit bridges obtained by recoding each
input token around a known self macro and recoding its output. Every
recoding gate is charged. All mappings of valid source codes to valid
target aliases are enumerated, with unused codes treated as don't-cares.
For U2 both three-AND realizations of XOR are tried to share a minterm with
another output; raw-to-binary preparation thus retains its three-gate
half-adder cost. Every bridge is checked on all valid input codes before
its cost contributes to a tail or a prefix limit.

For example, the run has verified an 8-gate U2 return from encoding
(0,2,unused,1) to raw pairs. A raw-to-encoded bridge of size 17 is known
by composition and gives coefficient 7. Finding one of size 16 would
give a cycle value (2*16+8)/3 and hence SUM coefficient 20/3. The 16-gate
bridge is a synthesis target, not an achieved bound. The three-code binary
token (0,1,2,unused) has a checked two-edge return of costs 11 and 8 via
the preceding encoding. A 16-gate raw-to-binary bridge would give cycle
coefficient (4*16+2*11+8)/(7*2)=47/7. This is also a target only.
Restricted UNSAT and timeouts must retain their original scope.

The checked 17/11/8-gate witnesses and their preparation circuits are
preserved in [data/encoded_layer_blocks.json](data/encoded_layer_blocks.json).
`test_encoded_layers.py` rechecks every valid code and their discounted
baseline, so those small witnesses do not depend on retaining a run folder.

`encoded_adders.py` performs relational synthesis and validates every
valid input code. Qualifying macros are composed into complete SUM
circuits, checked by exact BDD equivalence and saved with a certificate.
`test_encoded_adders.py` independently exercises raw-pair macros and
retained arithmetic through 127 inputs in both bases. Restricted UNSAT
results only exclude these specified macros at the tested sizes.

## Encoded triples

The same method works with tokens representing values 0,...,q, provided
their codes fit on a fixed number of wires. Prepare floor(n/q) tokens from
groups of q inputs and retain the remainder as ordinary bits. A macro
still obeys z+u+v=p+2w, because floor((2q+1)/2)=q. If its size is t and
preparation costs a, the resulting coefficient is (a+t)/q.

For q=3 there are three bijective encodings on two wires, up to wire
complements and permutations. Binary-encoding preparation costs 5 B2 or
7 U2 gates. A binary macro is a two-bit addition with carry-in, normally
two full adders (10 B2 or 14 U2 gates). The U2 target 13 would give
coefficient (7+13)/3=20/3, below 7. The representation (0,2,3,1) uses
parity and [1<=weight<=2], prepared in only four B2 gates; its macro
target is nine gates, which would give coefficient 13/3. These are SAT
targets, not reported achievements.

A checked ten-gate B2 macro for the last representation is now included
in `encoded_layers.fallback_macro`. Write each input token as (a,b),
where b is its parity and its high binary bit is a XOR b. For the other
token use (d,e), and let z be the ordinary input. Compute
t=b XOR e, p=t XOR z, v=t AND (b XOR z), c=b XOR v,
r=(a XOR d) XOR t, and output
(p, r OR (a XOR v), r XOR c).
The low-column full adder gives carry c. Its cancellation
(a XOR b) XOR c = a XOR v allows the high triple to be prepared in the
same representation with sharing. All 32 input codes are checked.
With preparation cost four this gives 14/3, so it does not improve the
4.5 baseline. It is a smaller verified seed for local optimization toward
the still unachieved nine-gate target.

SAT tasks may also fix a short `xor_prefix` of XORs before searching the
remaining gates. Their derived input wires are evaluated on every original
input code; the prefix cost is charged and the composed result is rechecked
against the full macro relation. This is a restricted witness search.
An UNSAT answer with such a prefix does not exclude circuits using other
intermediate functions or a different parity computation.

There is also a nine-gate B2 return from binary triples to (0,2,3,1):
use a five-gate full adder on the low bits and z, then the four-gate
preparation of its carry and the two high bits. Both this return and
the ten-gate self loop, with their preparations, are preserved in
[data/encoded_triple_blocks.json](data/encoded_triple_blocks.json).
A nine-gate forward bridge from (0,2,3,1) to binary would therefore
give coefficient (4+(2*9+9)/3)/3=13/3. That forward bridge has not been
found. Six first-input-pair partitions are being searched. The same
six partitions all returned UNSAT for the nine-gate self loop; those
solver outcomes are also recorded, with their exact local scope.

The generic terminal implementation decodes a leftover token to its q
unary thresholds, whose ordinary sum is exactly its represented value.
It combines these with the at most q ordinary bits in the column by
full/half adders. There are at most 2q terminal wires and hence at most q
ordinary carries to the next column. This maintains the invariant and
costs O(1) gates per column for fixed q. Tokens still only decrease in
number, so there are at most floor(n/q) macros and O(log n) terminals.
The code tests both encoded pairs and encoded triples in both bases,
including all remainder cases. Preparation has a verified explicit
fallback; a bounded synthesis timeout never becomes an impossibility
claim or a reason to omit an otherwise valid representation.

## Unequal input encodings

[encoded_mixed.md](encoded_mixed.md) and [encoded_mixed.py](encoded_mixed.py)
extend the first column to two different token encodings A and B. With
preparation costs a,b, mixed macro cost t and a checked output-code tail V,
the proved conditional coefficient is (a+b+t+V)/(2q). The generator uses
zero padding for every n, and positive improvement witnesses are composed
into complete SUM circuits and checked by full BDD equivalence before a
certificate is saved. No stronger coefficient is claimed until such a
qualifying macro is actually found.
