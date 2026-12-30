# Redundant three-wire arithmetic tokens

This campaign keeps three physical wires for a count in 0,...,3.
In particular three raw bits are a token of preparation cost zero;
their eight codes represent values with multiplicities 1,3,3,1.
Unlike a two-wire representation, this retains redundancy in the carries.
No improved leading coefficient has been found by this module yet.
Nonlinear encodings and closed subsets of codes are developed in
[encoded_wide_reversible.md](encoded_wide_reversible.md).
The implementation also supports larger fixed-width count tokens;
[encoded_raw_columns.md](encoded_raw_columns.md) gives the four-bit campaign.

Let E be any checked three-wire encoding of 0,...,3. A preparation from
three raw bits costs a. A macro with seven inputs and four outputs costs t
and satisfies, for every code u,v and ordinary bit z,

$$z+V_E(u)+V_E(v)=p+2V_E(w).$$

Then the same column construction as in encoded_adders.md gives

$$C(\mathrm{SUM}_n)\le(a+t)n/3+O(\log n)$$

for every n. Prepare floor(n/3) tokens and retain at most two raw bits.
In a column combine pairs of tokens while threading the ordinary low
bit through their macros. Retain the last low bit as the sum output.
Decode a leftover token into the three unary threshold bits of its value;
this uses a constant number of gates, since E is fixed. Ordinary full
and half adders handle the bounded remaining ordinary bits and carries.
The successor has at most half as many tokens. The total number of
macro copies is at most n/3 and the exceptional work costs O(log n).
The local identities preserve the nonnegative weighted sum, so after
bit_length(n) columns every omitted higher value is identically zero.
This proves the claim uniformly, without fitting a list of circuit sizes.

The initial campaign uses the seven permutation classes of invertible
linear transforms of three raw bits. Breadth-first enumeration of the
168 ordered CNOT transforms supplies explicit preparation circuits.
Their B2 costs are 0,1,2,2,2,2,3; U2 preparations expand XOR gates and
are checked independently. The enumeration is a selected family of
representations, not an exhaustion of possible three-wire encodings.
The fallback decodes both tokens, applies three full adders and encodes
their three carry bits. It is checked on all 128 macro input assignments.

Targets use t+a<=13 in B2 and <=20 in U2. If achieved, these would give
13/3 and 20/3 respectively, below 4.5 and 7. These are conditional targets,
not established bounds. An actual positive witness is checked on all
codes, then complete SUM circuits at n=1,...,31 and 40,63,64,127 are checked
by exact compositional certificates before a certificate is written under
found/. Every n<=18 additionally has full BDD equivalence verification;
the complete circuit has an exact composition certificate at every size.

## Exact verification without large intermediate BDDs

Redundant carry wires can have very large individual BDDs, even when their
total value is a small counter. The full-function checker `verify_trace`
instead verifies every actual small gate cone at its stated input boundary,
exhausting every local assignment (at most128 for three-wire macros,
512 for four-wire macros). It does not merely
recheck the library macro or sample the complete circuit.

The recorded identities replace three raw bits by a token, combine two
tokens and a low bit, decode a token, or apply an ordinary full/half adder.
A multiset records each current ordinary literal or token, with its integer
weight. Every replacement must consume available terms and produce the
stated terms. Constants of value zero are free. The local cone checker
respects shared and complemented boundary literals and rejects any cone
which refers to an unstated primary input.

At the end remove the m output bits with weights 1,2,...,2^(m-1).
Every remaining coefficient must be a nonnegative multiple of 2^m.
All atom values are nonnegative, so the verified identities establish
sum(inputs)=word(outputs)+2^m R with R>=0. Since sum(inputs)<=n<2^m,
necessarily R=0. Thus the outputs satisfy the complete SUM specification
on every input. This is an exact compositional proof, not a sampled test.

Saved `.proof.json` files contain the actual unpruned circuit and trace.
`encoded_wide.py --verify-proof FILE` independently replays the proof;
its cleaned circuit is the circuit exported as BENCH. Tests replay a saved
certificate and require rejection after an output is corrupted. Complete
families through 127 are checked for all seven representations and both
bases; for these initial linear representations, tests additionally check
through31 by full BDD equivalence. General nonlinear positive workers use
BDD only through18 to bound intermediate BDD size; the exact composition
proof still checks the complete circuit at every generated size.

The queue uses kind=sum_opt with wide_tokens=true, avoiding confusion
with the separate two-wire encoded_layer graph. Positive status is
wide_verified, with solver_status=sat. The worker dispatches on the
explicit flag before ordinary sum optimization. UNKNOWN is not UNSAT.
No canonical database circuit is installed by this search module.

## Larger fixed-width tokens

For a fixed encoding of0,...,q on w wires, prepare a token from q raw
inputs. A macro with1+2w inputs and1+w outputs still satisfies
`z+V(A)+V(B)=p+2V(C)`, since floor((2q+1)/2)=q. The same generator and
exact composition verifier support these dimensions. A leftover token
is decoded into its q unary threshold bits. At most q ordinary carries
enter the next column, so the exceptional terminal work remains bounded
per column for fixed q. Preparing floor(n/q) tokens and using at most
that many macros proves coefficient(a+t)/q for every n.

Four raw bits have preparation cost zero and a checked28-gate U2 macro
from four full adders. A27-gate witness would give27/4. The implemented
larger-token campaign searches such a witness; it has not been achieved.
