# Small circuits for symmetric Boolean functions

This repository collects efficient (small) Boolean circuits for ten
symmetric functions — majority, MOD3, MOD4, sorting, summation, three
threshold and two exact functions — for every $n = 2, \dots, 63$ inputs, over
two bases:

* **b2**: all binary Boolean functions (B2); NOT gates are free.
* **u2**: all binary Boolean functions except XOR and XNOR (U2); NOT gates are
  free.  Equivalently, an AIG whose size is the number of AND gates.

The size of a circuit is the number of binary gates (NOT and BUFF gates are
not counted).

## Functions

All ten functions are symmetric: they depend only on the number of ones
in the input,

$$s = x_1 + x_2 + \dotsb + x_n .$$

| function | folder | outputs | definition |
|---|---|---|---|
| $\mathrm{MAJ}$ | `majority` | 1 | $[s > n/2]$ (for even $n$, a tie gives 0) |
| $\mathrm{MOD}_3$ | `mod3` | 1 | $[s \equiv 0 \pmod 3]$ |
| $\mathrm{MOD}_4$ | `mod4` | 1 | $[s \equiv 0 \pmod 4]$ |
| $\mathrm{SORT}$ | `sort` | $n$ | the input bits sorted ascending: $y_i = [s \ge n+1-i]$, so $y_1 \le \dotsb \le y_n$ |
| $\mathrm{SUM}$ | `sum` | $\lceil \log_2(n+1) \rceil$ | the binary representation of $s$; output $s_j$ is bit $j$ ($s_0$ is the least significant) |
| $\mathrm{THR}_2$ | `threshold2` | 1 | $[s \ge 2]$ |
| $\mathrm{THR}_3$ | `threshold3` | 1 | $[s \ge 3]$ |
| $\mathrm{THR}_4$ | `threshold4` | 1 | $[s \ge 4]$ |
| $\mathrm{EXACT}_2$ | `exact2` | 1 | $[s = 2]$ |
| $\mathrm{EXACT}_3$ | `exact3` | 1 | $[s = 3]$ |

MAJ, SORT and SUM are defined as in [arXiv:2412.14933](https://arxiv.org/abs/2412.14933);
$\mathrm{MOD}_3$ is $\mathrm{MOD}_n^{3,0}$ of [arXiv:2102.12579](https://arxiv.org/abs/2102.12579).
For $n = 2$, $\mathrm{THR}_3$ and $\mathrm{EXACT}_3$ are the constant 0, and
for $n \le 3$ so is $\mathrm{THR}_4$, so those files are missing.

## Known bounds

Selected verified bounds on the **optimal** circuit size (NOT gates are
free), including deductions from the stored constructions [Repo].
This is not an exhaustive literature survey. A u2
circuit is also a b2 circuit, so every b2 lower bound is a u2 lower bound and
every u2 upper bound is a b2 upper bound. Transferred bounds are labelled
as such.  The sizes in this repository for $n \le 63$
are in [Sizes](#sizes). These stored sizes are upper bounds; their forecasts
in [Plots](#plots) do not predict exact optimal complexities.

| function | basis | lower bound | upper bound |
|---|---|---|---|
| $\mathrm{SUM}$ | b2 | $2.5n+\Omega(\log n)$ [St77, Se26] | $4.5n-2m$ [GKL25] |
|  | u2 | $4n-O(1)$ [Zw91], from output $s_1$ | $7n-4m-3p$ (FA/HA construction) |
| $\mathrm{MAJ}$ | b2 | $2.5n-O(1)$ [St77] | $4.5n-m-1$ (SUM [GKL25] + comparator) |
|  | u2 | $2.5n-O(1)$ [St77], by basis inclusion | $7n-3m-3p-1$ (SUM + comparator) |
| $\mathrm{MOD_3}$ | b2 | $2.5n-O(1)$ [St77] | $3n-5-[3\mid n]$ for $n\ge3$ [KPS22]; conjectured exact [Kn15] |
|  | u2 | $4n-O(1)$ [Zw91] | $\frac{11}{2}n+O(1)$ [KKY09]; repeated block cycle verified in [Repo] |
| $\mathrm{MOD_4}$ | b2 | $2.5n-O(1)$ [St77] | $2.5n+O(1)$ [St77] |
|  | u2 | $4n-O(1)$ [Zw91] | $5n+O(1)$ [Zw91] |
| $\mathrm{SORT}$ | b2 | $3n-6$ [KM65, LS73, Se26] | $6.5n+O(\sqrt n)$ [Se26] |
|  | u2 | $3n-6$, by basis inclusion | $9n+O(\sqrt n)$ (SUM + AND/OR unary decoder [Se26]) |
| $\mathrm{THR_2}$ | b2 | $2n-3$ [KM65, Sc74] | $2n+\sqrt{2n}+O(n^{1/3})$ [KPS26] |
|  | u2 | $2n-3$, by basis inclusion | $2n+\sqrt{2n}+O(n^{1/3})$ [KPS26], monotone construction |
| $\mathrm{THR_3}$ | b2 | $2n-O(1)$ [St77] | $3n+O(\log n)$ [Se20], monotone construction |
|  | u2 | $2n-O(1)$, by basis inclusion | $3n+O(\log n)$ [Se20], monotone construction |
| $\mathrm{THR_4}$ | b2 | $2n-O(1)$ [St77] | $3.5n+o(n)$ [KPS22] |
|  | u2 | $2n-O(1)$, by basis inclusion | $4n+o(n)$ [Se20], monotone construction |
| $\mathrm{EXACT_2}$ | b2 | $2n-3$ for $n\ge3$ [Sc74] | $3.5n+O(\sqrt n)$ [Repo], joint carry predicates |
|  | u2 | $2n-3$ for $n\ge3$, by basis inclusion | $4.5n+O(\sqrt n)$ [Repo], joint carry predicates |
| $\mathrm{EXACT_3}$ | b2 | $2n-3$ for $n\ge4$ [Sc74] | $3.5n+O(\sqrt n)$ [Repo], joint carry predicates |
|  | u2 | $2n-3$ for $n\ge4$, by basis inclusion | $4.5n+O(\sqrt n)$ [Repo], joint carry predicates |

These bounds determine the leading coefficient of optimal complexity for
THR2 in both bases (2) and MOD4 in B2 (2.5). In the other rows a gap remains.
An empirical fit to stored circuits cannot close such a gap or supply a
lower bound, even if it matches every observed size exactly.

Notes.

* $m = \lceil \log_2(n+1) \rceil$ is the number of outputs of $\mathrm{SUM}$
  and $p=\mathrm{popcount}(n)$.
  [GKL25] proves $4.5n - 2m$ more generally, for adding $n$ bits of arbitrary
  weights into $m$ **nonconstant** output bits; identically zero positions
  are excluded.  [DKKY10] proves $4.5n + o(n)$ for every
  symmetric function (and $3n + O(1)$ for $\mathrm{MOD}_3$, first shown in
  [KKY09]).
* [St77] proves $2.5n - O(1)$ for $\mathrm{MOD}_k$ for every fixed $k \ge 3$, and for
  $\mathrm{MOD}_4$ this is tight.  For $\mathrm{THR}_k = [s \ge k]$ it gives
  $2n + \min\{k, n - k\} - O(1)$ (as quoted in [Se26]), hence $2.5n - O(1)$
  for $\mathrm{MAJ}$ and $2n - O(1)$ for constant $k$.  For the components of
  $\mathrm{SUM}$ except the lowest and a few of the highest it gives
  $2.5n - O(1)$ [Se26].
* [Sc74] proves $2n - 3$ for every symmetric function of $n \ge 2$ variables
  except eight simple ones (as quoted by Paterson, *Astérisque* 38–39, 1976).
* [Zw91] proves $4n - O(1)$ over u2 for every symmetric function whose value
  vector $(f(0), \dots, f(n))$ has neither long constant nor long alternating
  runs; this includes $\mathrm{MOD}_k$ for fixed $k \ge 3$ and the function
  $[s \bmod 4 \in \{2, 3\}]$, which is the output $s_1$ of $\mathrm{SUM}$.
  Section 4 gives $5n-7$ for MOD4 when $n\ge3$ is odd; padding one input
  with 0 gives $5n-2$ for even $n\ge2$.
  The general U2 bound $7n+o(n)$ instead follows from SUM followed by an
  $O(2^m/m)=o(n)$ circuit for the final function of the sum bits.
* The full-/half-adder construction uses $n-m$ full adders and $m-p$ half
  adders. Their U2 costs are 7 and 3, giving $7n-4m-3p$. A fixed comparison
  of $m$ bits costs at most $m-1$ AND/OR gates, giving the displayed MAJ
  bounds. A binary-to-unary decoder costs $2n+O(\sqrt n)$ AND/OR gates
  [Se26], giving the U2 SORT bound.
* The EXACT lower bounds exclude the AND-function cases: EXACT2 uses
  $n\ge3$ and EXACT3 uses $n\ge4$. In particular, EXACT3 on three inputs
  costs 2, contradicting an unqualified $2n-3$ lower bound.
* The lower bound for $\mathrm{SORT}$ combines $2n - 3$ for each output
  except the minimum and the maximum [KM65] with
  $C(f_1, \dots, f_k) \ge \min_i C(f_i) + k - 1$ [LS73], as done in [Se26].
* [Du84] gives $\mathrm{THR}_k \le kn + o(n)$ for $2 \le k \le 4$ (as quoted in
  [KPS22]).  [Se20] works with AND and OR gates only (monotone circuits, a
  special case of u2): $2n + \Theta(\sqrt n)$ for $\mathrm{THR}_2$ (upper and
  lower bound), $3n + O(\log n)$ for $\mathrm{THR}_3$, and
  $2 \log_2 k \cdot n + o(n)$ for every constant $k$.  Monotone lower bounds
  do not apply to u2.  [KPS22] gives
  $(4.5 - 2^{2 - \lceil \log_2 k \rceil}) n + o(n)$ over b2 for constant
  $k \ge 4$.
* [Repo] gives joint THR1--THR4 and EXACT0--EXACT3 circuits of size
  $3.5n+O(\sqrt n)$ in B2 and $4.5n+O(\sqrt n)$ in U2. A full-adder
  column yields $s=p_0+2G$. Compute $q=[G\ge1]$ and $r=[G\ge2]$
  jointly by the grid construction; then EXACT2 is
  $\neg p_0\land q\land\neg r$ and EXACT3 is $p_0\land q\land\neg r$.
* [KKY09] builds $\mathrm{MOD}_3$ from a chain of blocks, each adding 2 inputs
  to a 2-wire encoding of $s \bmod 3$ with 11 u2 gates (and 3 inputs with
  9 b2 gates). The stored transitions MID1_-012_0121 and MID1_0121_-012
  process two inputs with 11 gates. The 3-gate IN2_-012 and free
  OUT0_-012 close the cycle, proving coefficient $11/2$ with bounded padding.
  `util/chain.py` searches such chains with optimized ends; their observed
  sizes for $7 \le n \le 63$ are listed below.
* Knuth [Kn15] conjectured that $C(\mathrm{MOD}_n^{3,r}) = 3n - 5 - [(n + r) \equiv 0 \pmod 3]$
  for $n \ge 3$ and every $r$; the circuits here match it for $r = 0$ and
  $3 \le n \le 63$.
* For comparison, known lower bounds for general explicit functions include $3.1n - o(n)$ over b2 [LY22] (before that, $(3 + 1/86)n - o(n)$
  [FGHK16]) and $5n - o(n)$ over u2 [IM02] (before that, $4.5n - o(n)$
  [LR01]). These functions are not symmetric. The listed bounds give no
  leading lower coefficient above 2.5 in B2 or 4 in U2 for a **single-output**
  symmetric function; multi-output operators SUM and SORT are separate.
* Exact values for small $n$ are the **bold** entries of [Sizes](#sizes)
  (SAT-based exact synthesis). The repeatable numeric and SAT audit is
  [util/audit_readme.py](util/audit_readme.py); its latest results are in
  [util/data/readme_audit.json](util/data/readme_audit.json).

References.

* [DKKY10] E. Demenkov, A. Kojevnikov, A. S. Kulikov, G. Yaroslavtsev. New upper bounds on the Boolean circuit complexity of symmetric functions. *Inf. Process. Lett.* 110(7):264–267, 2010. [doi:10.1016/j.ipl.2010.01.007](https://doi.org/10.1016/j.ipl.2010.01.007)
* [Du84] P. E. Dunne. *Techniques for the analysis of monotone Boolean networks.* PhD thesis, University of Warwick, 1984.
* [FGHK16] M. G. Find, A. Golovnev, E. A. Hirsch, A. S. Kulikov. A better-than-3n lower bound for the circuit complexity of an explicit function. *FOCS 2016*, 89–98. [doi:10.1109/FOCS.2016.19](https://doi.org/10.1109/FOCS.2016.19)
* [GKL25] M. Goncharov, A. S. Kulikov, G. Levtsov. Smaller circuits for bit addition. 2025. [arXiv:2509.13966](https://arxiv.org/abs/2509.13966)
* [IM02] K. Iwama, H. Morizumi. An explicit lower bound of 5n − o(n) for Boolean circuits. *MFCS 2002*, LNCS 2420, 353–364.
* [KM65] B. M. Kloss, V. A. Malyshev. Complexity bounds for some classes of functions. *Vestnik Moskov. Univ. Ser. 1 Mat. Mekh.* (4):44–51, 1965 (in Russian).
* [KKY09] A. Kojevnikov, A. S. Kulikov, G. Yaroslavtsev. Finding efficient circuits using SAT-solvers. *SAT 2009*, LNCS 5584, 32–44. [doi:10.1007/978-3-642-02777-2_5](https://doi.org/10.1007/978-3-642-02777-2_5)
* [Kn15] D. E. Knuth. *The Art of Computer Programming, Vol. 4, Fascicle 6: Satisfiability.* Addison-Wesley, 2015.
* [KPS22] A. S. Kulikov, D. Pechenev, N. Slezkin. SAT-based circuit local improvement. *MFCS 2022*, LIPIcs 241, 67:1–67:15. [arXiv:2102.12579](https://arxiv.org/abs/2102.12579)
* [KPS26] A. Krapivin, B. Przybocki, B. Subercaseaux. Near-Optimal Encodings of Cardinality Constraints. 2026. [arXiv:2603.28954](https://arxiv.org/abs/2603.28954), Theorem 6.
* [LR01] O. Lachish, R. Raz. Explicit lower bound of 4.5n − o(n) for Boolean circuits. *STOC 2001*, 399–408.
* [LS73] E. A. Lamagna, J. E. Savage. On the logical complexity of symmetric switching functions in monotone and complete bases. Tech. report, Brown University, 1973.
* [LY22] J. Li, T. Yang. 3.1n − o(n) circuit lower bounds for explicit functions. *STOC 2022*. [ECCC TR21-023](https://eccc.weizmann.ac.il/report/2021/023/)
* [Sc74] C. P. Schnorr. Zwei lineare untere Schranken für die Komplexität Boolescher Funktionen. *Computing* 13:155–171, 1974.
* [Se20] I. S. Sergeev. On the complexity of monotone circuits for threshold symmetric Boolean functions. *Diskret. Mat.* 32(1):81–109, 2020; *Discrete Math. Appl.* 31(5):345–366, 2021. [doi:10.4213/dm1547](https://doi.org/10.4213/dm1547)
* [Se26] I. S. Sergeev. Complexity of basic Boolean operators for digital circuit design. 2026. [arXiv:2603.24319](https://arxiv.org/abs/2603.24319)
* [St77] L. J. Stockmeyer. On the combinational complexity of certain symmetric Boolean functions. *Math. Systems Theory* 10:323–336, 1977. [doi:10.1007/BF01683282](https://doi.org/10.1007/BF01683282)
* [Zw91] U. Zwick. A 4n lower bound on the combinational complexity of certain symmetric Boolean functions over the basis of unate dyadic Boolean functions. *SIAM J. Comput.* 20(3):499–505, 1991. [doi:10.1137/0220032](https://doi.org/10.1137/0220032)

* [Repo] Constructive deductions and exact verification: [util/consequences.py](util/consequences.py), [results](util/data/consequences_20261209.json). Literature novelty is not claimed.

The source-by-source audit, including secondary-source checks, is recorded
in [util/data/bounds.json](util/data/bounds.json).

## Contributing

Any improvement is welcome!  If you have a smaller circuit for any function,
$n$ and basis, please open a pull request that replaces the file (with the new
size in its name).  Please run `python util/verify.py <file>` first: it checks
the circuit on all $2^n$ inputs and checks the size in the file name.

## Plots

Red points are the **stored upper bounds**. Neither an exact fit nor an
estimated coefficient establishes an exact complexity or its asymptotic
coefficient. The old AICc fit suggested 3.77 for EXACT3/B2, although a
construction proves upper coefficient 3.5; its 2.70 for THR3/B2 is likewise
not evidence of a construction beating 3.

[util/forecast.py](util/forecast.py) forecasts the continuation of stored
sizes. It fits $an+d$ with logarithmic, square-root, cube-root, popcount and
small residue corrections. Candidate slopes include values suggested by
constructions and simple patterns. Models are selected by predicting the
next eight sizes after training through 23, 31, 39, 47, and 55.
The gray curves are these finite-size fits. The table gives predictions at
64 and mean absolute errors in gates of the **whole selection procedure**
on outer held-out blocks 24--31, 32--47 and 48--63. Model selection never
uses the corresponding outer test values. The first fold falls back to
AICc because there is insufficient inner validation data.

These are retrospective backtests, not guarantees of future accuracy.
They describe similar constructions and search effort; new constructions
may change the sequence. A prediction at a new $n$ is not itself a verified
upper bound.
The new method improves average error across the 20 sequences but does not
win on every sequence; both errors are shown. Predictions at 64, 80 and 96,
all held-out predictions, and sensitivity ranges across competitive models
are in [util/data/coefficients.json](util/data/coefficients.json).
Sensitivity ranges are not confidence intervals. Running util/plot.py
redraws plots and recomputes these data.

| function | B2: n=64 | U2: n=64 | B2 MAE: AICc / new | U2 MAE: AICc / new |
|---|---:|---:|---:|---:|
| majority | 266 | 404 | 1.84 / 2.57 | 2.19 / 2.10 |
| mod3 | 187 | 339 | 0.00 / 0.00 | 0.00 / 0.00 |
| mod4 | 156 | 312 | 0.00 / 0.00 | 0.00 / 0.00 |
| sort | 398 | 532 | 3.27 / 2.68 | 2.73 / 1.86 |
| sum | 271 | 417 | 0.58 / 0.67 | 0.00 / 0.00 |
| threshold2 | 147 | 150 | 0.53 / 0.60 | 0.73 / 0.95 |
| threshold3 | 197 | 197 | 0.69 / 0.66 | 0.90 / 0.51 |
| threshold4 | 233 | 294 | 1.61 / 0.94 | 2.25 / 0.86 |
| exact2 | 198 | 199 | 1.19 / 0.64 | 0.74 / 0.48 |
| exact3 | 231 | 299 | 1.77 / 2.05 | 2.01 / 2.39 |

Several sequences have exact descriptions **on the observed range**:

| stored sizes | formula | matching range |
|---|---|---|
| SUM / U2 | $7n-4m-3p$ | $2\le n\le63$ |
| MOD3 / B2 | $3n-5-[3\mid n]$ | $2\le n\le63$ |
| MOD3 / U2 | $(11n-26+[n\text{ odd}])/2$ | $7\le n\le63$ |
| MOD4 / B2 | $\lfloor5n/2\rfloor-3-[4\mid n]$ | $5\le n\le63$ |
| MOD4 / U2 | $5n-8-[n\text{ odd}]$ | $7\le n\le63$ |

The SUM formula is a constructive upper bound for every $n$; it does not
prove that coefficient 7 is optimal. The MOD3/B2 formula has a proof as an
upper bound and Knuth's conjecture as an equality. The other formulas here
are observed patterns; extrapolating them is not a proof for larger $n$.

On the stored range $2 \le n \le 63$, MAJ over b2 is at most
$4.5n - 2m - 4$, MAJ over u2 is at most $7n - 13$, and SORT over b2
is at most $6.5n - 11$. These are checks on the stored circuits, not
consequences of dropping the lower-order terms of asymptotic bounds.
The pairing construction behind the THR4/u2 bound uses
$u_i=x_{2i-1}\lor x_{2i}$, $a_i=x_{2i-1}\land x_{2i}$ and
$\mathrm{THR}_4(x)=T_4(u)\lor(T_3(u)\land T_1(a))\lor T_2(a)$,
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

## Files

`<function>/<function>_<basis>_nNN_sizeS.bench`, for example
`sum/sum_b2_n05_size11.bench`.  Inputs are `x1..xn`; outputs are named as in the
table above.  The first comment lines say where the circuit comes from.
Every circuit is verified (`util/verify.py`): for n ≤ 25 by simulation on all
2^n inputs (in chunks with 64-bit words), for larger n by comparing BDDs
with the specification.

## Sizes

Each cell is `b2 / u2`.  **Bold**: proven optimal by exact SAT-based
synthesis (all smaller sizes are UNSAT).

| n | majority | mod3 | mod4 | sort | sum | threshold2 | threshold3 | threshold4 | exact2 | exact3 |
|---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 2 | **1** / **1** | **1** / **1** | **1** / **1** | **2** / **2** | **2** / **3** | **1** / **1** | – / – | – / – | **1** / **1** | – / – |
| 3 | **4** / **4** | **3** / **5** | **2** / **2** | **6** / **6** | **5** / **7** | **4** / **4** | **2** / **2** | – / – | **4** / **6** | **2** / **2** |
| 4 | **7** / **7** | **7** / 10 | **5** / **7** | 10 / **10** | 9 / 13 | **7** / **7** | **7** / **7** | **3** / **3** | **6** / 9 | **7** / 9 |
| 5 | 9 / 10 | 10 / 15 | 9 / 14 | 15 / 18 | 11 / 17 | 10 / 10 | 9 / 10 | 10 / 10 | 9 / 14 | 9 / 14 |
| 6 | 13 / 15 | 12 / 21 | 12 / 20 | 21 / 24 | 16 / 24 | 13 / 13 | 13 / 15 | 13 / 15 | 13 / 17 | 11 / 19 |
| 7 | 16 / 20 | 16 / 26 | 14 / 26 | 27 / 32 | 19 / 28 | 16 / 16 | 17 / 18 | 16 / 20 | 17 / 20 | 16 / 24 |
| 8 | 21 / 25 | 19 / 31 | 16 / 32 | 33 / 38 | 25 / 37 | 19 / 19 | 21 / 21 | 21 / 25 | 20 / 23 | 22 / 29 |
| 9 | 23 / 30 | 21 / 37 | 19 / 36 | 37 / 46 | 27 / 41 | 21 / 21 | 24 / 24 | 24 / 30 | 23 / 28 | 24 / 34 |
| 10 | 28 / 35 | 25 / 42 | 22 / 42 | 43 / 58 | 31 / 48 | 24 / 24 | 28 / 29 | 29 / 35 | 28 / 31 | 29 / 39 |
| 11 | 31 / 42 | 28 / 48 | 24 / 46 | 49 / 63 | 34 / 52 | 27 / 27 | 31 / 32 | 32 / 40 | 30 / 34 | 32 / 44 |
| 12 | 38 / 49 | 30 / 53 | 26 / 52 | 56 / 73 | 41 / 62 | 29 / 29 | 34 / 35 | 37 / 45 | 34 / 37 | 35 / 49 |
| 13 | 39 / 54 | 34 / 59 | 29 / 56 | 62 / 78 | 43 / 66 | 32 / 32 | 38 / 38 | 39 / 50 | 38 / 40 | 40 / 54 |
| 14 | 44 / 61 | 37 / 64 | 32 / 62 | 65 / 90 | 48 / 73 | 34 / 35 | 41 / 41 | 44 / 55 | 41 / 43 | 44 / 59 |
| 15 | 47 / 66 | 39 / 70 | 34 / 66 | 73 / 95 | 51 / 77 | 37 / 37 | 44 / 44 | 47 / 60 | 44 / 46 | 48 / 64 |
| 16 | 55 / 74 | 43 / 75 | 36 / 72 | 79 / 108 | 59 / 89 | 39 / 39 | 47 / 47 | 52 / 67 | 47 / 49 | 51 / 69 |
| 17 | 57 / 84 | 46 / 81 | 39 / 76 | 88 / 113 | 61 / 93 | 42 / 42 | 50 / 50 | 54 / 71 | 51 / 54 | 55 / 74 |
| 18 | 61 / 86 | 48 / 86 | 42 / 82 | 93 / 122 | 65 / 100 | 44 / 45 | 54 / 55 | 62 / 77 | 54 / 57 | 59 / 79 |
| 19 | 64 / 93 | 52 / 92 | 44 / 86 | 98 / 127 | 68 / 104 | 46 / 47 | 57 / 58 | 65 / 81 | 57 / 60 | 64 / 84 |
| 20 | 71 / 100 | 55 / 97 | 46 / 92 | 107 / 143 | 74 / 114 | 49 / 49 | 61 / 61 | 70 / 87 | 61 / 63 | 66 / 89 |
| 21 | 73 / 108 | 57 / 103 | 49 / 96 | 112 / 148 | 77 / 118 | 51 / 51 | 64 / 64 | 73 / 92 | 64 / 66 | 70 / 94 |
| 22 | 77 / 112 | 61 / 108 | 52 / 102 | 117 / 157 | 81 / 125 | 54 / 55 | 67 / 67 | 75 / 96 | 67 / 69 | 73 / 99 |
| 23 | 80 / 116 | 64 / 114 | 54 / 106 | 122 / 163 | 84 / 129 | 56 / 57 | 70 / 70 | 81 / 101 | 70 / 72 | 78 / 106 |
| 24 | 89 / 126 | 66 / 119 | 56 / 112 | 134 / 179 | 93 / 142 | 58 / 59 | 73 / 73 | 85 / 106 | 73 / 75 | 81 / 109 |
| 25 | 92 / 137 | 70 / 125 | 59 / 116 | 138 / 184 | 95 / 146 | 60 / 61 | 76 / 76 | 88 / 110 | 76 / 78 | 86 / 114 |
| 26 | 97 / 140 | 73 / 130 | 62 / 122 | 146 / 192 | 99 / 153 | 63 / 63 | 79 / 79 | 93 / 115 | 79 / 81 | 89 / 121 |
| 27 | 99 / 145 | 75 / 136 | 64 / 126 | 149 / 197 | 102 / 157 | 65 / 65 | 82 / 82 | 96 / 120 | 82 / 84 | 94 / 126 |
| 28 | 106 / 152 | 79 / 141 | 66 / 132 | 158 / 212 | 110 / 167 | 68 / 69 | 85 / 85 | 100 / 125 | 85 / 87 | 98 / 131 |
| 29 | 108 / 160 | 82 / 147 | 69 / 136 | 162 / 217 | 112 / 171 | 70 / 71 | 88 / 88 | 103 / 130 | 88 / 90 | 101 / 134 |
| 30 | 112 / 164 | 84 / 152 | 72 / 142 | 167 / 225 | 116 / 178 | 72 / 73 | 91 / 91 | 108 / 135 | 91 / 95 | 106 / 141 |
| 31 | 115 / 168 | 88 / 158 | 74 / 146 | 171 / 231 | 119 / 182 | 74 / 75 | 96 / 96 | 111 / 139 | 95 / 98 | 108 / 144 |
| 32 | 124 / 180 | 91 / 163 | 76 / 152 | 189 / 247 | 129 / 197 | 76 / 77 | 98 / 99 | 115 / 144 | 98 / 101 | 110 / 149 |
| 33 | 127 / 192 | 93 / 169 | 79 / 156 | 193 / 252 | 131 / 201 | 79 / 79 | 101 / 102 | 118 / 148 | 101 / 104 | 115 / 153 |
| 34 | 133 / 197 | 97 / 174 | 82 / 162 | 203 / 261 | 135 / 208 | 82 / 83 | 105 / 105 | 123 / 154 | 105 / 107 | 117 / 157 |
| 35 | 134 / 200 | 100 / 180 | 84 / 166 | 206 / 270 | 138 / 212 | 84 / 85 | 108 / 108 | 126 / 159 | 108 / 110 | 122 / 164 |
| 36 | 141 / 209 | 102 / 185 | 86 / 172 | 212 / 279 | 145 / 222 | 86 / 87 | 111 / 111 | 130 / 164 | 111 / 113 | 125 / 168 |
| 37 | 142 / 216 | 106 / 191 | 89 / 176 | 218 / 285 | 147 / 226 | 88 / 89 | 114 / 114 | 133 / 168 | 113 / 116 | 130 / 173 |
| 38 | 146 / 219 | 109 / 196 | 92 / 182 | 221 / 293 | 151 / 233 | 90 / 91 | 117 / 117 | 137 / 173 | 117 / 119 | 132 / 177 |
| 39 | 149 / 223 | 111 / 202 | 94 / 186 | 228 / 298 | 154 / 237 | 92 / 93 | 120 / 120 | 140 / 177 | 120 / 122 | 137 / 182 |
| 40 | 157 / 240 | 115 / 207 | 96 / 192 | 241 / 320 | 163 / 250 | 94 / 95 | 123 / 123 | 145 / 182 | 123 / 125 | 143 / 186 |
| 41 | 161 / 244 | 118 / 213 | 99 / 196 | 244 / 326 | 165 / 254 | 96 / 99 | 126 / 126 | 148 / 186 | 126 / 128 | 145 / 191 |
| 42 | 165 / 248 | 120 / 218 | 102 / 202 | 250 / 334 | 169 / 261 | 100 / 101 | 129 / 129 | 152 / 191 | 129 / 131 | 147 / 195 |
| 43 | 168 / 252 | 124 / 224 | 104 / 206 | 255 / 339 | 172 / 265 | 102 / 103 | 131 / 132 | 155 / 195 | 132 / 134 | 152 / 200 |
| 44 | 174 / 259 | 127 / 229 | 106 / 212 | 262 / 352 | 179 / 275 | 104 / 105 | 135 / 135 | 160 / 201 | 135 / 137 | 156 / 205 |
| 45 | 176 / 266 | 129 / 235 | 109 / 216 | 267 / 358 | 181 / 279 | 106 / 107 | 138 / 138 | 163 / 206 | 138 / 140 | 160 / 211 |
| 46 | 180 / 270 | 133 / 240 | 112 / 222 | 271 / 366 | 185 / 286 | 108 / 109 | 141 / 141 | 167 / 211 | 141 / 143 | 162 / 215 |
| 47 | 183 / 274 | 136 / 246 | 114 / 226 | 275 / 371 | 188 / 290 | 110 / 111 | 144 / 144 | 170 / 215 | 144 / 146 | 167 / 220 |
| 48 | 195 / 288 | 138 / 251 | 116 / 232 | 298 / 390 | 199 / 306 | 112 / 113 | 147 / 147 | 174 / 220 | 147 / 149 | 172 / 224 |
| 49 | 200 / 302 | 142 / 257 | 119 / 236 | 301 / 396 | 201 / 310 | 114 / 117 | 150 / 150 | 177 / 224 | 150 / 152 | 176 / 229 |
| 50 | 203 / 307 | 145 / 262 | 122 / 242 | 307 / 406 | 206 / 317 | 116 / 119 | 153 / 153 | 181 / 229 | 154 / 157 | 178 / 233 |
| 51 | 205 / 311 | 147 / 268 | 124 / 246 | 311 / 410 | 209 / 321 | 120 / 121 | 156 / 156 | 184 / 233 | 156 / 158 | 183 / 238 |
| 52 | 212 / 318 | 151 / 273 | 126 / 252 | 319 / 422 | 216 / 331 | 122 / 123 | 159 / 159 | 189 / 238 | 159 / 161 | 186 / 242 |
| 53 | 217 / 323 | 154 / 279 | 129 / 256 | 321 / 427 | 217 / 335 | 124 / 125 | 162 / 162 | 192 / 242 | 162 / 164 | 190 / 247 |
| 54 | 219 / 328 | 156 / 284 | 132 / 262 | 326 / 435 | 221 / 342 | 126 / 127 | 165 / 165 | 196 / 247 | 165 / 167 | 193 / 252 |
| 55 | 222 / 331 | 160 / 290 | 134 / 266 | 330 / 440 | 224 / 346 | 128 / 129 | 168 / 168 | 199 / 251 | 168 / 170 | 197 / 256 |
| 56 | 228 / 343 | 163 / 295 | 136 / 272 | 341 / 460 | 234 / 359 | 130 / 131 | 171 / 171 | 204 / 258 | 171 / 173 | 203 / 262 |
| 57 | 232 / 353 | 165 / 301 | 139 / 276 | 344 / 465 | 236 / 363 | 132 / 133 | 174 / 174 | 207 / 262 | 174 / 176 | 206 / 267 |
| 58 | 237 / 358 | 169 / 306 | 142 / 282 | 349 / 473 | 240 / 370 | 134 / 137 | 177 / 177 | 211 / 267 | 177 / 179 | 210 / 271 |
| 59 | 239 / 361 | 172 / 312 | 144 / 286 | 353 / 478 | 243 / 374 | 136 / 139 | 180 / 180 | 214 / 271 | 180 / 182 | 212 / 276 |
| 60 | 245 / 368 | 174 / 317 | 146 / 292 | 361 / 491 | 250 / 384 | 138 / 141 | 183 / 183 | 218 / 276 | 183 / 185 | 215 / 280 |
| 61 | 249 / 375 | 178 / 323 | 149 / 296 | 364 / 496 | 252 / 388 | 142 / 143 | 186 / 186 | 221 / 280 | 186 / 188 | 221 / 285 |
| 62 | 251 / 379 | 181 / 328 | 152 / 302 | 369 / 505 | 256 / 395 | 144 / 145 | 189 / 189 | 225 / 286 | 189 / 191 | 222 / 290 |
| 63 | 254 / 382 | 183 / 334 | 154 / 306 | 373 / 510 | 259 / 399 | 146 / 147 | 192 / 192 | 228 / 289 | 192 / 194 | 227 / 294 |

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
* `thr4_carries.py`: $s = c_0 + 2S$, where $c_0$ is the parity and $S$ is the
  number of carries of a chain of full adders, so
  $\mathrm{THR}_4(x) = \mathrm{THR}_2(\text{carries})$ (about 3.5n in B2).
* `sumtree.py`: SUM_n as a compressor tree built from the best known SUM_k
  blocks (k ≤ 16), chosen by a dynamic program over column heights; the other
  functions as SUM_n followed by an exactly synthesized function of the count
  bits (for `sort`, a decoder of the count into the n thresholds).
* `networks.py`: sorting networks with the fewest known comparators (from
  [Bert Dobbelaere's list](https://bertdobbelaere.github.io/sorting_networks_extended.html),
  `util/data/sorting_networks.json`); a comparator is one AND and one OR.  For
  threshold, majority and exact functions only the needed output wires are
  kept, and dead gates are removed (selection networks).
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

