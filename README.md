# Small circuits for symmetric Boolean functions

This repository collects efficient (small) Boolean circuits for eleven
symmetric functions — majority, MOD3, MOD4, sorting, summation, three
threshold and two exact functions, and AOX (AND, OR and XOR together) — for every $`n = 2, \dots, 63`$ inputs, over
two bases:

* **b2**: all binary Boolean functions (B2); NOT gates are free.
* **u2**: all binary Boolean functions except XOR and XNOR (U2); NOT gates are
  free.  Equivalently, an AIG whose size is the number of AND gates.

The size of a circuit is the number of binary gates (NOT and BUFF gates are
not counted).

## Functions

All eleven functions are symmetric: they depend only on the number of ones
in the input,

$$s = x_1 + x_2 + \dotsb + x_n .$$

| function | folder | outputs | definition |
|---|---|---|---|
| $`\mathrm{MAJ}`$ | `majority` | 1 | $`[s > n/2]`$ (for even $`n`$, a tie gives 0) |
| $`\mathrm{MOD}_3`$ | `mod3` | 1 | $`[s \equiv 0 \pmod 3]`$ |
| $`\mathrm{MOD}_4`$ | `mod4` | 1 | $`[s \equiv 0 \pmod 4]`$ |
| $`\mathrm{SORT}`$ | `sort` | $`n`$ | the input bits sorted ascending: $`y_i = [s \ge n+1-i]`$, so $`y_1 \le \dotsb \le y_n`$ |
| $`\mathrm{SUM}`$ | `sum` | $`\lceil \log_2(n+1) \rceil`$ | the binary representation of $`s`$; output $`s_j`$ is bit $`j`$ ($`s_0`$ is the least significant) |
| $`\mathrm{THR}_2`$ | `threshold2` | 1 | $`[s \ge 2]`$ |
| $`\mathrm{THR}_3`$ | `threshold3` | 1 | $`[s \ge 3]`$ |
| $`\mathrm{THR}_4`$ | `threshold4` | 1 | $`[s \ge 4]`$ |
| $`\mathrm{EXACT}_2`$ | `exact2` | 1 | $`[s = 2]`$ |
| $`\mathrm{EXACT}_3`$ | `exact3` | 1 | $`[s = 3]`$ |
| $`\mathrm{AOX}`$ | `aox` | 3 | $`y_{\mathrm{and}} = [s = n]`$, $`y_{\mathrm{or}} = [s \ge 1]`$, $`y_{\mathrm{xor}} = s \bmod 2`$ |

MAJ, SORT and SUM are defined as in [arXiv:2412.14933](https://arxiv.org/abs/2412.14933);
$`\mathrm{MOD}_3`$ is $`\mathrm{MOD}_n^{3,0}`$ of [arXiv:2102.12579](https://arxiv.org/abs/2102.12579).
For $`n = 2`$, $`\mathrm{THR}_3`$ and $`\mathrm{EXACT}_3`$ are the constant 0, and
for $`n \le 3`$ so is $`\mathrm{THR}_4`$, so those files are missing.

## Known bounds

Selected verified bounds on the **optimal** circuit size (NOT gates are
free), including deductions from the stored constructions [Repo].
This is not an exhaustive literature survey. A u2
circuit is also a b2 circuit, so every b2 lower bound is a u2 lower bound and
every u2 upper bound is a b2 upper bound. Transferred bounds are labelled
as such.  The sizes in this repository for $`n \le 63`$
are in [Sizes](#sizes). These stored sizes are upper bounds; their forecasts
in [Plots](#plots) do not predict exact optimal complexities.

| function | basis | lower bound | upper bound |
|---|---|---|---|
| $`\mathrm{SUM}`$ | b2 | $`3n-3m+[n\not\equiv\lfloor3m/2\rfloor \pmod 3]`$ for $`n\ge4`$, from MOD3 [KCKG26] | $`4n+\lfloor n/2\rfloor-2m-2p-d_{10}`$ (MDFA columns, odd columns opened by Stockmeyer [Uniform]) |
|  | u2 | $`4n-5`$ for $`n\ge2`$ (vector gate elimination [Lower]) | $`7n-4m-3p`$ (FA/HA construction) |
| $`\mathrm{MAJ}`$ | b2 | $`2.5n-O(1)`$ [St77] | $`4n+\lfloor n/2\rfloor-2m-3p-v+1+[p=1]-2e`$ (refined MDFA terminals [Uniform]) |
|  | u2 | $`3n-6-[n\text{ even}]`$ for $`n\ge3`$ [ThresholdLower] | $`7n-3m-7p-3v+3`$ (carry-only offset construction [Uniform]) |
| $`\mathrm{MOD_3}`$ | b2 | $`3n-5-[3\mid n]`$ for $`n\ge3`$ [KCKG26]; 1 at n=2 | $`3n-5-[3\mid n]`$ for $`n\ge3`$ [KPS22, KCKG26]; 1 at n=2 |
|  | u2 | $`4n-O(1)`$ [Zw91] | $`(11n-26+[n\text{ odd}])/2`$ for $`n\ge7`$ [Uniform]; leading bound [KKY09] |
| $`\mathrm{MOD_4}`$ | b2 | $`\lfloor5n/2\rfloor-3-[4\mid n]`$ for $`n\ge5`$ [Ko26]; leading bound [St77] | $`\lfloor5n/2\rfloor-3-[4\mid n]`$ for $`n\ge5`$ [Uniform]; leading bound [St77] |
|  | u2 | $`4n-O(1)`$ [Zw91] | $`5n-8-[n\text{ odd}]`$ for $`n\ge7`$ [Uniform]; leading bound [Zw91] |
| $`\mathrm{SORT}`$ | b2 | $`3n-2`$ for $`n\ge4`$ [B2Lower] | $`6n+\lfloor n/2\rfloor-3m-3p-d_{10}`$ for $`n\ge2`$ (bounded binary-to-unary decoder [Uniform]) |
|  | u2 | $`4n-6`$ for $`n\ge2`$ (vector gate elimination [Lower]) | $`9n-5m-4p`$ for $`n\ge2`$ (bounded binary-to-unary decoder [Uniform]) |
| $`\mathrm{THR_2}`$ | b2 | $`2n-1`$ for $`n\ge4`$ [B2Lower] | $`2n+\sqrt{2n}+3\,2^{-1/3}n^{1/3}+O(n^{5/18})`$ [Uniform], bootstrapped [KPS26] construction |
|  | u2 | $`2n-1`$ for $`n\ge4`$, by basis inclusion [B2Lower] | $`2n+\sqrt{2n}+3\,2^{-1/3}n^{1/3}+O(n^{5/18})`$ [Uniform], bootstrapped [KPS26] construction |
| $`\mathrm{THR_3}`$ | b2 | $`2n-1`$ for $`n\ge4`$ [B2Lower] | $`3n+o(n)`$ (in fact $`3n+O(\log n)`$) [Uniform]; explicitly $`3n-\ell-4+H(\ell)`$ for $`n\ge3`$, monotone; 0 at n=2 |
|  | u2 | $`2n-1`$ for $`n\ge4`$ [B2Lower, ThresholdLower] | $`3n+o(n)`$ (in fact $`3n+O(\log n)`$) [Uniform]; explicitly $`3n-\ell-4+H(\ell)`$ for $`n\ge3`$, monotone; 0 at n=2 |
| $`\mathrm{THR_4}`$ | b2 | $`2n-1`$ for $`n\ge5`$ [B2Lower] | $`3.5n+\sqrt n+3\,2^{-2/3}n^{1/3}+O(n^{5/18})`$ [Uniform], bootstrapped joint multipartite circuit |
|  | u2 | $`2n+1`$ for $`n\ge7`$ [ThresholdLower] | $`4n+(2+\sqrt2)\sqrt n+\frac{3}{2^{1/3}(2^{1/3}-1)}n^{1/3}+O(n^{5/18})`$ [Uniform], bootstrapped pairing and joint multipartite circuit; explicit integer bound $`\mathcal B_4(n)`$ [Uniform] |
| $`\mathrm{EXACT_2}`$ | b2 | $`2n-1`$ for $`n\ge5`$ [B2Lower] | $`3n+o(n)`$ (in fact $`3n+O(\log n)`$) [Uniform]; explicitly $`\min\{3n+2\ell-9,\ 3n-\ell-3+H(\ell)\}`$ for $`n\ge3`$; 1 at n=2 |
|  | u2 | $`2n+1`$ for $`n\ge4`$ [ThresholdLower] | $`3n+o(n)`$ (in fact $`3n+O(\log n)`$) [Uniform]; explicitly $`\min\{3n+2\ell-7,\ 3n-\ell-3+H(\ell)\}`$ for $`n\ge3`$; 1 at n=2 |
| $`\mathrm{EXACT_3}`$ | b2 | $`2n-1`$ for $`n\ge4`$ [B2Lower] | $`3.5n+\sqrt n+3\,2^{-2/3}n^{1/3}+O(n^{5/18})`$ [Uniform], bootstrapped joint multipartite circuit |
|  | u2 | $`2n+3`$ for $`n\ge6`$ [ThresholdLower] | $`4n+(2+\sqrt2)\sqrt n+\frac{3}{2^{1/3}(2^{1/3}-1)}n^{1/3}+O(n^{5/18})`$ [Uniform], bootstrapped pairing and joint multipartite circuit; explicit integer bound $`\mathcal B_4(n)+1`$ [Uniform] |
| $`\mathrm{AOX}`$ | b2 | $`2n-2`$ for $`n\ge1`$ (gate elimination on AND and XOR [AOX]) | $`\lfloor5n/2\rfloor-2+[n\text{ odd}]`$ for $`n\ge2`$ (adjacent XORs [AOX]) |
|  | u2 | $`3n-3`$ [Sc76], from the XOR output | $`4n-5+[n\text{ odd}]`$ for $`n\ge2`$ (pairs and (AND, OR, XOR) triples [AOX]) |

These bounds determine the exact complexity of MOD3 and MOD4 in B2 and the
leading coefficient for THR2 in both bases (2). In the other rows a gap remains.
An empirical fit to stored circuits cannot close such a gap or supply a
lower bound, even if it matches every observed size exactly.

Notes.

* $`m = \lceil \log_2(n+1) \rceil`$ is the number of outputs of $`\mathrm{SUM}`$
  and $`p=\mathrm{popcount}(n)`$. For MAJ, $`z=\nu_2(\lfloor n/2\rfloor+1)`$
  counts the trailing zero bits of its comparison threshold, and
  $`v=\nu_2(n)`$ counts the trailing zero bits of n itself.
  In the B2 SUM and MAJ bounds, $`e=1`$ when the first two binary digits
  of n are 10, and $`e=0`$ otherwise. In the B2 SUM and SORT bounds,
  $`d_{10}\ge e`$ is the number of occurrences of the digits 10 in the
  binary representation of n (for example, $`d_{10}=3`$ for $`n=42=101010_2`$).
  [GKL25] proves $`4.5n - 2m`$ more generally, for adding $`n`$ bits of arbitrary
  weights into $`m`$ **nonconstant** output bits; identically zero positions
  are excluded.  [DKKY10] proves $`4.5n + o(n)`$ for every
  symmetric function (and $`3n + O(1)`$ for $`\mathrm{MOD}_3`$, first shown in
  [KKY09]).
  For equally weighted inputs, counting the known MDFA/Stockmeyer blocks
  more closely gives $`4n+\lfloor n/2\rfloor-2m-2p-e`$ for SUM [Uniform].
  A column with an odd number of at least three tokens and no ordinary bit
  can be opened with a one-gate Stockmeyer block (z=0) instead of being
  closed with a four-gate one; its first MDFA then costs 8 rather than 6
  gates, a net saving of one. Such columns correspond to the occurrences of
  10 in the binary form of n below the leading pair, which gives
  $`4n+\lfloor n/2\rfloor-2m-2p-d_{10}`$ [Uniform]. This equals every stored
  SUM/B2 size for $`2\le n\le63`$ and $`n=127`$, and improved 21 of them
  (see [sum_columns.md](util/sum_columns.md)).
  Omitting its unused low outputs gives the MAJ/B2 bound
  $`4n+\lfloor n/2\rfloor-m-2p-2z-e-1`$ for $`n\ge3`$.
  A carry-only MDFA offset construction also gives
  $`4n+\lfloor n/2\rfloor-5p-3v+1`$. A six-gate shared carry terminal
  saves another $`2(m-p-v)`$ gates, and a five-gate final predicate saves
  one gate at powers of two. A seven-gate final predicate saves two more
  when the leading bits are 10 and n is not a power of two. This proves
  the displayed refined bound
  $`4n+\lfloor n/2\rfloor-2m-3p-v+1+[p=1]-2e`$ for every $`n\ge2`$.
  Consequently MAJ/B2 is at most $`\lfloor9n/2\rfloor-2m-5`$ for every
  $`n\ge3`$. At $`n=2^q`$, $`q\ge1`$, the precise bound is $`4.5n-3m-2`$.
  These refinements leave the leading coefficient 4.5 unchanged.
* [St77] proves $`2.5n - O(1)`$ for $`\mathrm{MOD}_k`$ for every fixed $`k \ge 3`$, and for
  $`\mathrm{MOD}_4`$ this is tight.  For $`\mathrm{THR}_k = [s \ge k]`$ it gives
  $`2n + \min\{k, n - k\} - O(1)`$ (as quoted in [Se26]), hence $`2.5n - O(1)`$
  for $`\mathrm{MAJ}`$ and $`2n - O(1)`$ for constant $`k`$.  For the components of
  $`\mathrm{SUM}`$ except the lowest and a few of the highest it gives
  $`2.5n - O(1)`$ [Se26].
* [Sc74] proves $`2n - 3`$ for every symmetric function of $`n \ge 2`$ variables
  except eight simple ones (as quoted by Paterson, *Astérisque* 38–39, 1976).
* [Zw91] proves $`4n - O(1)`$ over u2 for every symmetric function whose value
  vector $`(f(0), \dots, f(n))`$ has neither long constant nor long alternating
  runs; this includes $`\mathrm{MOD}_k`$ for fixed $`k \ge 3`$ and the function
  $`[s \bmod 4 \in \{2, 3\}]`$, which is the output $`s_1`$ of $`\mathrm{SUM}`$.
  Section 4 gives $`5n-7`$ for MOD4 when $`n\ge3`$ is odd; padding one input
  with 0 gives $`5n-2`$ for even $`n\ge2`$.
  The general U2 bound $`7n+o(n)`$ instead follows from SUM followed by an
  $`O(2^m/m)=o(n)`$ circuit for the final function of the sum bits.
* The full-/half-adder construction uses $`n-m`$ full adders and $`m-p`$ half
  adders. Their U2 costs are 7 and 3, giving $`7n-4m-3p`$. Comparing
  $`m`$ sum bits with the MAJ threshold ignores its $`z`$ trailing zeros and costs
  at most $`m-z-1`$ AND/OR gates [Uniform]. The displayed MAJ bounds also
  use the savings from omitting unused low outputs.
  In U2 the unused low sum outputs can also be omitted: replace the final
  adder in each such column by a carry-only AND or majority-of-three.
  This saves another $`2z+\mathrm{popcount}(n\bmod2^z)`$ gates. A carry-only
  offset construction further sharpens MAJ/U2 to $`7n-3m-7p-3v+3`$ for
  every n>=2 [Uniform]. Its integer recurrence simplifies to that closed
  formula: for $`n=2^m-1`$ it is $`7n-10m+3`$, and for $`n=2^q`$, where
  m=q+1, it is $`7n-6m-1`$. The leading coefficient remains 7.
  A binary-to-unary decoder was previously bounded by
  $`2n+O(\sqrt n)`$ AND/OR gates [Se26]. A bounded-word recursion now
  gives at most $`2n-m-p`$ gates on the domain $`0,\ldots,n`$ [Uniform].
  OR the highest word bit into every lower bit for the lower thresholds;
  AND it into the relevant lower bits for the upper thresholds and
  recurse. Together with SUM this proves the displayed SORT bounds
  $`6n+\lfloor n/2\rfloor-3m-3p-d_{10}`$ over B2 and $`9n-5m-4p`$ over U2,
  for every $`n\ge2`$. The leading coefficients 6.5 and 9 are unchanged;
  the former positive square-root remainder is replaced by logarithmic
  savings. The induction, generator and exact verification are in
  [uniform_sort.md](util/uniform_sort.md) and
  [uniform_sort.py](util/uniform_sort.py). Literature novelty is not established.
* For EXACT2 and THR3, put $`\ell=\lceil\log_2 n\rceil`$ and let
  $`H(r)`$ be the smaller of $`\max(0,3r-4)`$ and the explicit joint OR/THR2
  multipartite bound in [uniform_multipartite.md](util/uniform_multipartite.md).
  Its asymptotic envelope is $`2r+\sqrt{2r}+O(r^{1/3})`$.
  Collect the OR of the pair ANDs at every level of the OR-pairing tree.
  THR2 of the original inputs is OR of these $`\ell`$ collision flags;
  THR3 is THR2 of them, so EXACT2 is EXACT1 of them. The front costs
  at most $`3n-\ell-4`$ gates. Processing the flags together proves
  $`3n+\ell+\sqrt{2\ell}+O(\ell^{1/3})`$ for both EXACT2 and THR3 in
  both bases, improving EXACT2's previous logarithmic coefficient 2 to 1.
  The integer bound in the table applies to every n, including rounding;
  the earlier EXACT2 bound is retained when smaller. The leading
  coefficient remains 3. Proof and generator:
  [uniform_collision.md](util/uniform_collision.md),
  [uniform_collision.py](util/uniform_collision.py). Literature novelty is not established.
  Restoring the omitted root OR also computes THR1, THR2 and THR3 jointly
  within $`3n-\ell-3+H(\ell)`$ for every $`n\ge2`$; two further gates give the
  four disjoint weight classes 0, 1, 2 and at least 3. See the
  [joint-prefix generator](util/uniform_collision_prefix.py).
* Batching also gives a smaller all-n integer bound $`\mathcal B_4(n)`$
  for THR4/U2, and $`\mathcal B_4(n)+1`$ for EXACT3/U2. At pairing level i,
  retain $`A_i=\mathrm{OR}(\text{pair ANDs})`$ and
  $`B_i=\mathrm{THR2}(\text{pair ANDs})`$. Then
  $`T_4(x)=\mathrm{THR3}(A_1,\ldots,A_\ell)\lor\bigvee_iB_i`$, and
  EXACT3 is EXACT2 of the A flags, AND the negation of the OR of the B flags.
  Relative to the previous multipartite integer recurrence, the new bound
  saves at least $`2\ell+d-H(d)`$ gates for every n>=5, where
  $`d=\lceil\log_2\ell\rceil`$. This is $`2\log_2 n-O(\log\log n)`$;
  the leading coefficient 4 and its square-root/cube-root terms are unchanged.
  The full integer formula, rounding proof and generator are in
  [uniform_collision_four.md](util/uniform_collision_four.md) and
  [uniform_collision_four.py](util/uniform_collision_four.py).
  The comparison concerns upper recurrences, with no optimality or
  literature novelty claim.
* The B2 EXACT lower bounds exclude the AND-function cases: EXACT2 on two
  inputs costs 1 and EXACT3 on three inputs costs 2. The displayed stronger
  bound $`2n-1`$ for EXACT2 starts at $`n\ge5`$; its costs at n=3,4 are 4,6.
  For EXACT3 the bound already holds at n=4 [B2Lower].
* The earlier B2 lower bound $`3n-6`$ for $`\mathrm{SORT}`$ combines $`2n - 3`$ for each output
  except the minimum and the maximum [KM65] with
  $`C(f_1, \dots, f_k) \ge \min_i C(f_i) + k - 1`$ [LS73], as done in [Se26].
  Over U2, the entire sorted output distinguishes every input weight.
  A vector version of Zwick's gate-elimination argument removes at least
  four gates per fixed input until two inputs remain, proving $`4n-6`$
  for SORT and $`4n-5`$ for SUM, for every $`n\ge2`$ [Lower]. The two-input
  terminal costs at least two gates for SORT and three for SUM (its
  parity output needs three U2 gates). This raises the SORT/U2 leading
  lower coefficient from 3 to 4. An independent reduction from sparse
  sorted outputs to a square-wave function gives $`4n-O(\sqrt n)`$
  directly from [Zw91]. Neither argument strengthens the B2 coefficient.
  Over B2, a separate restriction argument deletes at least three gates
  per input: two successors of a first-level input and, when needed,
  an extreme output that becomes constant. With the certified four-input
  terminal cost 10, this gives $`3n-2`$ for every $`n\ge4`$ [B2Lower].
  The costs for n=2,3 are 2,6; the leading coefficient remains 3.
* Over B2, every symmetric function except constants, AND, OR, parity
  and their complements permits at least two gate deletions when an input
  is fixed to either prescribed value. For interior thresholds, finish
  at THR2 or THR3 on four inputs, both of cost 7. For interior exact
  weights with $`n\ge5`$, choose restrictions finishing at EXACT1 or EXACT3
  on four inputs, also of cost 7. This proves $`2n-1`$ for both families
  in the displayed domains [B2Lower]. The finite terminal lower bounds
  have independently checked LRAT certificates. These are improvements
  to constant terms; their leading coefficients remain 2.
* For MAJ/U2, combining Zwick's elimination lemma with a restriction to a
  prescribed value raises the lower coefficient from 2.5 to 3:
  $`C_{U_2}(\mathrm{MAJ}_n)\ge3n-6-[n\text{ even}]`$ for $`n\ge3`$.
  With the potential $`P(C)=|C|-d_1(C)`$, one freely chosen restriction
  decreases P by at least 4; a second, complementary restriction decreases
  it by at least 2 and restores the majority threshold on two fewer inputs.
  More generally, [ThresholdLower] proves
  $`C_{U_2}(\mathrm{THR}_n^k)\ge2n+2\min\{k,n-k+1\}-7`$
  for $`2\le k\le n-1`$, and
  $`C_{U_2}(\mathrm{EXACT}_n^k)\ge2n+2\min\{k,n-k\}-3`$
  for $`1\le k\le n-1`$. The fixed-threshold and fixed-exact-weight lower
  coefficients remain 2. These bounds do not apply to B2.
* [Du84] gives $`\mathrm{THR}_k \le kn + o(n)`$ for $`2 \le k \le 4`$ (as quoted in
  [KPS22]).  [Se20] works with AND and OR gates only (monotone circuits, a
  special case of u2): $`2n + \Theta(\sqrt n)`$ for $`\mathrm{THR}_2`$ (upper and
  lower bound), $`3n + O(\log n)`$ for $`\mathrm{THR}_3`$, and
  $`2 \log_2 k \cdot n + o(n)`$ for every constant $`k`$.  Monotone lower bounds
  do not apply to u2.  [KPS22] gives
  $`(4.5 - 2^{2 - \lceil \log_2 k \rceil}) n + o(n)`$ over b2 for constant
  $`k \ge 4`$.
* [Repo] gives joint THR1--THR4 and EXACT0--EXACT3 circuits of size
  $`3.5n+O(\sqrt n)`$ in B2 and $`4.5n+O(\sqrt n)`$ in U2. A full-adder
  column yields $`s=p_0+2G`$. Compute $`q=[G\ge1]`$ and $`r=[G\ge2]`$
  jointly by the grid construction; then EXACT2 is
  $`\neg p_0\land q\land\neg r`$ and EXACT3 is $`p_0\land q\land\neg r`$.
* [Uniform] jointly computes THR2 and THR3 by pairing, giving EXACT2
  at most $`3n+2\lceil\log_2 n\rceil-7`$ gates for every $`n\ge2`$ in both bases.
  In B2, using $`(T_2(u)\mathbin{\mathrm{xor}}T_1(a))\land\neg T_3(u)`$
  as the final predicate sharpens this to
  $`3n+2\lceil\log_2 n\rceil-9`$ for every $`n\ge3`$ (one AND at n=2).
  It improves the stored B2 circuits at n=31,32,50 by one gate each.
  Pairing with a joint OR/THR2 grid gives EXACT3/U2 and joint THR1--THR4
  at most $`4n+O(\sqrt n)`$ gates. A fully explicit EXACT3 envelope is
  $`4n+20\sqrt n+1`$. The proof and integer size recurrences cover every $`n`$;
  the generators also improve four stored EXACT2/U2 circuits.
  Retaining the auxiliary OR in the multipartite construction [KPS26]
  sharpens EXACT3/U2 and joint THR1--THR4 to
  $`4n+(2+\sqrt2)\sqrt n+O(n^{1/3})`$. With a full-adder column it gives
  EXACT3/B2 and THR4/B2 at most $`3.5n+\sqrt n+O(n^{1/3})`$.
  These improve sublinear terms; the leading coefficients are unchanged.
  Bootstrapping the same integer recurrence, with
  $`p=\max(3,\lfloor(n/2)^{1/6}\rfloor)`$ multipartite parts, makes the
  next term explicit: joint OR/THR2 costs at most
  $`2n+\sqrt{2n}+3\,2^{-1/3}n^{1/3}+O(n^{5/18})`$.
  Consequently EXACT3/B2 and THR4/B2 cost at most
  $`3.5n+\sqrt n+3\,2^{-2/3}n^{1/3}+O(n^{5/18})`$;
  the corresponding U2 bound is
  $`4n+(2+\sqrt2)\sqrt n+ \frac{3}{2^{1/3}(2^{1/3}-1)}n^{1/3}+O(n^{5/18})`$.
  These further terms follow from the all-n recurrence in
  [util/uniform_multipartite.md](util/uniform_multipartite.md).
  The expansion can also be taken to a growing depth with a uniform error:
  put $`\alpha_j=1/4+1/(12\cdot3^j)`$ and
  $`R(n)=\lfloor\log_3(\lfloor\log_2 n\rfloor+1)\rfloor`$. Then the joint
  OR/THR2 integer family satisfies
  $`F(n)\le2n+\sqrt{2n}+3\sum_{j<R(n)}(n/2)^{\alpha_j}+O(n^{1/4})`$,
  with an absolute implicit constant independent of the expansion depth.
  This strengthens the former fixed-depth remainder; it leaves the
  construction and its reported leading coefficients unchanged.
  The summable-error proof and consequences for EXACT2/3 and THR3/4 are in
  [multipartite_expansion.md](util/multipartite_expansion.md).
* AOX over B2: with $`q_i=x_i\oplus x_{i+1}`$ ($`n-1`$ gates), the AND of all
  $`\neg q_i`$ ($`n-2`$ gates) is the predicate "all inputs are equal"; one more
  gate each gives AND (with $`x_1`$) and OR (with $`\neg x_1`$), and
  $`\mathrm{XOR}=q_1\oplus q_3\oplus\dotsb`$ (with $`x_n`$ for odd $`n`$) reuses
  every other $`q_i`$, $`\lceil n/2\rceil-1`$ gates. In total
  $`\lfloor5n/2\rfloor-2+[n\text{ odd}]`$ [AOX], an all-n version of the
  pairing sketch (XORs of pairs, an AND tree for equality, $`n/2`$ more XORs).
  Over U2, a pair costs three gates, $`a\land b`$, $`a\lor b`$ and
  $`(a\lor b)\land\neg(a\land b)`$, giving its AND, OR and XOR; two (AND, OR,
  XOR) triples merge with $`1+1+3`$ gates, so $`4n-5+[n\text{ odd}]`$ [AOX].
  Exact synthesis shows these sizes are optimal for $`n\le4`$ in B2 and
  $`n\le3`$ in U2. A chain whose two-wire state records "all zero / all one /
  mixed with parity 0 / 1" (in any of the three bijective encodings) needs at
  least 6 B2 or 10 U2 gates per two inputs, and a three-wire (AND, OR, XOR)
  state needs 8 U2 gates per two inputs; neither beats the constructions.
  Over U2 the XOR output alone requires $`3(n-1)`$ gates [Sc76].
* AOX over B2 needs at least $`2n-2`$ gates, already for the pair
  (AND, XOR), by gate elimination [AOX]. Take a gate whose two inputs are
  variables $`x_i,x_j`$. If both had out-degree 1, the circuit would see
  $`(x_i,x_j)`$ only through one bit, but with all other inputs set to 1 the
  weights 0, 1 and 2 of $`(x_i,x_j)`$ give three different (AND, XOR) values.
  So one of them, say $`x_i`$, has out-degree at least 2. Substituting
  $`x_i=1`$ makes both its successors degenerate, removing two gates, and
  leaves AND and the negated XOR of the other $`n-1`$ inputs. Induction from
  $`n=1`$ (zero gates) gives $`2n-2`$; the same holds for (OR, XOR) with $`x_i=0`$.
* [KKY09] builds $`\mathrm{MOD}_3`$ from a chain of blocks, each adding 2 inputs
  to a 2-wire encoding of $`s \bmod 3`$ with 11 u2 gates (and 3 inputs with
  9 b2 gates). The stored transitions `MID1_-012_0121` and `MID1_0121_-012`
  process two inputs with 11 gates. The 3-gate `IN2_-012` and free
  `OUT0_-012` close the cycle, proving coefficient $`11/2`$ with bounded padding.
  `util/chain.py` searches such chains with optimized ends; their observed
  sizes for $`7 \le n \le 63`$ are listed below.
* Knuth's conjecture [Kn15] on the exact B2 complexity of counting modulo 3
  is proved in [KCKG26]:
  $`C(\mathrm{MOD}_n^{3,r}) = 3n - 5 - [(n + r) \equiv 0 \pmod 3]`$
  for every $`n \ge 3`$ and every residue $`r`$ (the size is 1 at $`n=2`$).
  The previous matching upper bound is [KPS22]. The proof is formalized
  in Lean 4, including both bounds; the preprint has not been peer reviewed.
  The formal model allows all 16 binary functions, free constants and a
  free output phase. Free internal NOT and BUFF gates in our convention
  can be eliminated by absorbing input negations into the receiving truth
  tables. All stored B2 circuits for $`r=0`$ attain the exact bound.
  The earlier exact small cases (including 13 gates for $`n=6`$, $`r=1,2`$,
  and 15 for $`n=7`$, $`r=2`$ [CV26]) preceded the general theorem.
  The theorem does not establish optimality of the stored U2 circuits.
* [Ko26] proves $`C(\mathrm{MOD}_n^{4,r}) = \lfloor 5n/2 \rfloor - 3 - [n \equiv 2r \pmod 4]`$
  over B2 for $`n \ge 5`$ and every $`r`$. The proof is also formalized in Lean 4;
  the preprint has not been peer reviewed. All stored B2 circuits for $`r=0`$
  and $`n \ge 5`$ attain this bound.
* SUM/B2 from MOD3 and MOD4. As $`2^j \equiv (-1)^j \pmod 3`$,
  $`[s \equiv r \pmod 3] = \mathrm{MOD}_m^{3,r'}(s_0, \neg s_1, s_2, \neg s_3, \dots)`$
  with $`r' = r + \lfloor m/2 \rfloor`$. Appending this circuit to a SUM
  circuit gives $`C(\mathrm{SUM}_n) \ge C(\mathrm{MOD}_n^{3,r}) - C(\mathrm{MOD}_m^{3,r'})`$;
  [KCKG26] with the best $`r`$ gives the table bound (coefficient 3 instead
  of 2.5 [St77, Se26]). As $`[s \equiv r \pmod 4]`$ is one AND of literals
  of $`s_0, s_1`$, [Ko26] gives $`\lfloor 5n/2 \rfloor - 4`$ for $`n \ge 5`$;
  this is at least as large for $`n \le 22`$, $`n \ne 21`$.
* The last weight-one block of the stored $`\mathrm{SUM}_{63}`$/B2 circuit adds one bit and
  three encoded pairs, and outputs one sum bit, one carry bit and one encoded
  carry pair, in 12 gates (the cost of an MDFA plus a Stockmeyer block).
  These 12 gates are optimal even for the relation that allows any outputs
  with the right total [WC26]. The package reconstructs all 1,983 SAT instances
  and documents the proof checks, including rechecks of 13 retained 11-gate
  proofs. The authors have since published DRAT proofs for
  [all 284 cases with 0–10 gates](https://github.com/kazooie64/circuit-lower-bounds/releases/tag/p2-proofs-0-10).
  The [first release for 11 gates](https://github.com/kazooie64/circuit-lower-bounds/releases/tag/p2-proofs-11-part1)
  covers 327 of the 1,699 cases, with more in [later releases](https://github.com/kazooie64/circuit-lower-bounds/releases).
  The original checks for 873 of the 11-gate cases
  used LRAT streams that were not saved. The work is not peer reviewed and
  gives no lower bound for $`\mathrm{SUM}`$ itself.
* For comparison, known lower bounds for general explicit functions include $`3.1n - o(n)`$ over b2 [LY22] (before that, $`(3 + 1/86)n - o(n)`$
  [FGHK16]) and $`5n - o(n)`$ over u2 [IM02] (before that, $`4.5n - o(n)`$
  [LR01]). These functions are not symmetric. Apart from MOD3 in B2
  (coefficient 3 [KCKG26]), the listed bounds give no leading lower
  coefficient above 2.5 in B2 or 4 in U2 for a **single-output**
  symmetric function; the multi-output operators SUM (from MOD3) and
  SORT [B2Lower] reach 3 in B2.
* Exact values are the **bold** entries of [Sizes](#sizes)
  (SAT-based exact synthesis or matching lower bounds [B2Lower, Kn15, KCKG26, Ko26]).
  The repeatable numeric and small-instance SAT audit is
  [util/audit_readme.py](util/audit_readme.py); its latest results are in
  [util/data/readme_audit.json](util/data/readme_audit.json).

References.

* [CV26] Claude (Anthropic), with Ko Vial. size(MOD3^1_6) = size(MOD3^2_6) = 13 over B2. Lean 4 proof and reproduction package, 2026. [github.com/wevial/mod3-6-circuit-size](https://github.com/wevial/mod3-6-circuit-size)
* [DKKY10] E. Demenkov, A. Kojevnikov, A. S. Kulikov, G. Yaroslavtsev. New upper bounds on the Boolean circuit complexity of symmetric functions. *Inf. Process. Lett.* 110(7):264–267, 2010. [doi:10.1016/j.ipl.2010.01.007](https://doi.org/10.1016/j.ipl.2010.01.007)
* [Du84] P. E. Dunne. *Techniques for the analysis of monotone Boolean networks.* PhD thesis, University of Warwick, 1984.
* [FGHK16] M. G. Find, A. Golovnev, E. A. Hirsch, A. S. Kulikov. A better-than-3n lower bound for the circuit complexity of an explicit function. *FOCS 2016*, 89–98. [doi:10.1109/FOCS.2016.19](https://doi.org/10.1109/FOCS.2016.19)
* [GKL25] M. Goncharov, A. S. Kulikov, G. Levtsov. Smaller circuits for bit addition. 2025. [arXiv:2509.13966](https://arxiv.org/abs/2509.13966)
* [IM02] K. Iwama, H. Morizumi. An explicit lower bound of 5n − o(n) for Boolean circuits. *MFCS 2002*, LNCS 2420, 353–364.
* [KM65] B. M. Kloss, V. A. Malyshev. Complexity bounds for some classes of functions. *Vestnik Moskov. Univ. Ser. 1 Mat. Mekh.* (4):44–51, 1965 (in Russian).
* [KKY09] A. Kojevnikov, A. S. Kulikov, G. Yaroslavtsev. Finding efficient circuits using SAT-solvers. *SAT 2009*, LNCS 5584, 32–44. [doi:10.1007/978-3-642-02777-2_5](https://doi.org/10.1007/978-3-642-02777-2_5)
* [KCKG26] A. Kojevnikov, N. Chukhin, A. S. Kulikov, A. Golovnev. Knuth's conjecture on the gate complexity of MOD 3. Preprint, version 0.1.0, 2026. [doi:10.5281/zenodo.25577356](https://doi.org/10.5281/zenodo.25577356), [hexagon:2612.06711](https://hexagonmath.org/2612.06711v1), [Lean release v0.1.0](https://github.com/aristk/knuth-conjecture/releases/tag/v0.1.0), [independent build and axiom audit](https://shoal.club/shoal/p-vs-np/issues/13#issuecomment-127023).
* [Kn15] D. E. Knuth. *The Art of Computer Programming, Vol. 4, Fascicle 6: Satisfiability.* Addison-Wesley, 2015.
* [Ko26] A. Kojevnikov. The exact circuit size of modulo-four predicates. Preprint, version 0.1.0, 2026. [doi:10.5281/zenodo.25651784](https://doi.org/10.5281/zenodo.25651784), [hexagon:2612.08315](https://hexagonmath.org/2612.08315v1). Lean 4 proof: [github.com/aristk/mod4b2](https://github.com/aristk/mod4b2)
* [KPS22] A. S. Kulikov, D. Pechenev, N. Slezkin. SAT-based circuit local improvement. *MFCS 2022*, LIPIcs 241, 67:1–67:15. [arXiv:2102.12579](https://arxiv.org/abs/2102.12579)
* [KPS26] A. Krapivin, B. Przybocki, B. Subercaseaux. Near-Optimal Encodings of Cardinality Constraints. 2026. [arXiv:2603.28954](https://arxiv.org/abs/2603.28954), Theorem 6.
* [LR01] O. Lachish, R. Raz. Explicit lower bound of 4.5n − o(n) for Boolean circuits. *STOC 2001*, 399–408.
* [LS73] E. A. Lamagna, J. E. Savage. On the logical complexity of symmetric switching functions in monotone and complete bases. Tech. report, Brown University, 1973.
* [LY22] J. Li, T. Yang. 3.1n − o(n) circuit lower bounds for explicit functions. *STOC 2022*. [ECCC TR21-023](https://eccc.weizmann.ac.il/report/2021/023/)
* [Sc74] C. P. Schnorr. Zwei lineare untere Schranken für die Komplexität Boolescher Funktionen. *Computing* 13:155–171, 1974.
* [Sc76] C. P. Schnorr. The combinational complexity of equivalence. *Theoret. Comput. Sci.* 1(4):289–295, 1976.
* [Se20] I. S. Sergeev. On the complexity of monotone circuits for threshold symmetric Boolean functions. *Diskret. Mat.* 32(1):81–109, 2020; *Discrete Math. Appl.* 31(5):345–366, 2021. [doi:10.4213/dm1547](https://doi.org/10.4213/dm1547)
* [Se26] I. S. Sergeev. Complexity of basic Boolean operators for digital circuit design. 2026. [arXiv:2603.24319](https://arxiv.org/abs/2603.24319)
* [St77] L. J. Stockmeyer. On the combinational complexity of certain symmetric Boolean functions. *Math. Systems Theory* 10:323–336, 1977. [doi:10.1007/BF01683282](https://doi.org/10.1007/BF01683282)
* [WC26] Zachary Wilson (Prompt Solutions LLC), with Claude and a local open-weights model. A 12-gate lower bound for a block of the SUM_63 circuit over B2. Reproduction package, 2026. [github.com/kazooie64/circuit-lower-bounds](https://github.com/kazooie64/circuit-lower-bounds)
* [Zw91] U. Zwick. A 4n lower bound on the combinational complexity of certain symmetric Boolean functions over the basis of unate dyadic Boolean functions. *SIAM J. Comput.* 20(3):499–505, 1991. [doi:10.1137/0220032](https://doi.org/10.1137/0220032)

* [Uniform] Uniform constructions and proofs: [util/uniform_bounds.md](util/uniform_bounds.md), [generator](util/uniform_bounds.py), [checked block certificates](util/data/uniform_bounds.json); [sharper multipartite remainders](util/uniform_multipartite.md), [generator](util/uniform_multipartite.py), [checks](util/data/uniform_multipartite.json); [partial sums and majority](util/partial_sum.md), [generator](util/partial_sum.py), [checks](util/data/partial_sum.json); [MDFA popcount and unused-output savings](util/mdfa_bounds.md), [generator](util/mdfa_bounds.py), [checks](util/data/mdfa_bounds.json); [MDFA carry-only offsets](util/mdfa_offset.md), [generator](util/mdfa_offset.py), [checks](util/data/mdfa_offset.json); [refined carry and threshold terminals](util/mdfa_terminals.md), [generator](util/mdfa_terminals.py), [checks](util/data/mdfa_terminals.json); [Stockmeyer-opened MDFA columns for SUM](util/sum_columns.md), [generator](util/sum_columns.py), [checks](util/data/sum_columns.json). Literature novelty is not claimed.

* [AOX] AOX constructions and searches: [util/aox.py](util/aox.py), [util/aox_chain.py](util/aox_chain.py). Literature novelty is not claimed.

* [Repo] Constructive deductions and exact verification: [util/consequences.py](util/consequences.py), [results](util/data/consequences_20261209.json). Literature novelty is not claimed.

* [Lower] Lower-bound deductions: [vector gate elimination and independent square-wave reduction](util/lower_bounds.md), [transformation checks](util/lower_bounds.py), [BDD verification results](util/data/lower_bounds.json). These improve the repository's table; literature novelty is not claimed.

* [ThresholdLower] Lower-bound deductions for [majority, thresholds and exact weights over U2](util/threshold_lower_bounds.md), [verification script](util/threshold_lower_bounds.py), [BDD verification results](util/data/threshold_lower_bounds.json). These improve the repository's table; literature novelty is not claimed.

* [B2Lower] [Constant-term improvements for SORT, thresholds and exact weights over B2](util/b2_lower_bounds.md), [certificate generation and BDD checks](util/b2_lower_bounds.py), [independent LRAT checker](util/check_lrat.py), [verification report](util/data/b2_lower_bounds.json). Leading coefficients are unchanged; literature novelty is not claimed.

The source-by-source audit, including secondary-source checks, is recorded
in [util/data/bounds.json](util/data/bounds.json).

## Contributing

Any improvement is welcome!  If you have a smaller circuit for any function,
$`n`$ and basis, please open a pull request that replaces the file (with the new
size in its name).  Please run `python util/verify.py <file>` first: it checks
the circuit on all $`2^n`$ inputs and checks the size in the file name.

## Plots

Red and green points are the **stored upper bounds**; green ones are proved
optimal (by SAT solvers or by a matching lower bound, the **bold** entries
of [Sizes](#sizes)). For every $`n`$, the two gray
points are the explicit lower and upper bounds from
[Known bounds](#known-bounds), computed by
[util/known_bounds.py](util/known_bounds.py). Where only $`cn-O(1)`$ is
known, the plots use a weaker bound with an explicit constant: for MAJ/B2
Stockmeyer's $`2n+\min\{k,n-k\}-5`$ as quoted in [Se26]; for MOD3/U2 and
MOD4/U2 Theorem 3.3 of [Zw91], $`4n-13`$ and $`4n-17`$. For SUM/B2 the lower
points are the largest of the MOD3 and MOD4 bounds from the notes and, for
$`n \le 5`$, the bounds for its top output $`\mathrm{THR}_{2^{m-1}}`$.
For MOD3/B2, and for MOD4/B2 with $`n\ge5`$,
the lower and upper points coincide at the exact sizes [KCKG26, Ko26],
including the green stored points; for MOD4/B2 with $`n\le4`$ the lower points
use $`2n-3`$ [Sc74]. Asymptotic upper bounds are drawn by their integer
recurrences. Every B2 lower bound is drawn for U2 too, and every U2 upper
bound for B2, whichever is better. Neither an exact fit nor an
estimated coefficient establishes an exact complexity or its asymptotic
coefficient. The old AICc fit suggested 3.77 for EXACT3/B2, although a
construction proves upper coefficient 3.5; its 2.70 for THR3/B2 is likewise
not evidence of a construction beating 3.

[util/forecast.py](util/forecast.py) forecasts the continuation of stored
sizes. It fits $`an+d`$ with logarithmic, square-root, cube-root, popcount and
small residue corrections. Candidate slopes include values suggested by
constructions and simple patterns. Models are selected by predicting the
next eight sizes after training through 23, 31, 39, 47, and 55.
These fits are no longer drawn. The table compares the coefficients of $`n`$:
**lower** and **upper** come from [Known bounds](#known-bounds), and
**predicted** is the coefficient of the fitted model, rounded to four
decimal places. There is one row per function and basis. The fitted
coefficient need not lie between the proved lower and upper coefficients.

The **whole selection procedure** is evaluated on outer held-out blocks
24--31, 32--47 and 48--63. Model selection never uses the corresponding
outer test values. The first fold falls back to AICc because there is
insufficient inner validation data.

These are retrospective backtests, not guarantees of future accuracy.
They describe similar constructions and search effort; new constructions
may change the sequence. A prediction at a new $`n`$ is not itself a verified
upper bound.
The new method improves average error across the 22 sequences but does not
win on every sequence. Both methods' mean absolute errors in gates,
predictions at 64, 80 and 96,
all held-out predictions, and sensitivity ranges across competitive models
are in [util/data/coefficients.json](util/data/coefficients.json).
Sensitivity ranges are not confidence intervals. Running util/plot.py
redraws plots and recomputes these data.

| function | basis | lower | predicted | upper |
|---|---|---:|---:|---:|
| majority | B2 | 2.5 | 4.5 | 4.5 |
|  | U2 | 3 | 7 | 7 |
| mod3 | B2 | 3 | 3 | 3 |
|  | U2 | 4 | 5.5 | 5.5 |
| mod4 | B2 | 2.5 | 2.5 | 2.5 |
|  | U2 | 4 | 5 | 5 |
| sort | B2 | 3 | 6.5 | 6.5 |
|  | U2 | 4 | 9 | 9 |
| sum | B2 | 3 | 4.5 | 4.5 |
|  | U2 | 4 | 7 | 7 |
| threshold2 | B2 | 2 | 2 | 2 |
|  | U2 | 2 | 2.2012 | 2 |
| threshold3 | B2 | 2 | 3 | 3 |
|  | U2 | 2 | 3 | 3 |
| threshold4 | B2 | 2 | 2.6383 | 3.5 |
|  | U2 | 2 | 2.6915 | 4 |
| exact2 | B2 | 2 | 3 | 3 |
|  | U2 | 2 | 3 | 3 |
| exact3 | B2 | 2 | 3.4812 | 3.5 |
|  | U2 | 2 | 4 | 4 |
| aox | B2 | 2 | 2.5 | 2.5 |
|  | U2 | 3 | 4 | 4 |

Several sequences have exact descriptions **on the observed range**:

| stored sizes | formula | matching range |
|---|---|---|
| SUM / U2 | $`7n-4m-3p`$ | $`2\le n\le63`$ |
| MOD3 / B2 | $`3n-5-[3\mid n]`$ | $`2\le n\le63`$ |
| MOD3 / U2 | $`(11n-26+[n\text{ odd}])/2`$ | $`7\le n\le63`$ |
| MOD4 / B2 | $`\lfloor5n/2\rfloor-3-[4\mid n]`$ | $`5\le n\le63`$ |
| MOD4 / U2 | $`5n-8-[n\text{ odd}]`$ | $`9\le n\le63`$ (one gate less at $`n=7,8`$) |
| AOX / B2 | $`\lfloor5n/2\rfloor-2+[n\text{ odd}]`$ | $`2\le n\le63`$ |
| AOX / U2 | $`4n-5+[n\text{ odd}]`$ | $`2\le n\le63`$ |

Both AOX formulas are the constructions of [Known bounds](#known-bounds), so they
hold for every $`n\ge2`$. The SUM formula is a constructive upper bound for every $`n`$; it does not
prove that coefficient 7 is optimal. The MOD3/B2 formula is the proved exact
complexity for all $`n\ge2`$ [KCKG26]. The MOD3/U2 and both
MOD4 formulas are constructive upper bounds over
the entire corresponding range $`n\ge7`$ or $`n\ge5`$ (for MOD4/U2 the stored
circuits for $`n=7,8`$ are one gate smaller, with 25 and 31 gates): [Uniform] verifies a
short initial chain in each residue and an insertable cycle, proving the
extension to every larger $`n`$. Both B2 formulas are optimal [KCKG26, Ko26];
for the U2 formulas optimality is open.

The former finite-range pattern MAJ/B2 $`\le4.5n-2m-4`$ now has a proof
for every $`n\ge2`$ from the refined MDFA terminals above, with the stronger
bound $`\lfloor9n/2\rfloor-2m-5`$ for every $`n\ge3`$.
The former finite-range pattern SORT/B2 $`\le6.5n-11`$ also now holds
for every $`n\ge2`$, by the bounded binary-to-unary decoder above.
For $`n\ge3`$ its more precise bound is at most $`\lfloor6.5n\rfloor-12`$;
at $`n=2`$ use the two-gate comparator. On the stored range
$`2\le n\le63`$, MAJ over U2 is at most $`7n-13`$; that last statement
remains a finite database check.
The pairing construction behind the THR4/u2 bound uses
$`u_i=x_{2i-1}\lor x_{2i}`$, $`a_i=x_{2i-1}\land x_{2i}`$ and
$`\mathrm{THR}_4(x)=T_4(u)\lor(T_3(u)\land T_1(a))\lor T_2(a)`$,
applied recursively (pad an unpaired input with 0). It and the b2
construction using full-adder carries are implemented in
`util/thr_pairs.py` and `util/thr4_carries.py`; their finite costs include
the cost of the THR2 subcircuits.

| b2 | u2 |
|---|---|
| ![majority b2](majority/majority_b2.png) | ![majority u2](majority/majority_u2.png) |
| ![mod3 b2](mod3/mod3_b2.png) | ![mod3 u2](mod3/mod3_u2.png) |
| ![mod4 b2](mod4/mod4_b2.png) | ![mod4 u2](mod4/mod4_u2.png) |
| ![sort b2](sort/sort_b2.png) | ![sort u2](sort/sort_u2.png) |
| ![sum b2](sum/sum_b2.png) | ![sum u2](sum/sum_u2.png) |
| ![threshold2 b2](threshold2/threshold2_b2.png) | ![threshold2 u2](threshold2/threshold2_u2.png) |
| ![threshold3 b2](threshold3/threshold3_b2.png) | ![threshold3 u2](threshold3/threshold3_u2.png) |
| ![threshold4 b2](threshold4/threshold4_b2.png) | ![threshold4 u2](threshold4/threshold4_u2.png) |
| ![exact2 b2](exact2/exact2_b2.png) | ![exact2 u2](exact2/exact2_u2.png) |
| ![exact3 b2](exact3/exact3_b2.png) | ![exact3 u2](exact3/exact3_u2.png) |
| ![aox b2](aox/aox_b2.png) | ![aox u2](aox/aox_u2.png) |

## Files

`<function>/<function>_<basis>_nNN_sizeS.bench`, for example
`sum/sum_b2_n05_size11.bench`.  Inputs are `x1..xn`; outputs are named as in the
table above.  The first comment lines say where the circuit comes from.
Every circuit is verified (`util/verify.py`): for n ≤ 25 by simulation on all
2^n inputs (in chunks with 64-bit words), for larger n by comparing BDDs
with the specification.

## Sizes

Each cell is `b2 / u2`. **Bold**: proven optimal by exact SAT-based
synthesis or by a matching proved lower bound [B2Lower, KCKG26, Ko26].
All MOD3/B2 entries are exact by [KCKG26] (residue 0); the entries for
n = 5 and n = 6 were already known to be exact by Knuth [Kn15] (answer to
exercise 480, §7.2.2.2 of Vol. 4B; see also [KPS22]). The MOD4/B2 entries
for n ≥ 5 are exact by [Ko26].

| n | majority | mod3 | mod4 | sort | sum | threshold2 | threshold3 | threshold4 | exact2 | exact3 | aox |
|---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 2 | **1** / **1** | **1** / **1** | **1** / **1** | **2** / **2** | **2** / **3** | **1** / **1** | – / – | – / – | **1** / **1** | – / – | **3** / **3** |
| 3 | **4** / **4** | **3** / **5** | **2** / **2** | **6** / **6** | **5** / **7** | **4** / **4** | **2** / **2** | – / – | **4** / **6** | **2** / **2** | **6** / **8** |
| 4 | **7** / **7** | **7** / **10** | **5** / **7** | **10** / **10** | **9** / 13 | **7** / **7** | **7** / **7** | **3** / **3** | **6** / **9** | **7** / **9** | **8** / **11** |
| 5 | **9** / **10** | **10** / 15 | **9** / 14 | 15 / 18 | **11** / 17 | 10 / **10** | **9** / **10** | 10 / **10** | **9** / 14 | **9** / 14 | 11 / 16 |
| 6 | 13 / 15 | **12** / 21 | **12** / 20 | 21 / 24 | 16 / 24 | 13 / 13 | 13 / 15 | 13 / 15 | 13 / 17 | **11** / 19 | 13 / 19 |
| 7 | 16 / 20 | **16** / 26 | **14** / 25 | 27 / 32 | 19 / 28 | 16 / 16 | 17 / 18 | 16 / 20 | 17 / 20 | 16 / 24 | 16 / 24 |
| 8 | 21 / 25 | **19** / 31 | **16** / 31 | 33 / 38 | 25 / 37 | 19 / 19 | 20 / 21 | 21 / 25 | 20 / 23 | 20 / 29 | 18 / 27 |
| 9 | 23 / 30 | **21** / 37 | **19** / 36 | 37 / 46 | 27 / 41 | 21 / 21 | 23 / 24 | 24 / 30 | 23 / 28 | 24 / 34 | 21 / 32 |
| 10 | 28 / 35 | **25** / 42 | **22** / 42 | 43 / 56 | 31 / 48 | 24 / 24 | 26 / 29 | 29 / 35 | 27 / 31 | 27 / 39 | 23 / 35 |
| 11 | 31 / 42 | **28** / 48 | **24** / 46 | 47 / 63 | 34 / 52 | 27 / 27 | 30 / 32 | 32 / 40 | 30 / 34 | 32 / 44 | 26 / 40 |
| 12 | 37 / 48 | **30** / 53 | **26** / 52 | 56 / 73 | 41 / 62 | 29 / 29 | 34 / 35 | 36 / 45 | 34 / 37 | 35 / 49 | 28 / 43 |
| 13 | 39 / 54 | **34** / 59 | **29** / 56 | 61 / 78 | 43 / 66 | 32 / 32 | 37 / 38 | 39 / 50 | 37 / 40 | 39 / 54 | 31 / 48 |
| 14 | 44 / 61 | **37** / 64 | **32** / 62 | 65 / 90 | 48 / 73 | 34 / 35 | 40 / 41 | 44 / 55 | 40 / 43 | 42 / 59 | 33 / 51 |
| 15 | 47 / 66 | **39** / 70 | **34** / 66 | 73 / 95 | 51 / 77 | 36 / 37 | 43 / 44 | 47 / 60 | 43 / 46 | 47 / 64 | 36 / 56 |
| 16 | 54 / 73 | **43** / 75 | **36** / 72 | 79 / 105 | 59 / 89 | 39 / 39 | 46 / 47 | 51 / 65 | 46 / 49 | 50 / 69 | 38 / 59 |
| 17 | 57 / 80 | **46** / 81 | **39** / 76 | 86 / 110 | 61 / 93 | 42 / 42 | 49 / 50 | 54 / 70 | 49 / 54 | 54 / 74 | 41 / 64 |
| 18 | 61 / 85 | **48** / 86 | **42** / 82 | 92 / 122 | 65 / 100 | 44 / 45 | 52 / 55 | 59 / 75 | 53 / 57 | 57 / 79 | 43 / 67 |
| 19 | 64 / 90 | **52** / 92 | **44** / 86 | 96 / 127 | 68 / 104 | 46 / 47 | 56 / 58 | 62 / 80 | 56 / 60 | 62 / 84 | 46 / 72 |
| 20 | 70 / 97 | **55** / 97 | **46** / 92 | 104 / 141 | 74 / 114 | 48 / 49 | 59 / 61 | 66 / 85 | 59 / 63 | 65 / 89 | 48 / 75 |
| 21 | 73 / 106 | **57** / 103 | **49** / 96 | 109 / 146 | 76 / 118 | 51 / 51 | 63 / 64 | 69 / 90 | 63 / 66 | 69 / 94 | 51 / 80 |
| 22 | 77 / 110 | **61** / 108 | **52** / 102 | 115 / 157 | 81 / 125 | 54 / 54 | 66 / 67 | 74 / 95 | 66 / 69 | 72 / 99 | 53 / 83 |
| 23 | 80 / 115 | **64** / 114 | **54** / 106 | 115 / 162 | 84 / 129 | 56 / 57 | 69 / 70 | 77 / 100 | 69 / 72 | 77 / 105 | 56 / 88 |
| 24 | 88 / 124 | **66** / 119 | **56** / 112 | 131 / 176 | 93 / 142 | 58 / 59 | 72 / 73 | 81 / 105 | 72 / 75 | 80 / 109 | 58 / 91 |
| 25 | 91 / 133 | **70** / 125 | **59** / 116 | 135 / 181 | 95 / 146 | 60 / 61 | 75 / 76 | 84 / 110 | 75 / 78 | 84 / 114 | 61 / 96 |
| 26 | 95 / 137 | **73** / 130 | **62** / 122 | 142 / 190 | 99 / 153 | 62 / 63 | 78 / 79 | 89 / 115 | 78 / 81 | 87 / 119 | 63 / 99 |
| 27 | 98 / 142 | **75** / 136 | **64** / 126 | 146 / 195 | 102 / 157 | 65 / 65 | 81 / 82 | 92 / 120 | 81 / 84 | 92 / 124 | 66 / 104 |
| 28 | 104 / 151 | **79** / 141 | **66** / 132 | 153 / 211 | 109 / 167 | 68 / 68 | 84 / 85 | 96 / 125 | 84 / 87 | 95 / 129 | 68 / 107 |
| 29 | 107 / 158 | **82** / 147 | **69** / 136 | 157 / 216 | 111 / 171 | 70 / 71 | 87 / 88 | 99 / 130 | 87 / 90 | 99 / 134 | 71 / 112 |
| 30 | 111 / 162 | **84** / 152 | **72** / 142 | 167 / 225 | 116 / 178 | 72 / 73 | 90 / 91 | 104 / 134 | 90 / 93 | 102 / 138 | 73 / 115 |
| 31 | 114 / 167 | **88** / 158 | **74** / 146 | 171 / 230 | 119 / 182 | 74 / 75 | 93 / 94 | 107 / 139 | 93 / 96 | 107 / 143 | 76 / 120 |
| 32 | 123 / 177 | **91** / 163 | **76** / 152 | 182 / 243 | 129 / 197 | 76 / 77 | 96 / 97 | 111 / 143 | 96 / 99 | 110 / 147 | 78 / 123 |
| 33 | 126 / 187 | **93** / 169 | **79** / 156 | 186 / 249 | 131 / 201 | 78 / 79 | 99 / 100 | 114 / 148 | 99 / 104 | 114 / 152 | 81 / 128 |
| 34 | 130 / 191 | **97** / 174 | **82** / 162 | 193 / 258 | 135 / 208 | 81 / 82 | 102 / 105 | 118 / 153 | 103 / 107 | 117 / 157 | 83 / 131 |
| 35 | 133 / 196 | **100** / 180 | **84** / 166 | 197 / 263 | 138 / 212 | 84 / 85 | 106 / 108 | 121 / 158 | 106 / 110 | 121 / 162 | 86 / 136 |
| 36 | 139 / 203 | **102** / 185 | **86** / 172 | 206 / 279 | 144 / 222 | 86 / 87 | 109 / 111 | 126 / 163 | 109 / 113 | 124 / 167 | 88 / 139 |
| 37 | 142 / 210 | **106** / 191 | **89** / 176 | 209 / 284 | 146 / 226 | 88 / 89 | 112 / 114 | 128 / 168 | 112 / 116 | 129 / 172 | 91 / 144 |
| 38 | 146 / 214 | **109** / 196 | **92** / 182 | 216 / 293 | 151 / 233 | 90 / 91 | 115 / 117 | 133 / 172 | 115 / 119 | 131 / 176 | 93 / 147 |
| 39 | 149 / 219 | **111** / 202 | **94** / 186 | 220 / 298 | 154 / 237 | 92 / 93 | 119 / 120 | 136 / 177 | 119 / 122 | 136 / 181 | 96 / 152 |
| 40 | 157 / 229 | **115** / 207 | **96** / 192 | 232 / 316 | 162 / 250 | 94 / 95 | 122 / 123 | 140 / 181 | 122 / 125 | 139 / 185 | 98 / 155 |
| 41 | 160 / 241 | **118** / 213 | **99** / 196 | 235 / 321 | 164 / 254 | 96 / 98 | 125 / 126 | 143 / 186 | 125 / 128 | 143 / 190 | 101 / 160 |
| 42 | 164 / 245 | **120** / 218 | **102** / 202 | 242 / 330 | 168 / 261 | 99 / 101 | 128 / 129 | 148 / 190 | 128 / 131 | 146 / 194 | 103 / 163 |
| 43 | 167 / 250 | **124** / 224 | **104** / 206 | 246 / 335 | 171 / 265 | 102 / 103 | 131 / 132 | 151 / 195 | 131 / 134 | 151 / 200 | 106 / 168 |
| 44 | 173 / 256 | **127** / 229 | **106** / 212 | 255 / 350 | 178 / 275 | 104 / 105 | 134 / 135 | 155 / 200 | 134 / 137 | 154 / 204 | 108 / 171 |
| 45 | 176 / 264 | **129** / 235 | **109** / 216 | 258 / 355 | 180 / 279 | 106 / 107 | 137 / 138 | 158 / 205 | 137 / 140 | 158 / 209 | 111 / 176 |
| 46 | 180 / 268 | **133** / 240 | **112** / 222 | 265 / 364 | 185 / 286 | 108 / 109 | 140 / 141 | 162 / 210 | 140 / 143 | 161 / 214 | 113 / 179 |
| 47 | 183 / 273 | **136** / 246 | **114** / 226 | 269 / 369 | 188 / 290 | 110 / 111 | 143 / 144 | 165 / 215 | 143 / 146 | 165 / 219 | 116 / 184 |
| 48 | 193 / 284 | **138** / 251 | **116** / 232 | 284 / 387 | 199 / 306 | 112 / 113 | 146 / 147 | 170 / 219 | 146 / 149 | 168 / 223 | 118 / 187 |
| 49 | 196 / 296 | **142** / 257 | **119** / 236 | 287 / 392 | 201 / 310 | 114 / 116 | 149 / 150 | 172 / 224 | 149 / 152 | 173 / 228 | 121 / 192 |
| 50 | 200 / 300 | **145** / 262 | **122** / 242 | 294 / 401 | 205 / 317 | 116 / 119 | 152 / 153 | 177 / 228 | 152 / 155 | 175 / 232 | 123 / 195 |
| 51 | 203 / 305 | **147** / 268 | **124** / 246 | 298 / 406 | 208 / 321 | 119 / 121 | 155 / 156 | 180 / 233 | 155 / 158 | 180 / 237 | 126 / 200 |
| 52 | 209 / 311 | **151** / 273 | **126** / 252 | 308 / 419 | 214 / 331 | 122 / 123 | 158 / 159 | 184 / 237 | 158 / 161 | 183 / 241 | 128 / 203 |
| 53 | 212 / 318 | **154** / 279 | **129** / 256 | 311 / 424 | 216 / 335 | 124 / 125 | 161 / 162 | 187 / 242 | 161 / 164 | 187 / 246 | 131 / 208 |
| 54 | 216 / 322 | **156** / 284 | **132** / 262 | 318 / 433 | 221 / 342 | 126 / 127 | 164 / 165 | 191 / 246 | 164 / 167 | 190 / 250 | 133 / 211 |
| 55 | 219 / 327 | **160** / 290 | **134** / 266 | 322 / 438 | 224 / 346 | 128 / 129 | 167 / 168 | 194 / 251 | 167 / 170 | 194 / 254 | 136 / 216 |
| 56 | 227 / 339 | **163** / 295 | **136** / 272 | 332 / 458 | 233 / 359 | 130 / 131 | 170 / 171 | 198 / 255 | 170 / 173 | 197 / 259 | 138 / 219 |
| 57 | 230 / 349 | **165** / 301 | **139** / 276 | 335 / 463 | 235 / 363 | 132 / 133 | 173 / 174 | 201 / 260 | 173 / 176 | 202 / 264 | 141 / 224 |
| 58 | 234 / 353 | **169** / 306 | **142** / 282 | 342 / 472 | 239 / 370 | 134 / 136 | 176 / 177 | 205 / 264 | 176 / 179 | 204 / 268 | 143 / 227 |
| 59 | 237 / 358 | **172** / 312 | **144** / 286 | 346 / 477 | 242 / 374 | 136 / 139 | 179 / 180 | 208 / 269 | 179 / 182 | 209 / 273 | 146 / 232 |
| 60 | 243 / 364 | **174** / 317 | **146** / 292 | 359 / 490 | 249 / 384 | 138 / 141 | 182 / 183 | 213 / 274 | 182 / 185 | 212 / 277 | 148 / 235 |
| 61 | 246 / 372 | **178** / 323 | **149** / 296 | 362 / 495 | 251 / 388 | 141 / 143 | 185 / 186 | 215 / 278 | 185 / 188 | 216 / 282 | 151 / 240 |
| 62 | 250 / 376 | **181** / 328 | **152** / 302 | 369 / 504 | 256 / 395 | 144 / 145 | 188 / 189 | 220 / 282 | 188 / 191 | 219 / 286 | 153 / 243 |
| 63 | 253 / 381 | **183** / 334 | **154** / 306 | 373 / 509 | 259 / 399 | 146 / 147 | 191 / 192 | 223 / 287 | 191 / 194 | 223 / 291 | 156 / 248 |

## How the circuits were found

All scripts are in `util/` (Python 3, `numpy`, `python-sat`; ABC, eSLIM and
CaDiCaL are external).

* `import_existing.py`: imports earlier circuits (`.ckt`, `.bench`, `.blif`,
  `.aig`) from
  [circuit_improvement](https://github.com/alexanderskulikov/circuit_improvement),
  circuit-synthesis (`our_building_blocks`, `mod3/paper`, `mod3/alternative`,
  `codex/truth_table_library`) and the generators of
  [cirbo](https://github.com/SPbSAT/cirbo) (SUM via MDFA blocks).  Each file is
  checked against every function and both output orders.
* `exact.py`, `exact_small.py`: SAT-based exact synthesis (the
  Kojevnikov–Kulikov–Yaroslavtsev encoding with symmetry breaking, CaDiCaL).
  Used for small n and for the building blocks below.
* `chain.py`: for `mod3`, `mod4`, `threshold2`, `threshold3`, `exact2`.  The count of
  ones is reduced to a state (c mod 3, c mod 4, or min(c, K)) and passed along a chain
  of blocks on two wires.  Every block (first block on j inputs, middle block
  on 2 wires + k inputs, last block) is found by exact synthesis for every
  encoding of the states by the 4 codes (several codes may encode the same
  state); a dynamic program picks the best chain for each n.  This
  generalizes the MOD3 construction of arXiv:2102.12579; for `mod4` over B2
  it gives 2.5n + O(1), the bound of Stockmeyer (1977).
* `uniform_bounds.py`: joint low thresholds and exact functions for arbitrary
  input counts, plus verified periodic block families. See
  [the proofs](util/uniform_bounds.md).
* `aox.py`, `aox_chain.py`: the AOX constructions of [Known bounds](#known-bounds)
  and chains of exact blocks with a two-wire state (Z, U, M0, M1).
* `thr4_carries.py`: $`s = c_0 + 2S`$, where $`c_0`$ is the parity and $`S`$ is the
  number of carries of a chain of full adders, so
  $`\mathrm{THR}_4(x) = \mathrm{THR}_2(\text{carries})`$ (about 3.5n in B2).
* `pr19_constructions.py`: deterministic encoded-carry constructions for
  EXACT3/B2, THR4/B2 and MAJ/B2, with exact BDD checks and 12 new EXACT3
  records. See [the proofs and analysis](util/pr19_constructions.md).
* `sumtree.py`: SUM_n as a compressor tree built from the best known SUM_k
  blocks (k ≤ 16), chosen by a dynamic program over column heights; the other
  functions as SUM_n followed by an exactly synthesized function of the count
  bits (for `sort`, a decoder of the count into the n thresholds).
* `networks.py`: sorting networks with the fewest known comparators (from
  [Bert Dobbelaere's list](https://bertdobbelaere.github.io/sorting_networks_extended.html),
  `util/data/sorting_networks.json`); a comparator is one AND and one OR.  For
  threshold, majority and exact functions only the needed output wires are
  kept, and dead gates are removed (selection networks).
* `piecewise_residual.py --cut`: piecewise-residual synthesis.  The first
  n - b inputs feed a stored circuit (of any function, possibly on one more
  input fixed to a constant); 1-3 of its internal wires are the pivot, the
  b <= 2 remaining inputs are the residual, and a common reconstructor
  R(pivot wires, residual) is found by exact synthesis with don't cares.
  Gave gains for `majority`, `threshold2/3/4` and `exact3`.
* `special.py`: the grid construction for `threshold2`: put the inputs in an
  r × c grid; there are two ones iff two rows or two columns are nonempty, so
  TH2(x) = TH2(row ORs) ∨ TH2(column ORs), applied recursively
  (2n + O(√n) gates, only AND/OR).
* `optimize.py`: local improvement of the best circuits with
  [ABC](https://github.com/berkeley-abc/abc) (U2: `dc2`, `resyn2rs`,
  `compress2rs`, `&deepsyn`; B2: mapping into 2-input LUTs) and
  [eSLIM](https://github.com/fxreichl/eSLIM) (SAT-based local improvement, in
  AIG mode for U2 and with 2-input gates for B2).  A U2 circuit is also a B2
  circuit.
* `store.py` keeps only the smallest verified circuit for each
  (function, basis, n) and logs every improvement in `util/history.log`.
* `table.py --verify` re-verifies all stored circuits; `make_readme.py`
  regenerates this file.

