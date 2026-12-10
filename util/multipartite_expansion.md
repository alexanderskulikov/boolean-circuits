# A uniform-depth expansion of the multipartite upper bound

Let F(n) denote the explicit joint OR/THR2 **integer upper recurrence** in
[uniform_multipartite.py](uniform_multipartite.py). The construction is
unchanged. The following strengthens its previously proved fixed-depth
asymptotic expansion: the implicit constant below is independent of the
number of expansion terms. This is a deduction from that recurrence;
literature novelty is not established.

Put

$$\alpha_j=\frac14+\frac{1}{12\cdot3^j},\qquad
R(n)=\left\lfloor\log_3(\operatorname{bit\_length}(n))\right\rfloor.$$

There is an absolute constant C such that, for **every integer n>=1**,

$$F(n)\le2n+\sqrt{2n}
+3\sum_{j=0}^{R(n)-1}(n/2)^{\alpha_j}+C n^{1/4}.\tag{1}$$

An empty sum is zero. This uses R(n)=log_3(log n)+O(1) terms and has a
uniform O(n^(1/4)) remainder. The former statement fixed an arbitrary r
and left O(n^(alpha_r)), with an r-dependent implicit constant. Substituting
a growing r into that former statement alone would not have proved (1).
The constant C here is existential; the old integer recurrence remains
the explicit numerical bound for any particular n. No numerical fit or
finite maximum is used to establish C.

## The one-step error is summable

Write N=n/2. For large N use the already included choice
p=floor(N^(1/6)), with its smallest balanced complete p-partite graph.
Let its part sizes be q_i and put Q_i=q_i/2. Uniformly in the node size,

$$V=\sum q_i=2N^{1/2}+N^{1/3}+O(N^{1/6}),$$
$$Q_i=N^{1/3}(1+O(N^{-1/6})),\qquad p=N^{1/6}+O(1).\tag{2}$$

These follow from balanced capacity
(1-1/p)V^2/2+O(p) and rounding p by O(1), as in the earlier proof.
All combining gates cost O(p). The exact recurrence therefore gives

$$F(2N)\le4N+2N^{1/2}+3N^{1/3}
+\sum_iQ_i^{1/4}g(Q_i)+O(N^{1/6}),\tag{3}$$

where

$$g(N)=\max\{0,(F(2N)-4N-2N^{1/2})/N^{1/4}\}.$$

Using a positive part only increases the right-hand side. From the
already proved fixed first-order bootstrap, g(Q)=O(Q^(1/12)). Moreover
sum_i Q_i^(1/4)/N^(1/4)=1+O(N^(-1/6)). Thus (3) implies

$$g(N)\le3N^{1/12}+\max_i g(Q_i)+O(N^{-1/12}).\tag{4}$$

Indeed the error caused by the coefficient of max g is
O(N^(-1/6) N^(1/36))=O(N^(-5/36)), which is smaller than the displayed
error. This step uses a fixed previously proved bound; it assumes no
uniform-in-depth bootstrap.

Unroll (4) along a child attaining the maximum, stopping below a fixed
large threshold N_0. Write t_j=log N_j. Equation (2) gives

$$t_{j+1}=t_j/3+O(e^{-t_j/6}).\tag{5}$$

Choose N_0 so that while the path is active it contracts at least by a
factor two in t. The sum of e^(-a t_j) along the path is then bounded
independently of its initial size, for every fixed a>0: reverse the path
and bound it by a constant times sum_k exp(-a log(N_0) 2^k).
In particular, all errors in (4) have bounded total.

The perturbation in replacing t_j by t_0/3^j is also summable at the
precision needed here. First (5) gives a bounded perturbation eta_j.
Substituting that bound back into its geometric convolution gives

$$|\eta_j|\le C_0\exp(-t_0/(2\cdot3^j))\quad(j\ge1).$$

Consequently

$$\left|e^{t_j/12}-e^{t_0/(12\cdot3^j)}\right|
\le C_1\exp(-5t_0/(12\cdot3^j)),$$

whose sum is bounded by the same argument. The number of active steps
differs from R(n) by O(1), and terms at those final indices are bounded.
The finite base values of g are bounded too. Unrolling (4) now proves

$$g(N)\le3\sum_{j=0}^{R(n)-1}N^{1/(12\cdot3^j)}+O(1).$$

Multiplying by N^(1/4) proves (1); enlarge C for the finite small cases.
All constants in this argument are independent of n and of R(n).

## An equivalent convergent-series form

For n>=6 set N=n/2. The series

$$\Psi(N)=3\sum_{j=0}^{\infty}
\left(N^{\alpha_j}-N^{1/4}\right)$$

converges. After R(n) terms the normalized tail is O(1), because
log N/3^(R(n)) is bounded above and below by positive constants.
Equation (1) is therefore equivalently the upper bound

$$F(n)\le2n+\sqrt{2n}+\Psi(n/2)
+\frac{3}{\log3}(n/2)^{1/4}\log\log(n/2)+O(n^{1/4}).$$

This is a convergent compensated series, not the divergent sum of the
uncompensated powers. It does not assert an equality or optimality of F.

## Consequences for the stored function families

The same unchanged constructions now have the following more precise
uniform upper expansions. In B2, for EXACT3 and THR4,

$$3.5n+\sqrt n+
3\sum_{j<R(\lfloor n/2\rfloor)}(n/4)^{\alpha_j}+O(n^{1/4}).$$

Changing n/2 to its integer-rounded carry count changes only the stated
remainder. In U2, EXACT3 and THR4 have upper bound

$$4n+(2+\sqrt2)\sqrt n+
3\sum_{j<R(n)}\frac{(n/2)^{\alpha_j}}{2^{\alpha_j}-1}
+O(n^{1/4}).$$

To obtain this, apply (1) at each pairing level, enlarge the nonnegative
truncated sums to the root's cutoff, and sum each geometric power series.
The uniform errors sum to O(n^(1/4)); rounding costs O(log n), which is
absorbed. The batched-collision improvement remains available independently.

Finally, with ell=ceil(log2 n), EXACT2 and THR3 in both bases have bound

$$3n+\ell+\sqrt{2\ell}+
3\sum_{j<R(\ell)}(\ell/2)^{\alpha_j}+O(\ell^{1/4}).$$

These specify smaller remainders after a growing list of explicit terms;
they do not reduce any previously reported linear, square-root or cube-root
coefficient. The integer generators and all their functional checks are
unchanged. `multipartite_expansion.py` saves reproducible exact exponents
and diagnostic comparisons; those finite comparisons are not the proof.
