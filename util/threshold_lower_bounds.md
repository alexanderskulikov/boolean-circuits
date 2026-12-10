# Lower bounds for thresholds and exact weights over U2

In this repository's model (binary gates, free inversions and constants),
the following bounds hold:

$$C_{U_2}(\mathrm{THR}_{n}^{k})\ge
2n+2\min\{k,n-k+1\}-7\qquad(2\le k\le n-1),$$

$$C_{U_2}(\mathrm{EXACT}_{n}^{k})\ge
2n+2\min\{k,n-k\}-3\qquad(1\le k\le n-1).$$

In particular, for the strict majority convention used here,

$$\boxed{C_{U_2}(\mathrm{MAJ}_n)\ge
3n-6-[n\text{ even}]\qquad(n\ge3).}$$

This raises the MAJ/U2 lower coefficient in our table from 2.5 to 3.
For fixed thresholds and fixed exact weights, the coefficient remains 2;
the second terms improve. These are deductions from Zwick's elimination
lemma [Zw91], not a claim of literature novelty.

## The potential and a restriction with a prescribed value

Write $d_1(C)$ for the number of input nodes with exactly one gate
successor, and put $P(C)=|C|-d_1(C)$. Count connections to gates, not to
outputs. Normalize U2 gates to AND gates with complemented wires, and
remove constants, copies and dead gates. All functions below depend on
every input; with at least two inputs their output is not a raw input.

**Prescribed-value lemma.** Let $n\ge3$, and let $f$ be symmetric. Suppose both
one-input restrictions of $f$ are nonconstant. For either prescribed
$a\in\{0,1\}$ there is a restriction $x:=a$ and a circuit $C'$ for it
such that $P(C')\le P(C)-2$.

To see this, take a first-level gate $B(x,y)$. Both $x,y$ have at least
two gate successors. Otherwise, blocking $B$ by fixing the other input
would remove all dependence on its degree-one input. The resulting
function is a nonconstant symmetric function of $n-1$ inputs and must
depend on that input, a contradiction. The same argument applies to
every first-level gate.

Now fix $x:=a$, and remove all the gates directly fed by $x$: at least
two gates. None has a degree-one raw input as its other input, by the
preceding paragraph. Thus the original degree-one inputs still feed
their original gates after these removals, and $x$ itself was not counted
by $d_1$. The potential has decreased by at least two.

Finish constant propagation and copy removal. A further copy removal
deletes one gate and can decrease $d_1$ by at most one, so it cannot
increase $P$. A constant removal has no remaining raw input. Dead-gate
removal cannot lose the sole occurrence of an essential input. These
operations therefore do not increase $P$. This proves the lemma.

The prescribed value is important: Zwick's lemma below chooses
its own value, which need not preserve a majority threshold.

## Zwick's elimination lemma

Zwick's Lemma 3.2 states that if a symmetric $f$ belongs to
$M_K(n)\cap N_L(n)$ and $n>K+1,L$, one can fix an input to some value
$a$ and obtain a circuit $C'$ with

$$P(C')\le P(C)-4.$$

Here $M_K$ means that every restriction to $K$ remaining inputs is
nonconstant; equivalently, the weight vector has no constant run longer
than $K$. Membership in $N_L$ excludes an $L$-input parity or its
complement as a restriction. The proof uses triangle removal and the
fanout cases in the earlier [count-encoding argument](lower_bounds.md),
but can trade three deleted gates for one additional degree-one input.

For $\mathrm{THR}_{n}^{k}$ use
$K=\max\{k,n-k+1\}$ and $L=2$. Thus Zwick's lemma applies for
$3\le k\le n-2$.

For $\mathrm{EXACT}_{n}^{k}$ use $K=\max\{k,n-k\}$ and $L=3$.
The isolated one in its weight vector excludes an alternating run of
length four. Thus the lemma applies for $2\le k\le n-2$.

## Threshold induction

We prove the stronger bound on every circuit,

$$P(C)\ge2n+2r-7,\qquad r=\min\{k,n-k+1\}\ge2.$$

We will use a simple wire count at the terminal circuits. A live
single-output circuit with $s$ gates has at least $s-1$ gate-to-gate
edges. Its $n$ essential inputs contribute at least $2n-d_1$ edges.
Counting the $2s$ gate input connections gives

$$2s\ge(s-1)+(2n-d_1),\qquad P(C)\ge2n-2d_1-1.$$

For $n=3,k=2$, the two inputs of a first-level gate have degree at least
two by the blocking argument above. Hence $d_1\le1$ and $P(C)\ge3$.
This also proves that three-input majority needs at least four U2 gates.

For $k=2,n>3$, apply the prescribed-value lemma with value zero.
It leaves $\mathrm{THR}_{n-1}^{2}$. Repeating gives
$P(C)\ge2(n-3)+3=2n-3$, as required for $r=2$.
The case $k=n-1$ follows by complementing all inputs and the output.

For $r\ge3$, first use Zwick's lemma to fix an input to its chosen value
$a$, decreasing $P$ by at least four. The remaining threshold is
$k-a$ on $n-1$ inputs. It lies between 2 and $n-2$, so both of its
one-input restrictions are nonconstant. Use the prescribed-value lemma with
the prescribed value $1-a$. We obtain $\mathrm{THR}_{n-2}^{k-1}$,
and the total potential decrease is at least six. Its parameter is
$r-1$. Consequently, by induction,

$$P(C)\ge6+2(n-2)+2(r-1)-7=2n+2r-7.$$

Finally $|C|\ge P(C)$. For strict majority,
$k=\lfloor n/2\rfloor+1$ and $2r=n+1-[n\text{ even}]$, which gives
the displayed $3n-6-[n\text{ even}]$ bound.

## Exact-weight induction

We similarly prove $P(C)\ge2n+2r-3$ for
$r=\min\{k,n-k\}\ge1$.

For $k=1,n=2$ the function is XOR. Both inputs of a first-level gate
have at least two successors, so $d_1=0$ and the wire count gives
$P(C)\ge3$.
For $k=1,n>2$, prescribe zero in the prescribed-value lemma and repeat until
two inputs remain. This gives $P(C)\ge2(n-2)+3=2n-1$.
Complementing all inputs covers $k=n-1$.

If $r\ge2$, apply Zwick's lemma. The remaining exact weight
has $n'=n-1$, $k'=k-a$ and $r'=\min\{k',n'-k'\}\ge r-1\ge1$.
The induction hypothesis yields

$$P(C)\ge4+2(n-1)+2r'-3\ge2n+2r-3.$$

For the fixed functions in the database this gives EXACT2 $\ge2n+1$
for $n\ge4$, and EXACT3 $\ge2n+3$ for $n\ge6$. The small cases are
handled separately. Their leading lower coefficient is still 2.

## Checks and scope

Run `.venv/bin/python util/threshold_lower_bounds.py`. The script
enumerates the small terminal circuits, checks the stronger potential
bounds against every stored U2 circuit for the six relevant functions,
and follows the prescribed-value and Zwick restrictions in the induction on
representative stored circuits and generated thresholds and exact-weight
functions of every nontrivial rank for 3 through 10 inputs.
Every intermediate circuit is checked by exact BDDs against its restricted
symmetric specification. The report is
[data/threshold_lower_bounds.json](data/threshold_lower_bounds.json).
These are finite checks of the implementation; the universal bounds
follow from the two lemmas and inductions above.

This argument does not improve the leading coefficients for fixed
thresholds, fixed exact weights, MOD3 or MOD4. It does not apply to B2:
an XOR gate has no blocking input value, which both elimination lemmas
use essentially. The MAJ/U2 upper coefficient remains 7.

[Zw91] U. Zwick, *A 4n Lower Bound on the Combinational Complexity of
Certain Symmetric Boolean Functions over the Basis of Unate Dyadic
Boolean Functions*, SIAM J. Comput. 20(3):499–505, 1991.
[DOI](https://doi.org/10.1137/0220032), Definition 3.1 and Lemma 3.2.
