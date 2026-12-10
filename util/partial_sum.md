# Carry-only low columns of a U2 sum

This gives a stronger constructive MAJ/U2 bound for every n>=2:

$$
C_{U2}(\mathrm{MAJ}_n)\le7n-3m-7p-3\nu_2(n)+3,
\qquad m=\lceil\log_2(n+1)\rceil,\quad p=\mathrm{popcount}(n).
$$

The final carry-only offset construction below proves this closed formula.
An intermediate partial-sum bound also explains why unused low outputs
should be omitted.
It does not change the leading coefficient 7. Literature novelty is not
established.

Put $K=\lfloor n/2\rfloor+1$ and $z=\nu_2(K)$. The intermediate bound is

$$
C_{U2}(\mathrm{MAJ}_n)\le
7n-3m-3p-3z-\mathrm{popcount}(n\bmod2^z)-1.
$$

The previous repository bound was $7n-3m-3p-z-1$, so the saving is
$2z+\mathrm{popcount}(n\bmod2^z)$. Equivalently the new bound is

$$
7n-3m-3p-4z-1+[n\text{ even and }z>0].
$$

For example, for $n=2^m-1$ it becomes $7n-10m+3$, saving 3(m-1) gates
from computing all sum outputs before taking its highest bit.

## First compute only the necessary sum bits

More generally, the sum bits with indices z through m-1 can be computed
jointly within

$$
7n-4m-3p-2z-\mathrm{popcount}(n\bmod2^z)
$$

U2 gates, for every $0\le z<m$.

To see this, reduce each equal-weight column with full adders, then use a
half adder if its final height is 2. A column of height h leaves one sum
bit and sends exactly floor(h/2) carry bits to the next column. Thus column
j has height $h_j=\lfloor n/2^j\rfloor$. The complete construction uses
n-m full adders of cost 7 and m-p half adders of cost 3, giving
$7n-4m-3p$ gates.

For each j<z its sum output is unused. If h_j is odd, the final full
adder's sum bit is unnecessary; replace that full adder by its carry-only
majority-of-three circuit of cost 4, saving 3 gates. If h_j is even,
replace the final half adder by a single AND, saving 2 gates. These changes
preserve every carry bit and hence every retained higher sum output.
Since $h_j\bmod2$ is bit j of n, the total saving is

$$
\sum_{j<z}(2+[h_j\text{ odd}])
=2z+\mathrm{popcount}(n\bmod2^z).
$$

All these columns have height at least 2 because z<m. A full adder of
cost 7 is implemented by two shared three-gate XOR/AND half adders and
one OR. The carry-only majority formula is
$(a\land b)\lor((a\lor b)\land c)$, with four AND/OR gates. This gives
explicit circuits rather than assuming a pruning pass achieves the saving.

## Compare the retained word

MAJ is [sum>=K], and K is divisible by $2^z$, so only the retained m-z
high bits matter. Compare their value with $K/2^z$ in m-z-1 AND/OR gates,
using the constant comparator from uniform_bounds.py. Adding this cost
proves the displayed MAJ bound. The comparator handles every representable
word, including words which cannot be the sum of n input bits.

For the simplified expression, if n is odd and z>0 then
$n\equiv-1\pmod {2^{z+1}}$, so the low z bits contain z ones. If n is
even and z>0 then $n\equiv-2\pmod {2^{z+1}}$, so they contain z-1 ones.
At z=0 the popcount term is zero.

## Carry-only addition of the comparison offset

A second construction often improves the same bound further, even at z=0.
It also works for an arbitrary threshold 1<=K<=n. Put $D=2^m-K$ and
compute only the carry at bit m of sum+D, discarding every low output.

For a column of h variable wires and a constant bit d, use ordinary full
adders until only two or three variable wires remain. If two remain,
their carry is AND for d=0 and OR for d=1, costing one gate. If three
remain, use majority-of-three for d=0, costing four gates. For d=1 use
two equal-weight carry outputs, OR(a,b,c) and AND(a,b,c), again costing
four gates, because

$$
\left\lfloor\frac{a+b+c+1}{2}\right\rfloor
=(a\lor b\lor c)+(a\land b\land c).
$$

If one wire remains its carry is either zero (d=0) or that wire (d=1).
Consequently the integer cost recurrence is particularly simple. Set
$h_0=n$, $d_j=$ bit j of D, and

$$
h_{j+1}=\left\lfloor\frac{h_j+d_j}{2}\right\rfloor,
\qquad
g(h)=\begin{cases}
0,&h\le1,\\
7\lfloor h/2\rfloor-6+3(h\bmod2),&h\ge2.
\end{cases}
$$

Then the threshold has size at most $A(n,K)=\sum_{j=0}^{m-1}g(h_j)$.
There is exactly one final carry wire, since $2^m\le n+D<2^{m+1}$.
At every stage the omitted sum bit is below the final carry position and
cannot affect later columns. Thus the construction and recurrence are
valid for all n and K, not just for a tested list. For majority the code
takes the better of this recurrence at K=floor(n/2)+1 and the closed
partial-sum bound above.

For n=2^q (m=q+1), the nontrivial column heights are 2^q,2^(q-1),...,2.
Summing their costs gives $7n-6m-1$, whereas the old full-sum/comparator
bound was $7n-3m-4$. For n=2^m-1, all nontrivial heights are odd and the
recurrence agrees with $7n-10m+3$.

## Closed formula for majority

For K=floor(n/2)+1, the column heights h_j are at least 2 for j<m-1,
and h_(m-1)=h_m=1. Indeed, h_j is either floor(n/2^j) or one more;
at j=m-1 it is 1 because the highest bit of D is 1 and
$n+(D\bmod2^{m-1})=n+2^{m-1}-K<2^m$.

Let O be the number of odd h_j for j<m-1, and U the number of these
with d_j=1. From the height recurrence,

$$
g(h_j)=7(h_j-h_{j+1})-6+(7d_j-4)(h_j\bmod2),
$$

so $A=7n-6m-1-4O+7U$. Set $R=n-K$ and $M=2^{m-1}-1$.
The bit j of n+D is bit j of R, and it equals (h_j+d_j) mod 2.
Consequently

$$
O=\mathrm{popcount}((D\mathbin{\mathrm{xor}}R)\mathbin{\&}M),
\quad
U=\mathrm{popcount}(D\mathbin{\&}\neg R\mathbin{\&}M).
$$

Writing $D_0=D\bmod2^{m-1}$, the identity
$O=\mathrm{popcount}(R)-\mathrm{popcount}(D_0)+2U$ gives

$$
A=7n-6m-1-4\mathrm{popcount}(R)
  +4\mathrm{popcount}(D_0)-U.
$$

Put r=floor(n/2). Within m-1 bits, D_0 is the complement of r.
If n is odd, R=r and U=m-1-popcount(r). Substitution gives
$A=7n-3m-7p+3$. If n is even, R=r-1; putting s=nu2(r),
popcount(R)=popcount(r)-1+s and U=m-1-popcount(r)-s. Substitution
gives $A=7n-3m-7p-3s=7n-3m-7p-3\nu_2(n)+3$.
Thus the latter formula holds in both cases.

It also dominates the intermediate partial-sum bound: for odd n its
additional saving is 4(p-z-1), nonnegative because the last z bits of r
are ones. If n is divisible by 4, z=0 and the saving is
$4p+3\nu_2(n)-4>0$. For n=2 mod 4 the saving is 4(p-z), again nonnegative.

## Reproduction

`partial_sum.py` generates the circuits without consulting the database.
It verifies every majority instance from 2 through 160 by exact BDD
equivalence and checks selected larger sizes by sampled simulation.
`test_partial_sum.py` separately verifies all retained sum outputs for
every drop position through 40 inputs, as well as majority and the integer
bound. It also checks the offset construction for every threshold at every
n from 1 through 20. The proof above establishes the result for all n.

Run `.venv/bin/python util/partial_sum.py --install` to save strict finite
improvements after exact verification. The reproducible report is
[data/partial_sum.json](data/partial_sum.json).
