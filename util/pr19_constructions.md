# PR #19: uniform constructions for EXACT3, THR4 and MAJ

Source: https://github.com/alexanderskulikov/boolean-circuits/pull/19
(head 048ca85a282f771053141b32edf98a506a1de943, base a004207d31db607a0eda4fd0005268762c372e14).

B2: every binary gate, free negations. U2: no XOR/XNOR, free negations.
MAJ is strict, [weight > n/2]. The 12 new best BENCH files are stored under `exact3/`.

## Reproduction

    python util/pr19_constructions.py --majority --n-max 80
    python util/pr19_constructions.py --write generated --n-max 63
    python util/pr19_constructions.py --verify-pr exact3 --n-max 3

The script uses only the Python standard library. The BDD evaluator checks
equivalence exactly, not by random simulation. All generated EXACT3, THR4 and MAJ/B2 circuits were checked exactly for
n=4..80. All 24 old/new PR files were checked independently. The 12
new stored files were also checked again after canonical BENCH export.

## The new records

| n | EXACT3/B2 after PR | generated |
|---:|---:|---:|
|20|66|65|
|22|73|72|
|24|81|80|
|26|89|87|
|28|96|95|
|40|141|140|
|48|171|170|
|50|178|177|
|52|186|185|
|54|192|193|
|56|201|200|
|58|208|207|

The deterministic generator matches six of the seven threshold/EXACT3
records in PR #19 and improves the seventh. No global optimum is asserted.

## Gate profiles of all nine B2 records

The pair is (XOR, non-affine binary gates); NOT and BUFF are free.

| function | n | old | PR |
|---|---:|---|---|
| EXACT3 | 16 | 28+23 | 34+16 |
| EXACT3 | 18 | 31+28 | 37+20 |
| EXACT3 | 48 | 106+66 | 122+49 |
| THR4 | 18 | 41+19 | 43+16 |
| THR4 | 22 | 52+23 | 54+20 |
| THR4 | 49 | 125+50 | 127+47 |
| THR4 | 63 | 92+136 | 166+61 |
| MAJ | 20 | 51+20 | 52+18 |
| MAJ | 44 | 130+44 | 132+41 |

These are structural replacements, not isolated single-gate rewrites.

## Encoded carries

A token (p,x) represents V(p,x)=x+(x XOR p). Preparing it from two
bits costs one XOR. The known 8-gate MDFA takes z,A=(p,x),B=(q,y):

    r = z XOR p
    a = p OR (x XOR z)
    u = a XOR r
    f = (y XOR r) AND NOT q
    l = r XOR q
    v = a XOR f

It returns l and token (v,u), preserving
z+V(A)+V(B)=l+2V(v,u). A constant z saves two gates.
The known Stockmeyer block returns l=z XOR p and carry
h=(x AND NOT p) OR (z AND p), costing four gates; only one when z is constant.

In EXACT3 n=18, g21,g26,g16,g39 are complemented token parity
wires; g27,g47,g43,g40 are complemented representatives. The first
column costs 41, and its final parity is g46. The remaining 16 gates
test EXACT1 of the four tokens and AND it with g46.

The PR's 15-gate four-token EXACT1 terminal can also be expressed as:
take complemented codes (a,u),(b,v),(c,w),(d,t). Put
h=b XOR u, j=a AND NOT h,
Q=b XOR NOT((b AND NOT v) OR (a AND h)).
Q is THR2 of the first two tokens (5 gates), and under Q=0, j
indicates their value is zero (one extra gate).
The output is
NOT Q AND NOT(c AND NOT w) AND ((c AND j) XOR (d AND t))
AND NOT(d AND NOT(c XOR j)).
Checked on all 256 independent token codes. It costs 15 gates.
The same cost follows from the more modular construction below.

## Streaming second column: all-n elementary proof

For a running ordinary bit z and P tokens, compute THR2 or EXACT1 of
their represented sum, by running Stockmeyer:
z+V(A)=l+2h. For EXACT1, require NOT h and EXACT1 of the remainder
with running bit l. For THR2, OR h with THR2 of that remainder.
MDFA may be used two tokens at a time; OR of its output pair is one
gate, the flag for a nonzero second-column carry.

For a nonconstant z and P>=1, a last single token costs 3 gates
(THR2 is the Stockmeyer carry; EXACT1 is
(z XOR p) AND NOT(x AND NOT p)). Each preceding token costs 5:
four for Stockmeyer plus one to combine the flag.
Thus cost <=5P-2.
For z=0 and P>=2, open with one-gate Stockmeyer and combine
with the remaining P-1 tokens: <=5P-5.
The direct two-token terminals and four-token PR terminal are also
implemented. The recurrence selects a legal decomposition, not a
heuristic circuit search.

First column: r=floor((n-1)/2) raw pairs and one ordinary bit;
prepare r tokens, then consume them using MDFA and, when needed,
one Stockmeyer. At most 5r gates, emitting floor(r/2) encoded pairs
of carries plus r mod 2 ordinary carries. For EXACT3 and even n, a last
half adder's carry vanishes whenever the final low parity is one:
compute only the XOR with the last input. For THR4 and even n,
compute only its AND. When THR4 and two ordinary carries remain,
pack them into a token using one XOR.

For n>=10 the following explicit upper bounds follow.

| n | EXACT3 | THR4 |
|---|---:|---:|
|4k|15k-10|15k-8|
|4k+1|15k-4|15k-6|
|4k+2|15k-3|15k-1|
|4k+3|15k+4|15k+2|

The gate breakdowns for PR:
EXACT3: 16=36+13+1, 18=41+15+1, 48=116+53+1=170.
THR4: 18=41+18, 22=51+23, 49=119+55, 63=154+73.
The larger-n streaming term has slope 3.75, so use the next
construction asymptotically.

## Improved asymptotic remainder

For a carry token (p,x), let d=x AND NOT p. V(p,x)=p+2d
(where p*d=0). To compute THR4, the carry sum is at least two iff
some d=1 or at least two parity/ordinary wires are 1.
For EXACT3, require the original low parity 1, all d=0,
and EXACT1 of the parity/ordinary wires.

Use the existing repo joint OR/THR2 construction F(m)
(util/uniform_multipartite.md) with
F(m)<=2m+sqrt(2m)+3*2^(-1/3)*m^(1/3)+O(m^(5/18)).
There are P=n/4+O(1) carry tokens and M=P+O(1) parity/ordinary wires.
First column 2.5n+O(1), double flags P, flag aggregation P+O(1),
and F(M) gates suffice. Thus for both functions:
    C_B2 <= 3.5n + sqrt(n/2) + (3/2)n^(1/3) + O(n^(5/18)).
This improves the previous sqrt(n) and 3*2^(-2/3)*n^(1/3) terms.
No novelty relative to all literature is claimed. The standalone
generator implements the elementary streaming bound; the asymptotic
composition uses the repository's existing F family.

## MAJ/B2: open an odd number of tokens

In util/mdfa_terminals.md the carry-only offset construction uses
height h, constant d, floor(h/2) tokens and h mod 2 ordinary wires,
with successor floor((h+d)/2).
For even h>=6, h=2 mod 4, P=h/2 is odd. Start with one-gate
Stockmeyer carrying constant d, emitting ordinary carry and parity
(p XOR d, free). Run the remaining (P-1)/2 MDFAs and discard their
last parity. Cost 1+8*((P-1)/2)-1 = 4P-4 = 2h-4,
one less than previous 2h-3. Shape unchanged. The five- and
seven-gate terminals in the repo are unaffected.

For MAJ, even heights occur at j<nu2(n), and only the last such height
can have h=2 mod 4. It has h>=6 precisely for even n not a power of 2.
Let m=bit_length(n), p=popcount(n), v=nu2(n), e=[binary n starts 10].
The new bound is
    4n+floor(n/2)-2m-3p-v+1+[p=1]-2e-[v>0 and p>1].
It equals 70 at n20 and 173 at n44, checked by the generator.

## MAJ/U2: mixed-weight terminals

At n12: four 7-gate full adders (one takes the previous parity as
input), leaving 4 weight-one and 4 weight-two bits. The 20-gate
terminal computes [L+2C>=7]. For C<=1 it is 0, C=2 needs L>=3,
C=3 needs L>=1, C=4 is 1. This yields 28+20=48.

At n21: seven independent triple full adders (7 gates each), with
(p,c) cuts (g6,NOT g32), (NOT g12,g58), (NOT g19,g49),
(g66,NOT g28), (NOT g71,g37), (NOT g68,g45), (NOT g88,g54).
The remaining 58-gate comparator computes [L+2C>=11], L,C each
sums of 7 bits. Total 49+58=107.

At n46: 21 full adders along a running-parity chain, followed by
a 9-gate terminal on the last running parity and the last 3 raw bits.
It outputs floor(weight/2)=B+2A (A=g130, B=g136, A*B=0).
There are 21 other unit carry bits; the remaining 113 gates compute
[sum(carries)+B+2A>=12], verified on the valid code domain A*B=0.
One carry is implicit: c=NOT(g14 OR g18) can replace g220/g221
by c AND NOT g219 at the same cost. Total 147+9+113=269.

All three improve the old proved uniform bound by 7 gates
(55->48, 114->107, 276->269), and the previous stored records
by one. This describes the new structured terminal costs; the
old and new circuits are not generally related by a local substitution.

The terminals can be propagated to arbitrary n: for h>=2 use
d=1-(floor(h/2) mod 2), h'=floor((h+d)/2), and
g(h)=7 floor(h/2)-6+3(h mod 2). The offset carry-only reduction
preserves the strict majority subproblem on h' ordinary bits.
Take the minimum of g(h)+M(h') and certified terminal costs
M(12)<=48, M(21)<=107, M(46)<=269, with M(1)=0.
This is a deterministic recurrence valid for all n, improving the
old bound by 7 whenever the recursion reaches one of those sizes.
In particular M(12*2^j)<=7*(12*2^j)-36-6j.
This is a constant-term improvement, not a smaller leading coefficient.
