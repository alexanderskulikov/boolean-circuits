# Refined carry terminals for majority over B2

For every n>=2, let m=ceil(log2(n+1)), p=popcount(n), v=nu2(n),
I=[p=1], and e indicate that the first two binary digits of n are 10.
The following explicit circuit family proves

$$
C_{B2}(\mathrm{MAJ}_n)
\le 4n+\lfloor n/2\rfloor-2m-3p-v+1+I-2e.
$$

In particular, for every n>=3,

$$
C_{B2}(\mathrm{MAJ}_n)
\le \lfloor9n/2\rfloor-2m-5.
$$

At n=2 the circuit is the one-gate AND. Thus the former finite-range
observation 4.5n-2m-4 is now a proved upper bound for every n>=2;
the displayed bound improves it for every n>=3. For n=2^q, q>=1,
the more precise bound is 4.5n-3m-2. The leading coefficient remains
4.5. These deductions use known MDFA/Stockmeyer blocks and small carry
terminals; literature novelty is not established.

## A six-gate carry terminal

Use the token encoding (p,x) with represented value
V(p,x)=x+(x XOR p). Each of the four wire codes is allowed.
The known four-gate Stockmeyer block takes an ordinary bit z and
one token A and returns t,c satisfying

$$
V(A)+z=t+2c.
$$

The two-gate terminal from [mdfa_offset.md](mdfa_offset.md) takes a
token B and t and returns a token T with

$$
V(T)=\lfloor(V(B)+t+1)/2\rfloor.
$$

Together, in six gates, these return a token T and an ordinary bit c
such that

$$
V(T)+c=\lfloor(V(A)+V(B)+z+1)/2\rfloor.
$$

In a column containing an ordinary bit and an even positive number of
tokens, defer the constant offset bit 1 until the final two tokens.
Process all preceding tokens by MDFA as before, then use this terminal.
The successor has exactly the same shape as with an eight-gate MDFA,
and the represented carry is the same. This saves two gates whenever
the column height h is 1 modulo 4, h>=5, and its offset bit d is 1.

More explicitly, with P tokens and b ordinary bits, h=2P+b. In this
case b=d=1 and P is even. The (P-2)/2 ordinary MDFAs cost 4P-8,
and the terminal costs 6, for a total of 4P-2 instead of 4P.
All other column rules are those of [mdfa_offset.md](mdfa_offset.md).
The successor height remains h'=floor((h+d)/2), and the column cost is

$$
g_{new}(h,d)=g_{old}(h,d)-2[d=1,\ h\ge5,\ h\equiv1\pmod4].
$$

The arithmetic identities prove correctness independently of input size.

## A five-gate last threshold

On two tokens A=(p,x), B=(q,y), compute [V(A)+V(B)>=3] by

$$
t=p\mathbin{\mathrm{xor}}y,\qquad
u=\neg q\land\neg t,\qquad
f=\neg(p\mathbin{\mathrm{xor}}u)\land(x\lor u).
$$

This uses two XOR and three AND/OR gates. For (p,q) equal to
(0,0), (0,1), (1,0), (1,1), both the formula and the desired predicate
reduce respectively to x AND y, x, y, 0. This checks every token code.

If the last three offset bits are 101 and the current shape consists
of two tokens, the remaining task is precisely
[V(A)+V(B)+5>=8]. The five-gate predicate replaces the former six-gate
suffix. The generator recognizes this suffix for arbitrary thresholds.

## Counting the savings for every majority

Take K=floor(n/2)+1 and offset D=2^m-K. The bitwise height analysis
in [mdfa_offset.md](mdfa_offset.md) proves, for j<m-1:

* h_j>=2, and h_(m-1)=1;
* the first v heights are even, equal to n/2^j, and all later heights
  are odd;
* whenever h_j is odd and d_j=1, it is 1 modulo 4;
* the number of these latter columns is U=m-p-v.

Thus all U columns qualify for the six-gate terminal, saving 2U gates
from the previous proved bound 4n+floor(n/2)-5p-3v+1. This gives

$$
4n+\lfloor n/2\rfloor-2m-3p-v+1.
$$

An even height 4 occurs only if n=4*2^j, hence only at a power of two.
For every power n>=4 it occurs at j=m-3 with the remaining offset 101.
The five-gate terminal saves one more gate there. At n=2 the one-gate
AND saves one relative to the preceding formula. These are exactly
the cases p=1. Before the seven-gate refinement below, this gives
4n+floor(n/2)-2m-3p-v+1-I for all n>=2.

## A seven-gate last threshold and its binary condition

For two tokens A=(p,x), B=(q,y) and an ordinary bit z, compute
[V(A)+V(B)+z>=3] by

$$
t=p\mathbin{\mathrm{xor}}z,\quad
L=p\lor(x\mathbin{\mathrm{xor}}z),\quad
R=q\lor(y\mathbin{\mathrm{xor}}t),\quad
f=t\mathbin{\mathrm{xor}}(L\land R).
$$

This has four XOR and three AND/OR gates. For (p,q)=00,01,10,11,
the desired predicate and this formula both reduce to
majority(x,y,z), x, y, z. In the first case, conditioning on z=0 or 1
reduces the formula respectively to x AND y or x OR y. This proves it
on all 32 input codes. SAT found the circuit; these identities give an
independent verification. No optimality claim is needed.

For a suffix of height 5 with remaining offset 101, this seven-gate
predicate replaces nine gates, saving two. In the majority construction
this suffix occurs exactly when e=1 and I=0. Indeed its level must be
j=m-3. Write r=floor(n/2). The offset identity gives
D>>j=7-floor(r/2^j), so D>>j=5 precisely when the leading bits of n
are 10. The height formula then gives h_j=5 except at the even aligned
case n=2^(m-1), where h_j=4 instead. For n=2, e-I=0 and the direct
one-gate base applies. Thus the new savings are 2(e-I), and the bound is

$$
4n+\lfloor n/2\rfloor-2m-3p-v+1-I-2(e-I)
=4n+\lfloor n/2\rfloor-2m-3p-v+1+I-2e.
$$

For the coarser bound, if p>=2 then 3p+v-1-I+2e>=5. If p=1 and n>=3,
then n>=4, v=m-1 and m>=3; the precise bound is
floor(9n/2)-3m-2 <=floor(9n/2)-2m-5. This proves the consequence
for every n>=3, without an extrapolation from stored circuits.

## Reproduction

`mdfa_terminals.py` generates every threshold by the integer column
recurrence and exposes the closed majority bound. Run
`.venv/bin/python util/mdfa_terminals.py --install` to write the report
[data/mdfa_terminals.json](data/mdfa_terminals.json), check every majority
from 2 through 160 by full BDD verification, sample larger sizes and
install any strict database improvements only after the full check.
The report records the source hashes of the generator and its MDFA
dependencies, and distinguishes sampled checks from full verification.

`test_mdfa_terminals.py` independently checks all 32 input codes of the
six-gate relation, all 16 codes of the five-gate predicate, every threshold
through n=20, all 32 codes of the seven-gate predicate, actual majority
circuits through n=80, and the recurrence,
closed expression and coarse consequence through n=100000. The finite
checks exercise the implementation; the arithmetic and counting argument
above establishes the statements for every n.
