# Carry-only MDFA offsets for majority over B2

For every n>=2, the construction below proves

$$
C_{B2}(\mathrm{MAJ}_n)
\le4n+\lfloor n/2\rfloor-5p-3v+1,
\qquad p=\mathrm{popcount}(n),\quad v=\nu_2(n).
$$

Its minimum with the earlier [partial-output MDFA bound](mdfa_bounds.md)
is valid for every n>=2, taking the one-gate AND at n=2:

$$
C_{B2}(\mathrm{MAJ}_n)\le4n+\lfloor n/2\rfloor
 -\max\{m+2p+2z+e+1,\ 5p+3v-1\}.
$$

Here m=ceil(log2(n+1)), z=nu2(floor(n/2)+1), and e indicates that n
starts with binary digits 10. Neither branch dominates the other for
every n. For n=2^q, q>=2 and m=q+1, the new branch is
4.5n-3m-1, versus 4.5n-m-4 before: it saves 2m-3 gates in the general
bound. The leading coefficient remains 4.5. This is a deduction from
known MDFA blocks, with an explicit two-gate offset terminal; literature
novelty is not established.

## The offset and a useful two-gate terminal

To compute [sum>=K], put D=2^m-K and keep only the carry at bit m
of sum+D. A token (xy,x) represents x+(x XOR xy), between 0 and 2.
Use the known MDFA from [mdfa_bounds.py](mdfa_bounds.py).

An extra constant 1 and a remaining ordinary bit z can be handled without
forming another prepared pair. From one token and z, compute

$$
u=xy\lor(x\mathbin{\mathrm{xor}}z)
$$

in two gates and emit the token (u,x). It represents

$$
\left\lfloor\frac{x+(x\mathbin{\mathrm{xor}}xy)+z+1}{2}\right\rfloor.
$$

Indeed u is the predicate that the three underlying ordinary bits are
not all equal. If all are zero the new token represents 0; if all are
one it represents 2; otherwise u=1 and its represented value is 1,
regardless of x. This covers all eight input codes.

With no token remaining, floor((z+1)/2)=z needs no gate. With no ordinary
bit initially present, the offset bit itself is the running MDFA input,
which is a constant 0 or 1. In that case the first MDFA costs six gates.
A final single token and constant 0 has carry x AND NOT xy, and a final
single token and constant 1 has carry x OR xy; both cost one gate.

## Integer recurrence valid for every threshold

At a column keep P pair tokens and b ordinary bits, b in {0,1}. Let
h=2P+b. Initially P=floor(n/2), b=n mod 2; preparation costs floor(n/2).
Let d be the current bit of D.

If b=0, start MDFA with the constant d. If b=1,d=0, start it with the
ordinary bit. Reduce pairs two at a time; each MDFA sends one token to
the next column and leaves the running parity here. A final token is
handled by the carry-only Stockmeyer block. If b=d=1, instead defer the
constant until the end: use the two-gate terminal above for a remaining
token, or pass the running parity directly when there is no token left.
Every low parity output that is not needed as a carry is discarded.

The successor shape is exactly h'=floor((h+d)/2). There are always
floor(h'/2) tokens and h' mod 2 ordinary bits. The two-gate terminal
creates one whole token, so no additional token preparation is needed.
Weighted arithmetic is preserved in each case.

For h>=2 the column cost is at most

$$
g(h,d)=2h-3+
\begin{cases}
 1,&d=1,\ h\equiv1\pmod4,\\
-1,&d=1,\ h\equiv3\pmod4,\\
 0,&\text{otherwise}.
\end{cases}
$$

For h<=1 the cost is zero. To check the accounting, write h=2P+b.
When b=0, or b=1,d=0, the cost is respectively 4P-3 or 4P-1:
the last parity gate is omitted, and the first MDFA saves two gates
exactly when its running input is constant. These formulas also cover
P=1 via the one- or three-gate carry-only Stockmeyer block.
When b=d=1 and P is even, all P/2 MDFAs cost eight and their last
parity is retained as a carry, giving 4P gates. When P is odd, there
are (P-1)/2 MDFAs and the two-gate terminal, giving 4P-2.

Thus, for all n and 1<=K<=n, an explicit integer bound is

$$
B(n,K)=\lfloor n/2\rfloor+\sum_{j=0}^{m-1}g(h_j,d_j),\qquad
h_0=n,\quad h_{j+1}=\lfloor(h_j+d_j)/2\rfloor.
$$

The final shape is h_m=1 since 2^m<=n+D<2^{m+1}. Its single wire
is the desired threshold. This proves a circuit family for every n,K,
independently of any finite checking range.

## Closed majority formula

Put r=floor(n/2), K=r+1, D=2^m-1-r. For every j, the low j bits of
D are the complement of the low j bits of r. Consequently

$$
h_j=\begin{cases}
2\lfloor r/2^j\rfloor+1,&n\text{ odd},\\
2\lfloor r/2^j\rfloor+1-[r\bmod2^j=0],&n\text{ even}.
\end{cases}
$$

In both cases h_j>=2 for j<m-1, and h_(m-1)=h_m=1. In the odd case
all these m-1 heights are odd. In the even case their first v heights
are even and all the rest are odd, where v=nu2(n).
Whenever a height is odd, it is 2floor(r/2^j)+1, while
d_j=1-bit_j(r). Therefore odd h_j with d_j=1 always satisfies
h_j=1 modulo 4.

Let O count odd h_j, j<m-1, and let U count the odd h_j with d_j=1.
The preceding identities give

$$
O=m-1-v,\qquad U=m-p-v
$$

in both cases (v=0 when n is odd). For even n, r has one 1 bit at
position v-1 and v-1 trailing zero bits; hence among positions v through
m-2 there are p-1 ones, proving the expression for U.

The column cost can be written, using h'=floor((h+d)/2), as
4(h-h')-3, minus 2 for an odd h with d=0, plus 3 for an odd h with
d=1 in this majority construction. Summing and telescoping gives

$$
\begin{aligned}
B(n,K)
&=\lfloor n/2\rfloor+4(n-1)-3(m-1)-2O+5U\\
&=4n+\lfloor n/2\rfloor-5p-3v+1.
\end{aligned}
$$

This symbolic argument proves the closed formula for every n>=2.

## Reproduction

`mdfa_offset.py` generates the circuits without consulting the database.
Run `.venv/bin/python util/mdfa_offset.py --install` to check the family,
write `data/mdfa_offset.json` and install any strict finite improvements
after exact BDD verification. The report distinguishes full BDD checks
through 160 inputs from sampled larger checks. `test_mdfa_offset.py`
also checks every threshold through n=20, the two-gate terminal on every
code, actual majorities through 64, and the integer recurrence against
the closed expression through n=100000. These finite checks exercise
the implementation; the identities above establish the uniform bounds.
