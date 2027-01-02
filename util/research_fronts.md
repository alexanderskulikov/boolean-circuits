# Count-compressing fronts for EXACT2 and THR3

This is a conditional construction used by `uniform_research.py`, not an
assertion that a qualifying small macro has already been found.

Let a binary circuit on k inputs output B ordinary bits v and one flag A,
where $2\le B<k$. Put $S=|x|$ and $U=|v|$. Require, on every input:

| S | Allowed (U,A) |
|---|---|
| 0 | (0,0) |
| 1 | (1,0) |
| 2 | (2,0) or (1,1) |
| at least 3 | U at least 3 and A=0, or U at least 2 and A=1 |

If the macro has t gates, both EXACT2 and THR3 have uniform upper bounds

$$
\frac{t+1}{k-B}n+O(\log n)
$$

over its basis. Thus $t\le3(k-B)-2$ would improve the coefficient 3.

## Why the relation composes

Apply the macro separately to input groups. Let U be the sum of all ordinary
output weights and A the OR of their flags. The two output predicates are

$$
D_2=[U\ge2]\lor A,\qquad
D_3=[U\ge3]\lor([U\ge2]\land A).
$$

They equal the threshold-2 and threshold-3 predicates of the entire input.
For total weight at most 2 this follows directly from the first three rows.
If any group has weight at least 3, its local output already makes D3 true,
and adding other groups cannot make it false. Otherwise all groups have
weights at most 2 and each satisfies $S_i=U_i+A_i$, with $A_i\le U_i$.
If their total is at least 3, either U is at least 3, or U=2 and at least
one flag is true. U at most 1 would imply total weight at most 2. This also
establishes D2. The argument does not require independence of the ordinary
output bits or fixed meanings for their individual positions.

Recurse jointly for D2,D3 on the ordinary outputs, OR the flags, and apply
the two formulas. For $g=\lfloor n/k\rfloor$ full groups, pass the
$r=n-kg$ remaining inputs through as singleton ordinary groups with flag
zero. This preserves the relation and gives

$$
Q(n)\le Q(Bg+r)+(t+1)g+2\qquad(n\ge k).
$$

Use the existing joint-threshold construction as a finite base for n<k.
Each other step decreases n by (k-B)g, which is positive. With
$a=(t+1)/(k-B)$ and $E(n)=Q(n)-an$, the recurrence gives

$$
E(n)\le E(Bg+r)+2.
$$

Put $\rho=B/k$. Because $r\le k-1$, the new size n' obeys
$n'-(k-1)\le\rho(n-(k-1))$. Above the base, the positive integer
$n-(k-1)$ therefore shrinks by this fixed factor. There are at most
$\lfloor\log_{k/B}(n-k+1)\rfloor+1$ levels, proving the bound for every n.
Take D3 for THR3, and one additional gate D2 AND NOT D3 for EXACT2.

The flag-batching refinement below improves the second term. At the
critical macro cost $t=3(k-B)-1$, the current generator would give

$$
3n+\frac{1}{\log_2(k/B)}\log_2 n+O(\sqrt{\log n}).
$$

A macro with k>2B at this critical cost could thus improve the logarithmic
coefficient1 in our EXACT2 bound, even without improving its linear term.
This is conditional: the critical-cost search must actually find and check
such a macro before claiming the improvement. The ordinary paired front
has k=2B and recovers coefficient 1 for the logarithm after batching flags.

## Batching flags in a general front

The current family generator uses the improvement of
[uniform_collision.md](uniform_collision.md), rather than decoding one
level at a time. At each of L levels, OR the g group flags together and
retain this as one bit. Their preparation costs (t+1)g-1 gates. Since
the size decrease is (k-B)g, telescoping gives front cost
((t+1)/(k-B))(n-n_base)-L. The remaining n_base<k inputs require only
constant work. Compute their nested T2,T3 predicates and append both
as two more flags: their number of ones represents the base's capped
state0,1,2 exactly. OR and THR2 of the complete flag list are the original
T2 and T3, by the same increment identities.

The auxiliary uses 2L+O(sqrt(L)) gates, while
L<=log_{k/B}(n)+O(1). Thus the family has bound

$$\frac{t+1}{k-B}n+\frac{\log_2 n}{\log_2(k/B)}
+O(\sqrt{\log n}).$$

For a critical coefficient3 front, k>2B now improves the achieved
logarithmic coefficient1, rather than the former2. These stronger macro
consequences remain conditional on finding a checked qualifying circuit.

## Search variants and symmetry reduction

The original pairing construction is a special case with k=2B: return
each pair OR and the OR of the pair ANDs, using t=3B-1 gates. Its coefficient
is exactly 3. Requiring these particular ordinary outputs may be too
restrictive. The search therefore also permits arbitrary redistribution of
their total weight, and finally the full relation above.

For the full relation, each singleton input must produce a one-hot ordinary
output and a false flag. Input permutations and permutations of the B
ordinary outputs preserve the specification and gate count. Consequently
all singleton routings are covered by nonincreasing partitions of k into
B nonnegative parts. For each partition, fix consecutive groups of singleton
inputs to the corresponding ordinary output. This breaks symmetry without
excluding a possible solution. Every SAT circuit is also checked against
the unrestricted relation.

For example, k=5,B=2 has only routings (5,0), (4,1), and (3,2), up to these
symmetries. Targets include k=4,B=2,t=4; k=5,B=2,t=7; k=6,B=3,t=7; and
k=7,B=3,t=10. A timeout is not UNSAT. Even exhaustive negative answers for
these targets would only exclude these particular macros, not prove lower
bounds for the original symmetric functions.

`test_uniform_research.py` checks the composition on all aggregate choices
for three groups, tests the family generator with both pairing and more
general fronts, and verifies padding and singleton-routing enumeration.

## Overflow don't-cares in arithmetic fronts

A clipped arithmetic macro on k inputs need only output the correct low two
sum bits when the local weight is below 4. Its third output must always be
[weight>=4]. Both low outputs are unconstrained on overflow rows. Chain the
macro on one running parity and k-1 new inputs per step, collecting second
bits and ORing the high flags. Up to the first high flag, telescoping gives
original weight = running parity + 2*sum(collected second bits). A high flag
therefore certifies weight at least 4 even if later low outputs are arbitrary.
If no flag occurs, the telescoping equality holds to the end. Consequently
the existing clipped-family proof and coefficient (t+3)/(k-1) remain valid.
This relaxation is searched directly by SAT; ordinary equivalence-preserving
ABC/eSLIM runs alone cannot exploit its don't-cares. Verification masks the
low outputs by NOT high and checks all resulting outputs by exact BDDs.
A regression deliberately corrupts both low outputs after overflow and
checks complete EXACT3/THR4 families, including partial last blocks.

## Three-wire modular states

The counter search also includes states |x| modulo 3 or 4 on three wires,
with redundant encodings. Saturating and modular states are separate graph
groups, even when they have the same number of states. Every allowed input
code is checked. A closed cycle has the same constant-initialization and
zero-padding proof as for saturation: a cycle costing t gates and consuming
k inputs gives size at most t*ceil(n/k)+23. The searched leading targets
are below 3 (MOD3/B2), 11/2 (MOD3/U2) and 5 (MOD4/U2). No MOD4/B2 target
below 5/2 is used, since a matching leading lower bound is known. A cheaper
MOD3/B2 cycle would require constructing and checking an actual finite
counterexample to Knuth's formula before reporting such a counterexample.
