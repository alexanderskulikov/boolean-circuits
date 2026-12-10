# Uniform upper bounds from pairing and stored blocks

These are constructive bounds for every input count in the stated domains,
not extrapolations of the table through 63. Improvements below are relative
to the bounds previously recorded in this repository; no claim of novelty
in the literature is made. NOT gates and constants are free.

The implementation is [uniform_bounds.py](uniform_bounds.py); its checked
block certificates and sample sizes are in
[data/uniform_bounds.json](data/uniform_bounds.json).

| Function | Basis | Constructive upper bound | Previous recorded leading coefficient |
|---|---|---|---:|
| EXACT2 | B2 | $3n+2\lceil\log_2 n\rceil-9$, $n\ge3$; 1 at n=2 | 3.5 |
| EXACT2 | U2 | $3n+2\lceil\log_2 n\rceil-7$, $n\ge2$ | 4.5 |
| EXACT3 | U2 | $4n+2(1+\sqrt2)\sqrt n+O(n^{1/4})$ | 4.5 |

For EXACT3 a fully explicit, less sharp envelope is
$4n+20\sqrt n+1$ for all $n\ge1$. The integer recurrence below is
usually much smaller and supplies a finite bound at every particular n.
The EXACT2 bound is 1 at n=2; the cases n=0,1 are constant functions.
For EXACT3/B2 the previous bound with coefficient 3.5 remains stronger.

## The pairing identities

Pair the inputs, put $u_i=x_{2i-1}\lor x_{2i}$ and
$a_i=x_{2i-1}\land x_{2i}$, and append an unpaired input only to u.
Write $U=|u|$, $A=|a|$. Then $|x|=U+A$ and $0\le A\le U$.
Let $T_j(v)=[|v|\ge j]$. Consequently

$$
\begin{aligned}
T_1(x)&=T_1(u),\\
T_2(x)&=T_2(u)\lor T_1(a),\\
T_3(x)&=T_3(u)\lor(T_2(u)\land T_1(a)),\\
T_4(x)&=T_4(u)\lor(T_3(u)\land T_1(a))\lor T_2(a).
\end{aligned}
$$

For example, when A is at least 2, U is also at least 2, so the last
term in the fourth identity suffices. When A is 0 or 1, the other two
terms cover exactly the remaining possibilities. All gates here are AND
and OR. These are the pairing identities underlying the monotone
threshold constructions already attributed to Sergeev in the README.
The improvement for exact functions uses the thresholds **jointly**:
$\mathrm{EXACT}_j=T_j\land\neg T_{j+1}$.

## EXACT2: coefficient 3 in both bases

Let Q(n) be the size for joint T2,T3 produced by pairing. Put
$m=\lfloor n/2\rfloor$, $a=\lceil n/2\rceil$.
The pairs cost 2m gates, their A-nonzero test costs m-1, and the two
output expressions cost at most 3. Thus, for n at least 5,

$$
Q(n)\le Q(a)+3m+2.
$$

The small constructions have Q(2)=1, Q(3) at most 5 and Q(4) at most 8.
Induction, using
$\lceil\log_2 a\rceil=\lceil\log_2 n\rceil-1$, gives

$$
Q(n)\le3n+2\lceil\log_2 n\rceil-8\quad(n\ge3).
$$

The final AND adds at most one gate. At n=2, EXACT2 is a single AND.
The program returns T1 as well for convenience; its final OR is unused
by T2,T3 and disappears when taking the EXACT2 output cone.

### A smaller final predicate in B2

For the same U,A, observe

$$[U+A=2]=(T_2(u)\mathbin{\mathrm{xor}}T_1(a))\land\neg T_3(u).$$

If U=0, then A=0. If U=1, the result is A=1. If U=2, it is A=0.
For U>=3 the final conjunct is false. These exhaust all cases with
0<=A<=U, proving the identity. It takes two B2 gates after the child
thresholds and flag, replacing four gates for T2(x),T3(x) and their
EXACT2 combination.

The paired preparations and flag cost 3m-1 gates, so for n>=5 this
gives Q(ceil(n/2))+3m+1, at most
$3n+2\lceil\log_2 n\rceil-9$ by the already proved child bound.
The explicit small circuits produced by this terminal have sizes
4 at n=3 and 7 at n=4, satisfying the same formula; at n=2 use AND.
Thus the new B2 bound holds for every n>=3. Its leading and logarithmic
coefficients remain 3 and 2. U2 retains its earlier bound, since this
terminal uses XOR. Literature novelty is not established.

`build_exact2_b2` generates the family, and `exact2_b2_bound` gives the
closed upper envelope. Full BDD checks cover n=1,...,80 and
127,128,255,256. The generator improves database EXACT2/B2 circuits
at n=31 (95 to 94), n=32 (98 to 97), and n=50 (154 to 153).

## EXACT3/U2: coefficient 4

First compute OR and T2 jointly on any list of n inputs. For n at most 3
use the sequential construction. Otherwise put the inputs into a grid
with $c=\lfloor\sqrt n\rfloor$ columns and
$r=\lceil n/c\rceil$ nonempty rows. There are at least two ones iff two
rows or two columns are nonempty. The global OR is available as the OR
of the row indicators. The joint size is at most the integer recurrence

$$
\begin{aligned}
G(0)=G(1)&=0,&G(2)&=2,&G(3)&=5,\\
G(n)&=2n-r-c+G(r)+G(c)+1&&&&(n\ge4).
\end{aligned}
$$

Here row ORs cost n-r and column ORs n-c. Discarding the unused global
column OR only helps. This proves $G(n)=2n+O(\sqrt n)$ as an upper
envelope; more precisely,

$$
G(n)\le2n+2\sqrt n+O(n^{1/4}).
$$

For completeness a simple explicit envelope is $G(n)\le2n+6\sqrt n$.
The program checks its induction bases 1 through 255. For n at least 256
put $z=\sqrt n\ge16$. Since $r\le z+2$ and $c\le z$, induction gives

$$
G(n)\le2n+2z+3+12\sqrt{z+2}\le2n+6z.
$$

Substituting this envelope once in the G recurrence yields the sharper
coefficient 2 of the square-root term stated above.

Now compute T1 through T4 jointly. Let H(0)=H(1)=0, H(2)=2 and, for n at
least 3, use the upper recurrence

$$
H(n)=H(\lceil n/2\rceil)+2\lfloor n/2\rfloor
     +G(\lfloor n/2\rfloor)+6.
$$

The six combining gates implement the last three pairing identities;
T1 needs no combining gate. Recursion follows only the u list. Therefore

$$
H(n)\le4n+2(1+\sqrt2)\sqrt n+O(n^{1/4}),
$$

because $\sum_{i\ge1}2\sqrt{n/2^i}=2(1+\sqrt2)\sqrt n$.
Rounding contributes O(log n), absorbed in the remainder. The final gate
T3 AND NOT T4 gives EXACT3. The same H is an explicit upper bound for
THR4/U2 as well.

A coarse completely explicit envelope is $H(n)\le4n+20\sqrt n$.
Its induction bases 1 through 31 are checked by integer arithmetic.
For larger n put $z=\sqrt{n/2}\ge4$. Then
$\sqrt{\lceil n/2\rceil}\le z+1/(4z)$ and the induction closes since

$$
(20\sqrt2-26)z\ge6+5/z\quad(z\ge4).
$$

## Periodic modular circuits: constants valid beyond the table

| Function | Basis | Bound | Domain | Repeatable increment |
|---|---|---|---|---|
| MOD3 | U2 | $(11n-26+[n\text{ odd}])/2$ | n at least 7 | 2 inputs, 11 gates |
| MOD4 | B2 | $\lfloor5n/2\rfloor-3-[4\mid n]$ | n at least 5 | 4 inputs, 10 gates |
| MOD4 | U2 | $5n-8-[n\text{ odd}]$ | n at least 7 | 2 inputs, 10 gates |

For each row, the certificate records one initial complete chain per
residue modulo the period. Every chain visits a particular two-wire
state encoding. Insert the recorded cycle at that point as many times
as needed. Its final encoding equals its initial encoding, its input
increment is the period and its gate increment equals the corresponding
formula's increment. This is an induction covering every n in the stated
domain. Small n outside those domains are covered by their stored circuits.

The program exhaustively checks every used block against its full state
relation, including every encoding of a state, and records the block-library
hashes. It also checks the concatenated circuits by BDD equivalence.
Structural sharing can make a concatenation smaller than the sum of its
block costs; it cannot invalidate an upper bound. These formulas are bounds
on optimal complexity, not proofs of optimality. The leading coefficients
are the already known ones; the result here is a repeatable certificate
for the sharper constants.

## A smaller comparison for majority

Put $m=\lceil\log_2(n+1)\rceil$, $p=\mathrm{popcount}(n)$,
$K=\lfloor n/2\rfloor+1$, and let $z=\nu_2(K)$, the number of trailing
zero bits of K. Comparing the m-bit sum with K ignores its lowest z bits
and costs at most m-z-1 AND/OR gates. Starting from bit z, use AND for
each subsequent 1 bit of K and OR for each 0 bit. Combining this with the
SUM bounds already justified in the README gives, for every n at least 2,

$$
\begin{aligned}
C_{B2}(\mathrm{MAJ}_n)&\le4.5n-m-z-1,\\
C_{U2}(\mathrm{MAJ}_n)&\le7n-3m-3p-z-1.
\end{aligned}
$$

This saves z gates from the previous displayed comparison bounds. When
$n=2^m-1$, the majority output is already the highest sum bit and the
comparison costs zero gates. The script exhaustively checks the comparison
for every binary sum word for each n from 2 through 1024.

A later refinement also omits the unused low sum outputs themselves. Using
carry-only final adders saves $2z+\mathrm{popcount}(n\bmod2^z)$ additional
U2 gates, giving $7n-3m-3p-4z-1+[n\text{ even and }z>0]$ for MAJ/U2.
A carry-only offset construction sharpens this further to
$7n-3m-7p-3\nu_2(n)+3$. The separate generator, integer recurrence and
all-n proof are in [partial_sum.md](partial_sum.md).

## Reproduction and limits of the checks

Run `.venv/bin/python util/uniform_bounds.py`. Add `--install` to save
strict improvements within the repository's input range. The default run
does not change stored circuits. The general identities and inductions
above establish the bounds for arbitrary n. BDD equivalence checks through
80 inputs, exhaustive small checks and sampled larger checks exercise the
implementation; a finite test range alone would not prove a uniform bound.
The report distinguishes exact BDD checks from sampled checks and stores
sample circuits through 4096 inputs under `work/uniform_bounds/`.

## Subsequent refinement of sublinear terms

Keeping OR as an auxiliary output of the known multipartite THR2
construction improves the joint auxiliary bound to
$2n+\sqrt{2n}+O(n^{1/3})$. Consequently the EXACT3/U2 and joint THR1--THR4
bound above sharpens to $4n+(2+\sqrt2)\sqrt n+O(n^{1/3})$.
The explicit coarse envelope and the grid-only generators remain valid.
The proof, integer recurrences and separate generator are in
[uniform_multipartite.md](uniform_multipartite.md) and
[uniform_multipartite.py](uniform_multipartite.py). This refinement changes
the square-root term, with no change to the leading linear coefficient.
