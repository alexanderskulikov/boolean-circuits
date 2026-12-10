# Batch first and second collisions for EXACT3 and THR4

The following gives smaller **integer upper bounds for every n** for
EXACT3/U2 and THR4/U2. The leading coefficient4, square-root and cube-root
terms of [uniform_multipartite.md](uniform_multipartite.md) are unchanged.
Relative to that document's former integer recurrence, the new bound saves
at least 2log2(n)-O(log log n) gates. This is a deduction from its pairing
identities; literature novelty is not established.

## The identities for all input counts

At level i of OR-pairing let a^(i) be the list of pair ANDs, and set
A_i=OR(a^(i)), B_i=THR2(a^(i)). Compute both jointly. Pass an unpaired
input through, and continue until the OR list has one wire. There are
ell=ceil(log2(n)) levels. The pairing identities give

$$T_3(x)=\mathrm{THR2}(A_1,\ldots,A_\ell),$$
$$T_4(x)=\mathrm{THR3}(A_1,\ldots,A_\ell)\lor\bigvee_iB_i.$$

To prove the second identity, one level satisfies
T4(x)=T4(u) OR (T3(u) AND A_i) OR B_i. On all deeper levels,
T3(u) is THR2 of the deeper A flags, by
[uniform_collision.md](uniform_collision.md). The products
THR2(deeper flags) AND A_i together describe exactly the existence of
three true A flags: choose the outermost of any three. The remaining
last-wire T4 is zero. This proves the identity by induction, including
all remainder cases. No independence of the flags is required.

Consequently,

$$\mathrm{EXACT3}(x)=\mathrm{EXACT2}(A_1,\ldots,A_\ell)
\land\neg\bigvee_iB_i.$$

The generator computes THR2 and THR3 of the A list jointly, and applies
two final gates for EXACT3 or one for THR4. It retains THR4 as the
penultimate gate, so computing EXACT3 and THR4 jointly has the same
upper bound as EXACT3 alone. It does not evaluate six
combining gates separately at each original pairing level.

## An explicit universal integer bound

Let n_0=n, n_{i+1}=ceil(n_i/2), m_i=floor(n_i/2), for i=0,...,ell-1.
Let J be the number of these m_i which are at least2. Define
H(r)=min(F(r),max(0,3r-4)) as in uniform_collision.md, where F is the
joint multipartite OR/THR2 bound. Put K(r) equal to that document's
integer bound for joint THR2,THR3: K(1)=0, K(2)=1, and for r>=3,

$$K(r)=3r-d-4+H(d),\qquad d=\lceil\log_2r\rceil.$$

For every n>=3 define

$$\mathcal B_4(n)=2n-3+\sum_{i=0}^{\ell-1}H(m_i)
+\max(0,J-1)+K(\ell)+1.$$

Then THR4/U2 <=B_4(n), and EXACT3/U2, or EXACT3 and THR4 jointly,
cost at most B_4(n)+1. The n=1,2 cases are
constant. These are constructive upper bounds, not statements of optimality.
They also hold in B2 by basis inclusion, where the previous leading3.5
construction remains asymptotically stronger.

Indeed, pair ANDs/ORs cost 2sum(m_i)-1=2n-3 after omitting the unused
root OR. Each local joint auxiliary costs H(m_i). Only J second flags
can be nonzero, so their OR costs max(0,J-1). The flag-list joint
thresholds cost K(ell), followed by one or two gates. This proves the
bound for every n. Structural sharing and removing unused output cones
can reduce the actual generated size further.

## Comparison with the previous integer recurrence

The previous H4 recurrence (called four_bound in the code) has base
H4(2)=2 and adds 2m_i+F(m_i)+6 until reaching two inputs. Telescoping
gives exactly

$$H_4(n)=2n+\sum_iF(m_i)+6\ell-8\quad(n\ge2).$$

For n>=5, ell>=3, J<=ell-1 and H<=F. Substituting K(ell) therefore
gives

$$H_4(n)-\mathcal B_4(n)\ge2\ell+d-H(d),
\qquad d=\lceil\log_2\ell\rceil.$$

The same savings hold between the former EXACT3 bound H4(n)+1 and
B_4(n)+1. Since H(d)<=3d-4 for d>=2, the saving is at least
2ell-2d+4 for every n>=5. Using the sharper H(d) envelope improves this
to 2ell-d-sqrt(2d)-O(d^(1/3)). These comparisons concern the explicit
upper recurrences; they do not assert that every optimized circuit from
the earlier generator was larger by the same amount.

## Reproduction

Run `.venv/bin/python util/uniform_collision_four.py --install`.
The report [data/uniform_collision_four.json](data/uniform_collision_four.json)
records source/dependency hashes, complete BDD checks through128 and at
255,256 for both bases and all three output specifications, and explicitly
labelled sampled checks at1000,4096. Every installed database improvement
has a full specification check before installation. Tests independently
check the flag identities on every assignment through12 inputs and the
integer comparison on large integer sizes. The identities and telescoping
above, rather than a finite list of tests, prove the general bounds.
