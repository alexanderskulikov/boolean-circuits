# Explicit popcount savings in the known MDFA construction

This tightens the repository's displayed B2 upper bounds using the known
MDFA and Stockmeyer blocks. Their leading coefficient stays 4.5. Literature
novelty is not claimed. The formulas below follow from the column counts
for every n; checking a finite list of circuits is only a software check.

Put m=ceil(log2(n+1))=bit_length(n), p=popcount(n). For n>=2, let e be 1
if the first two binary digits of n are 10, and 0 otherwise. Then

$$
C_{B2}(\mathrm{SUM}_n)
\le 4n+\lfloor n/2\rfloor-2m-2p-e.
$$

For majority put z=nu2(floor(n/2)+1). For every n>=3,

$$
C_{B2}(\mathrm{MAJ}_n)
\le4n+\lfloor n/2\rfloor-m-2p-2z-e-1.
$$

At n=2 majority is AND and costs one gate. Relative to the previously
displayed 4.5n-2m and 4.5n-m-z-1, the new bounds save respectively
2p+e+(n mod 2)/2 and 2p+z+e+(n mod 2)/2. No claim is made that these
families dominate all the better isolated circuits in our database.

## The token and two known blocks

A pair token has wires (x XOR y, x), representing the integer x+y.
Preparing a token from two ordinary bits costs one XOR gate. A modified
double full adder (MDFA) consumes one ordinary bit and two such tokens;
it emits one ordinary parity bit and one token of weight two, in 8 B2
gates. It satisfies

$$
z+(x_1+y_1)+(x_2+y_2)=P+2(U+V).
$$

With z=0 its first and third XORs simplify, leaving at most 6 gates.
The parity output is one final XOR that is not used by either token wire.
The Stockmeyer block consumes z and one token, giving the ordinary binary
sum in four gates:

$$
L=z\mathbin{\mathrm{xor}}(x\mathbin{\mathrm{xor}}y),\qquad
H=(x\land\neg(x\mathbin{\mathrm{xor}}y))
 \lor(z\land(x\mathbin{\mathrm{xor}}y)).
$$

With z=0 this only needs one gate for H; L is an existing token wire.
The general block's L gate is not used in H. `test_mdfa_bounds.py`
checks both blocks against their full arithmetic relations on every code.

## Exact integer column accounting

Initially prepare P0=floor(n/2) tokens and retain n mod 2 ordinary bits.
At column j there are

$$
P_j=\lfloor n/2^{j+1}\rfloor\quad\hbox{tokens},\qquad
b_j=\text{bit }j\text{ of }n\quad\hbox{ordinary bits}.
$$

Repeatedly consume two tokens and a running ordinary bit with MDFA,
starting at zero when b_j=0. Send each output token to column j+1.
If one token remains, finish the column with Stockmeyer; its ordinary
carry goes to column j+1. Thus the next token count is floor(P_j/2)
and the next ordinary-bit count is P_j mod 2, proving the invariant.
The arithmetic identities preserve the weighted sum.

For P_j>=2 there are floor(P_j/2) MDFA blocks, and one Stockmeyer block
exactly when P_j is odd. Starting with zero saves two gates on the first
MDFA. The resulting column cost is 4P_j-2(1-b_j).
For P_j=1 and b_j=1 the same formula gives the four-gate Stockmeyer block.
For P_j=1 and b_j=0, Stockmeyer costs one rather than two: save one more
gate. There is exactly one column with P_j=1, and its b_j is the second
highest bit of n. This last saving is exactly e.

There are m-1 columns with P_j>0. Their b_j=0 count is m-p, and
sum_j P_j=n-p, by summing the binary digits of n. Adding preparation gives

$$
\lfloor n/2\rfloor+4(n-p)-2(m-p)-e
=4n+\lfloor n/2\rfloor-2m-2p-e.
$$

The final column has no tokens and simply emits its ordinary bit.
This defines a complete SUM circuit for every n, with all rounding included.

## Dropping low outputs and comparing for majority

Suppose only sum bits d through m-1 are needed. In each discarded column
the last MDFA parity output, or Stockmeyer L output, is unused and removes
one gate. The only exception is the P_j=1,b_j=0 column: its L output was
already an existing wire. It lies at j=m-2, so the exception is encountered
exactly when e=1 and d=m-1. Thus the retained word costs at most

$$
S(n)-d+[e=1\text{ and }d=m-1],
\quad S(n)=4n+\lfloor n/2\rfloor-2m-2p-e.
$$

Majority compares the sum with K=floor(n/2)+1. Its z trailing zero bits
are irrelevant; comparing the remaining word costs m-z-1 AND/OR gates.
For n>=3, e=1 implies K>2^{m-2} and K<2^{m-1}, so z cannot be m-1.
Indeed n<3*2^{m-2} gives K<=3*2^{m-3}<2^{m-1} for m>=3;
the only smaller case with e=1 is n=2, handled separately.
There is therefore no exceptional lost saving for these majorities.
Substituting d=z proves the displayed majority bound.

For n=2^m-1 these give SUM <=(9n-8m-1)/2 and
MAJ <=(9n-10m+1)/2. Both are uniform families, not assertions of optimality.

## Reproduction

Run `.venv/bin/python util/mdfa_bounds.py`; `--install` saves strict finite
improvements only after exact BDD verification. The report in
`util/data/mdfa_bounds.json` distinguishes exact BDD checks through n=160
from sampled checks at larger sizes. The tests verify every retained word
at every drop position through 64 inputs, and independently compare the
integer column recurrence with the closed formula through 100000.
