# Sharper remainders from joint multipartite circuits

These are consequences of the known multipartite THR2 construction of
Krapivin, Przybocki and Subercaseaux, arXiv:2603.28954, Theorem 6, combined
with the pairing identities in [uniform_bounds.md](uniform_bounds.md).
The leading coefficients below are unchanged. Literature novelty is not
claimed. All gates in the multipartite and pairing constructions are AND
and OR, so their bounds hold over U2 and B2 with free negations.

The improvement over our previous construction is in the square-root
term for EXACT3/U2 and joint THR1 through THR4:

$$
4n+(2+\sqrt2)\sqrt n+O(n^{1/3}),
$$

replacing $4n+2(1+\sqrt2)\sqrt n+O(n^{1/4})$.
The coefficient of $\sqrt n$ drops from approximately 4.828 to 3.414;
the new remainder has a larger exponent but is still $o(\sqrt n)$.
An independent full-adder-column construction also gives

$$
C_{B2}(\mathrm{EXACT3}_n),\ C_{B2}(\mathrm{THR4}_n)
\le 3.5n+\sqrt n+O(n^{1/3}).
$$

The code supplies integer recurrences, including finite bases and rounding,
so these asymptotic statements refer to families defined for every n.
For small n either construction may be smaller: no claim of pointwise
dominance is made.

A further bootstrap now makes the next term explicit. Put
$K=3\,2^{-1/3}$. The joint OR/THR2 auxiliary construction satisfies

$$F(n)\le2n+\sqrt{2n}+K n^{1/3}+O(n^{5/18}).$$

Consequently, for EXACT3/U2, THR4/U2 and joint THR1 through THR4,

$$4n+(2+\sqrt2)\sqrt n+
\frac{3\,2^{-1/3}}{2^{1/3}-1}n^{1/3}+O(n^{5/18})$$

is an upper bound. For EXACT3/B2 and THR4/B2 it is

$$3.5n+\sqrt n+3\,2^{-2/3}n^{1/3}+O(n^{5/18}).$$

This specifies a term previously hidden in O(n^{1/3}); it changes
neither the linear nor the square-root coefficient. These are deductions
from the same known graph construction, with no literature novelty claim.

## The auxiliary OR output is inexpensive

Place the n inputs on distinct edges of a complete multipartite graph
with p parts of sizes $q_1,\ldots,q_p$. Choose the edges to cover all
$V=\sum q_i$ vertices. For each vertex compute the OR $y_v$ of its incident
edge inputs, costing $2n-V$ gates in total. In part i compute jointly
$z_i=\mathrm{OR}(y)$ and $w_i=\mathrm{THR2}(y)$.

Then

$$
\mathrm{THR2}(x)=\bigvee_i w_i\ \lor\ \mathrm{THR3}(z_1,\ldots,z_p).
$$

With no selected edge both sides are false. One selected edge hits exactly
two vertices in different parts, making both tests false. Two distinct
selected edges hit at least three vertices: if one part has at least two
hit vertices some w is true; otherwise at least three parts are hit.
Additional selected edges cannot make either monotone predicate false.

Moreover $\mathrm{OR}(x)=\bigvee_{i<p}z_i$: every edge touches a part other
than the last. Keeping the auxiliary OR output therefore costs at most
p-2 extra gates, rather than a separate n-input OR.

## Parameter choice and the all-n bound

Let G(q) be the joint grid bound already proved in uniform_bounds.md,
$G(q)\le2q+6\sqrt q$. For sufficiently large n choose
$p=\lfloor n^{1/6}\rfloor$ and the smallest balanced p-partite graph
with at least n edges. Its vertex count satisfies

$$
V\le p\left\lceil\sqrt{\frac{2n}{p(p-1)}}\right\rceil
 =\sqrt{2n}+O(n^{1/3}).
$$

All vertices can be covered using at most n edges: a balanced complete
multipartite graph has an edge cover of size at most $\lceil V/2\rceil$,
and this is at most n for these parameters. The implementation explicitly
constructs such an edge cover before filling in other distinct edges.

Joint OR/THR2 within parts costs at most
$2V+6\sum_i\sqrt{q_i}\le2V+6\sqrt{pV}$.
THR3 of the p indicators costs O(p), by pairing. The ORs of w and z also
cost O(p). Thus the joint auxiliary size F(n) is at most

$$
2n+V+6\sqrt{pV}+O(p)
 =2n+\sqrt{2n}+O(n^{1/3}).
$$

This estimate uses a growing p. A fixed p would give a larger square-root
coefficient. The implementation always includes this growing choice and
also tries a few small alternatives. A grid is the fallback for every n,
so no asymptotic argument is needed to define the finite family.

Specifically, for each candidate partition the integer recurrence is

$$
F(n)\le2n-V+\sum_i F(q_i)+\max(0,h-1)+L_3(p)+1+(p-2),
$$

where h is the number of parts of size at least 2 and $L_3(p)$ is the
size of the explicitly generated pairing circuit for THR3. The minimum
also includes G(n). Each $q_i<n$, so this is well-founded. Using F(q)
instead of G(q) within parts can only improve the displayed envelope.

## Bootstrapping the next term

The bound just proved can be substituted into its own integer recurrence.
Take $p=\max(3,\lfloor(n/2)^{1/6}\rfloor)$, which the generator now
includes alongside its original choices. Write $c=2^{-1/6}$, so
$p=c n^{1/6}+O(1)$. Minimal balanced capacity implies

$$V=\sqrt{\frac{2np}{p-1}}+O(p)
=\sqrt{2n}+\frac{\sqrt2}{2c}n^{1/3}+O(n^{1/6}).$$

Indeed balanced part sizes give edge count
$(1-1/p)V^2/2+O(p)$; increasing V by one already changes capacity
by order V. All part sizes are $q_i=V/p+O(1)$ and tend to infinity.
Using the established bound $F(q)=2q+\sqrt{2q}+O(q^{1/3})$ gives

$$\sum_iF(q_i)=2V+\sqrt{2pV}
+O(p(V/p)^{1/3}+p)=2V+
2^{3/4}\sqrt c\,n^{1/3}+O(n^{5/18}).$$

The error in replacing the sum of square roots of balanced sizes by
$\sqrt{pV}$ is also covered by O(p). The combining gates in the
recurrence cost O(p). Hence

$$F(n)\le2n+\sqrt{2n}+
\left(\frac{\sqrt2}{2c}+2^{3/4}\sqrt c\right)n^{1/3}
+O(n^{5/18}).$$

Differentiating the positive coefficient in c gives its minimum at
$c=2^{-1/6}$, where the parenthesis equals $3\,2^{-1/3}$.
Rounding p by O(1) affects only the stated error. This proves an
asymptotic upper bound for the already defined all-n integer family.

The bootstrap may be repeated any fixed number r of times. With
$\alpha_j=1/4+1/(12\cdot3^j)$,

$$F(n)\le2n+\sqrt{2n}
+3\sum_{j=0}^{r-1}(n/2)^{\alpha_j}+O(n^{\alpha_r}).$$

To check the induction, a term $3(q/2)^\alpha$ within each part
contributes $3(n/2)^{1/6+\alpha/3}$ after summation; the next exponent
is $1/6+\alpha/3$. The expansion errors are O(n^{1/6}), below every
fixed remainder exponent $\alpha_r>1/4$. Each assertion here fixes r;
no uniform-in-r estimate or infinite-series claim is needed.

## Consequences for fourth thresholds and exact predicates

Let H(n) compute THR1 through THR4 jointly. The same pairing identities
give, for $m=\lfloor n/2\rfloor$,

$$
H(n)\le H(n-m)+2m+F(m)+6.
$$

Substituting the joint auxiliary estimate, the square-root terms sum to

$$
\sum_{i\ge1}\sqrt{2n/2^i}=(2+\sqrt2)\sqrt n.
$$

The cube-root remainders form another convergent geometric series after
dividing by $n^{1/3}$. Rounding adds O(log n). This proves the claimed
H(n) bound. EXACT3 adds the gate THR3 AND NOT THR4.

For B2, a full-adder column costs $2.5n+O(1)$ and gives
$|x|=P+2|g|$ with $|g|$ a sum of $n/2+O(1)$ carry bits. Apply F to those
bits to get Q=[|g|>=1] and R=[|g|>=2]. Then THR4=R and
EXACT3=P AND Q AND NOT R. This gives $3.5n+\sqrt n+O(n^{1/3})$.
Substituting the bootstrapped F gives the explicit cube-root coefficients
stated above: division of the carry count by two multiplies that term by
$2^{-1/3}$ in B2; summing the U2 pairing levels multiplies it by
$1/(2^{1/3}-1)$. The $n^{5/18}$ remainders also form a convergent
geometric sum, while integer rounding adds at most O(log n).

## Reproduction

Run `.venv/bin/python util/uniform_multipartite.py`. It checks joint and
derived outputs by exact BDD equivalence through 80 and at selected sizes
through 256, and additionally checks selected larger sizes on sampled
inputs. Only the identities and recurrences prove the universal bounds.
`--install` saves strict finite improvements in the canonical database
after the full BDD check. Source tests also force small multipartite plans
and enumerate every assignment, even when the size selector prefers a grid.
