# Batch the collisions of the pairing tree

Put ell=ceil(log2(n)). In both B2 and U2, the following are constructive
upper bounds for every n>=3:

$$
\begin{aligned}
C(\mathrm{EXACT2}_n)&\le3n-\ell-3+H(\ell),\\
C(\mathrm{THR3}_n),\ C(\mathrm{THR2}_n,\mathrm{THR3}_n)
 &\le3n-\ell-4+H(\ell).
\end{aligned}
$$

Here H(r) is an explicit integer bound for jointly computing OR and THR2
on r inputs: take the smaller of max(0,3r-4) and the multipartite recurrence
F(r) from [uniform_multipartite.md](uniform_multipartite.md). The first
alternative is the sequential update two'=two OR (one AND x), one'=one OR x.
The n=1,2 cases have explicit circuits; EXACT2 costs one gate at n=2 and
THR3 is constant there. Taking minima with the earlier pairing bounds
preserves their sharper small-n constants.

The proved auxiliary estimate is

$$H(r)\le2r+\sqrt{2r}+3\,2^{-1/3}r^{1/3}+O(r^{5/18}).$$

Consequently, for EXACT2, THR3 and their joint threshold computation,
in either basis,

$$3n+\ell+\sqrt{2\ell}+3\,2^{-1/3}\ell^{1/3}
+O(\ell^{5/18})$$

is an upper bound. In particular EXACT2 is at most
**3n+log2(n)+o(log n)**, improving the previous logarithmic coefficient 2.
The leading coefficient remains 3. This is a deduction from the known
pairing and multipartite identities; literature novelty is not established.

## The collision identity

At one level, pair the current inputs. Let u contain their pair ORs and
the possible unpaired input, and let a be the OR of the pair ANDs. For
U=|u| and S the original weight, the number A of pair ANDs obeys
S=U+A and 0<=A<=U; a=[A>0]. Therefore

$$
T_2(x)=T_2(u)\lor a,\qquad
T_3(x)=T_3(u)\lor(T_2(u)\land a).
$$

These are exactly the formulas for updating the two predicates
[Z>=1], [Z>=2] when one Boolean a is appended to a list of weight Z.
Recurse on u until only one wire remains. Both T2 and T3 of that last
wire are zero. If a_1,...,a_ell are the collision flags of all levels,
induction on the levels gives

$$T_2(x)=\mathrm{OR}(a_1,\ldots,a_\ell),\qquad
T_3(x)=\mathrm{THR2}(a_1,\ldots,a_\ell).$$

Thus EXACT2(x) is EXACT1 of the collision flags. Equivalently, zero or
one input one gives no collision level, exactly two ones give exactly
one collision level, and three or more give at least two collision levels.
The flags need not be independent: the auxiliary circuits are correct on
every assignment, so their correlations do not affect composition.

The earlier recursive construction decoded the flags one at a time.
Here they are collected before the auxiliary OR/THR2 construction is run.
This changes only O(log n) gates in total but improves its coefficient.

## An exact gate count for the front

The current list sizes are n_0=n, n_{i+1}=ceil(n_i/2), ending at n_ell=1.
Write m_i=floor(n_i/2). Since m_i=n_i-n_{i+1},
sum(m_i)=n-1. At level i, the pair ANDs and ORs cost 2m_i gates, and
ORing the m_i ANDs costs m_i-1. All m_i are positive. The final root
OR is unused, so omit its one gate. Total front cost is at most

$$\sum_i(3m_i-1)-1=3n-4-\ell.$$

This calculation includes every odd-list rounding case. Adding H(ell)
gates computes T2,T3 jointly; a final AND of T2 with NOT T3 gives EXACT2.
This proves the integer bounds for every n, independently of any finite
testing. In B2, two flags can instead use one XOR; three can use a
five-gate EXACT1 circuit. These optional finite terminals only reduce size.

## Joint-prefix corollary

Restoring the single omitted root OR gives THR1 as well. Hence, for every
n>=2, the joint output (THR1,THR2,THR3) costs at most

$$3n-\ell-3+H(\ell).$$

Two further AND gates give the four disjoint weight classes
(EXACT0,EXACT1,EXACT2,THR3): use NOT THR1, THR1 AND NOT THR2,
THR2 AND NOT THR3, and THR3. Thus their joint cost is at most
3n-ell-1+H(ell). At n=1 both joint specifications cost zero.
Both bounds are 3n+O(log n) over either basis. The count follows from the
same front for every n; no independence of collision flags is required.
The generator [uniform_collision_prefix.py](uniform_collision_prefix.py)
repeats the balanced OR tree with structural sharing, adding only its root.
Its report [data/uniform_collision_prefix.json](data/uniform_collision_prefix.json)
checks both complete joint specifications by BDD at n=1..128,255,256.

## Reproduction

Run `.venv/bin/python util/uniform_collision.py --install`.
The report [data/uniform_collision.json](data/uniform_collision.json) stores
source/dependency hashes, full BDD checks for n1..128 and255,256 in both
bases, and explicitly labelled sampled demonstrations at1000,4096.
All three generated specifications are checked, including the joint outputs.
Only a strictly smaller circuit with a complete check is installed.
The tests also exhaust all assignments of every pairing front through n=12,
and exercise the integer count on arbitrarily large integer n.
