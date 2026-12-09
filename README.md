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

Lower and upper bounds on the circuit size of the ten functions that are
known from the literature (b2 / u2 as above; NOT gates are free).  A u2
circuit is also a b2 circuit, so every b2 lower bound is a u2 lower bound and
every u2 upper bound is a b2 upper bound; the table repeats such a bound only
when nothing better is known.  The sizes in this repository for $n \le 63$
are in [Sizes](#sizes), and the linear coefficients they suggest are in
[Plots](#plots).

| function | basis | lower bound | upper bound |
|---|---|---|---|
| $\mathrm{SUM}$ | b2 | $2.5n - O(1)$ [St77]; $2.5n + \Omega(\log n)$ [Se26] | $4.5n + o(n)$ [DKKY10]; $4.5n - 2m$ [GKL25] |
| | u2 | $4n - O(1)$ (from [Zw91], output $s_1$) | $7n$ (full adders, 7 gates each, and half adders) |
| $\mathrm{MAJ}$ | b2 | $2.5n - O(1)$ [St77] | $4.5n + o(n)$ [DKKY10] (via $\mathrm{SUM}$) |
| | u2 | $2.5n - O(1)$ [St77] | $7n + o(n)$ [Zw91] |
| $\mathrm{MOD}_3$ | b2 | $2.5n - O(1)$ [St77] | $3n - 5 - [n \equiv 0 \pmod 3]$ [KPS22] (conjectured exact [Kn15]) |
| | u2 | $4n - O(1)$ [Zw91] | $5.5n + O(1)$ [KKY09] |
| $\mathrm{MOD}_4$ | b2 | $2.5n - O(1)$ [St77] | $2.5n + O(1)$ [St77] |
| | u2 | $4n - O(1)$ [Zw91] | $5n - 7$ for odd $n$ [Zw91] |
| $\mathrm{SORT}$ | b2 | $3n - 6$ [KM65, LS73, Se26] | $6.5n + O(\sqrt n)$ [Se26] (via $\mathrm{SUM}$) |
| | u2 | $3n - 6$ | $O(n)$ (via $\mathrm{SUM}$) |
| $\mathrm{THR}_2$ | b2 | $2n - 3$ [KM65, Sc74] | $2n + O(\sqrt n)$ [Se20] |
| | u2 | $2n - 3$ | $2n + O(\sqrt n)$ [Se20] (monotone size is $2n + \Theta(\sqrt n)$) |
| $\mathrm{THR}_3$ | b2 | $2n - O(1)$ [St77] | $3n + O(\log n)$ [Se20] |
| | u2 | $2n - O(1)$ | $3n + O(\log n)$ [Se20] |
| $\mathrm{THR}_4$ | b2 | $2n - O(1)$ [St77] | $3.5n + o(n)$ [KPS22] |
| | u2 | $2n - O(1)$ | $4n + o(n)$ [Se20] |
| $\mathrm{EXACT}_2$ | b2 | $2n - 3$ [Sc74] | $4.5n + o(n)$ [DKKY10] |
| | u2 | $2n - 3$ | $7n + o(n)$ [Zw91] |
| $\mathrm{EXACT}_3$ | b2 | $2n - 3$ [Sc74] | $4.5n + o(n)$ [DKKY10] |
| | u2 | $2n - 3$ | $7n + o(n)$ [Zw91] |

Notes.

* $m = \lceil \log_2(n+1) \rceil$ is the number of outputs of $\mathrm{SUM}$.
  [GKL25] proves $4.5n - 2m$ more generally, for adding $n$ bits of arbitrary
  weights into $m$ output bits.  [DKKY10] proves $4.5n + o(n)$ for every
  symmetric function (and $3n + O(1)$ for $\mathrm{MOD}_3$, first shown in
  [KKY09]).
* [St77] proves $2.5n - O(1)$ for $\mathrm{MOD}_k$ for every $k \ge 3$, and for
  $\mathrm{MOD}_4$ this is tight.  For $\mathrm{THR}_k = [s \ge k]$ it gives
  $2n + \min\{k, n - k\} - O(1)$ (as quoted in [Se26]), hence $2.5n - O(1)$
  for $\mathrm{MAJ}$ and $2n - O(1)$ for constant $k$.  For the components of
  $\mathrm{SUM}$ except the lowest and a few of the highest it gives
  $2.5n - O(1)$ [Se26].
* [Sc74] proves $2n - 3$ for every symmetric function of $n \ge 2$ variables
  except eight simple ones (as quoted by Paterson, *Astérisque* 38–39, 1976).
* [Zw91] proves $4n - O(1)$ over u2 for every symmetric function whose value
  vector $(f(0), \dots, f(n))$ has neither long constant nor long alternating
  runs; this includes $\mathrm{MOD}_k$ for $k \ge 3$ and the function
  $[s \bmod 4 \in \{2, 3\}]$, which is the output $s_1$ of $\mathrm{SUM}$.
  It also gives $7n + o(n)$ over u2 for every symmetric function.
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
* [KKY09] builds $\mathrm{MOD}_3$ from a chain of blocks, each adding 2 inputs
  to a 2-wire encoding of $s \bmod 3$ with 11 u2 gates (and 3 inputs with
  9 b2 gates).  `util/chain.py` searches all such chains (all encodings,
  exactly synthesized first, middle and last blocks), so the u2 circuits here
  contain this construction with optimized ends; their sizes are exactly
  $5.5n - 13 + [n \text{ odd}]/2$ for $7 \le n \le 63$.
* Knuth [Kn15] conjectured that $C(\mathrm{MOD}_n^{3,r}) = 3n - 5 - [(n + r) \equiv 0 \pmod 3]$
  for $n \ge 3$ and every $r$; the circuits here match it for $r = 0$ and
  $3 \le n \le 63$.
* For comparison, the strongest lower bounds known for any explicit function
  are $3.1n - o(n)$ over b2 [LY22] (before that, $(3 + 1/86)n - o(n)$
  [FGHK16]) and $5n - o(n)$ over u2 [IM02] (before that, $4.5n - o(n)$
  [LR01]).  These functions are not symmetric; we are not aware of lower
  bounds above $2.5n - O(1)$ over b2 or $4n - O(1)$ over u2 for any symmetric
  function.
* Exact values for small $n$ are the **bold** entries of [Sizes](#sizes)
  (SAT-based exact synthesis).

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
* [LR01] O. Lachish, R. Raz. Explicit lower bound of 4.5n − o(n) for Boolean circuits. *STOC 2001*, 399–408.
* [LS73] E. A. Lamagna, J. E. Savage. On the logical complexity of symmetric switching functions in monotone and complete bases. Tech. report, Brown University, 1973.
* [LY22] J. Li, T. Yang. 3.1n − o(n) circuit lower bounds for explicit functions. *STOC 2022*. [ECCC TR21-023](https://eccc.weizmann.ac.il/report/2021/023/)
* [Sc74] C. P. Schnorr. Zwei lineare untere Schranken für die Komplexität Boolescher Funktionen. *Computing* 13:155–171, 1974.
* [Se20] I. S. Sergeev. On the complexity of monotone circuits for threshold symmetric Boolean functions. *Diskret. Mat.* 32(1):81–109, 2020; *Discrete Math. Appl.* 31(5):345–366, 2021. [doi:10.4213/dm1547](https://doi.org/10.4213/dm1547)
* [Se26] I. S. Sergeev. Complexity of basic Boolean operators for digital circuit design. 2026. [arXiv:2603.24319](https://arxiv.org/abs/2603.24319)
* [St77] L. J. Stockmeyer. On the combinational complexity of certain symmetric Boolean functions. *Math. Systems Theory* 10:323–336, 1977. [doi:10.1007/BF01683282](https://doi.org/10.1007/BF01683282)
* [Zw91] U. Zwick. A 4n lower bound on the combinational complexity of certain symmetric Boolean functions over the basis of unate dyadic Boolean functions. *SIAM J. Comput.* 20(3):499–505, 1991. [doi:10.1137/0220032](https://doi.org/10.1137/0220032)

## Contributing

Any improvement is welcome!  If you have a smaller circuit for any function,
$n$ and basis, please open a pull request that replaces the file (with the new
size in its name).  Please run `python util/verify.py <file>` first: it checks
the circuit on all $2^n$ inputs and checks the size in the file name.

## Plots

Red points are the sizes below.  A straight least-squares line is a poor
predictor of the linear coefficient: lower-order terms bias it (for example,
SUM and MAJ over B2 have a $-\Theta(\log n)$ term, and a line gives $4.3n$
although the data fit $4.5n - O(\log n)$).  So `util/asymptotics.py` fits
every model

$$a n + d + [\text{one of } \lceil\log_2(n+1)\rceil,\ \log_2 n,\ \sqrt n] + [c \cdot \mathrm{popcount}(n)] + [\text{terms for } n \bmod 2, 3, 4]$$

to the sizes for $n \ge 8$ and keeps the one with the smallest AICc.  The gray
curve is that model, and the table gives its coefficient $a$.  A "?" means that
the data cannot tell which lower-order term is right: a model with another
log term ($\lceil\log_2(n+1)\rceil$, $\log_2 n$, $\sqrt n$ or none) is almost
as good (AICc within 10) but gives $a$ that differs by more than 0.1; the
range of these values is given in parentheses.  `util/plot.py` redraws all plots
and writes the coefficients to `util/data/coefficients.json`.
In the table, "predicted" is this coefficient, and "lower" and "upper" are
the linear coefficients of the best known lower and upper bounds from
[Known bounds](#known-bounds) ("–": no bound with an explicit coefficient is
known).

| function | basis | lower | predicted | upper |
|---|---|:---:|:---:|:---:|
| majority | b2 | 2.5 | 4.60 | 4.5 |
| majority | u2 | 2.5 | 7.08 | 7 |
| mod3 | b2 | 2.5 | 3.00 | 3 |
| mod3 | u2 | 4 | 5.50 | 5.5 |
| mod4 | b2 | 2.5 | 2.50 | 2.5 |
| mod4 | u2 | 4 | 5.00 | 5 |
| sort | b2 | 3 | 6.59 ? (6.40–6.63) | 6.5 |
| sort | u2 | 3 | 9.04 | – |
| sum | b2 | 2.5 | 4.54 | 4.5 |
| sum | u2 | 4 | 7.00 | 7 |
| threshold2 | b2 | 2 | 2.11 ? (1.91–2.11) | 2 |
| threshold2 | u2 | 2 | 2.13 ? (1.91–2.13) | 2 |
| threshold3 | b2 | 2 | 2.70 ? (2.70–2.91) | 3 |
| threshold3 | u2 | 2 | 2.74 ? (2.74–2.94) | 3 |
| threshold4 | b2 | 2 | 3.18 ? (3.18–3.50) | 3.5 |
| threshold4 | u2 | 2 | 4.50 ? (4.18–4.50) | 4 |
| exact2 | b2 | 2 | 2.90 ? (2.66–2.90) | 4.5 |
| exact2 | u2 | 2 | 2.76 ? (2.76–2.95) | 7 |
| exact3 | b2 | 2 | 3.77 | 4.5 |
| exact3 | u2 | 2 | 4.13 ? (4.13–4.52) | 7 |

A predicted coefficient above the upper one does not mean that the circuits
here are larger than the known constructions: the fit extrapolates from
$n \le 63$, where lower-order terms still matter.  Compared with the explicit
bounds themselves, the sizes here are smaller for every $n \le 63$:
$\mathrm{MAJ}$ over b2 is at most $4.5n - 2m - 4$ (the [GKL25] bound for
$\mathrm{SUM}$ alone, before comparing the sum with $n/2$), $\mathrm{MAJ}$
over u2 is at most $7n - 13$, and $\mathrm{SORT}$ over b2 is at most
$6.5n - 11$.  The bounds for $\mathrm{THR}_4$ ($3.5n + o(n)$ over b2 and
$4n + o(n)$ over u2) have no explicit $o(n)$ term.  The pairing construction
behind the u2 bound ($u_i = x_{2i-1} \lor x_{2i}$, $a_i = x_{2i-1} \land x_{2i}$,
$\mathrm{THR}_4(x) = T_4(u) \lor (T_3(u) \land T_1(a)) \lor T_2(a)$, applied
recursively) and the b2 one (a chain of full adders, then $\mathrm{THR}_2$ of
the carries) are implemented in `util/thr_pairs.py` and `util/thr4_carries.py`;
for $n \le 63$ neither beats the circuits here, because the $\mathrm{THR}_2$
parts cost $2n + \Theta(\sqrt n)$.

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
| 6 | 13 / 15 | 12 / 21 | 12 / 21 | 21 / 24 | 16 / 24 | 13 / 13 | 13 / 15 | 13 / 15 | 13 / 17 | 11 / 19 |
| 7 | 16 / 20 | 16 / 26 | 14 / 26 | 27 / 32 | 19 / 28 | 16 / 16 | 17 / 18 | 16 / 20 | 17 / 20 | 16 / 24 |
| 8 | 21 / 25 | 19 / 31 | 16 / 32 | 33 / 38 | 25 / 37 | 19 / 19 | 21 / 21 | 21 / 25 | 20 / 23 | 22 / 29 |
| 9 | 23 / 30 | 21 / 37 | 19 / 36 | 37 / 46 | 27 / 41 | 21 / 21 | 24 / 24 | 24 / 30 | 23 / 28 | 24 / 34 |
| 10 | 28 / 35 | 25 / 42 | 22 / 42 | 43 / 58 | 31 / 48 | 24 / 24 | 28 / 29 | 29 / 35 | 28 / 31 | 29 / 39 |
| 11 | 31 / 42 | 28 / 48 | 24 / 46 | 49 / 63 | 34 / 52 | 27 / 27 | 31 / 32 | 32 / 40 | 30 / 34 | 32 / 44 |
| 12 | 38 / 49 | 30 / 53 | 26 / 52 | 56 / 73 | 41 / 62 | 29 / 29 | 34 / 35 | 37 / 45 | 34 / 37 | 35 / 49 |
| 13 | 39 / 54 | 34 / 59 | 29 / 56 | 62 / 80 | 43 / 66 | 32 / 32 | 38 / 38 | 39 / 50 | 38 / 40 | 40 / 54 |
| 14 | 44 / 62 | 37 / 64 | 32 / 62 | 65 / 90 | 48 / 73 | 34 / 35 | 41 / 41 | 44 / 55 | 41 / 43 | 44 / 59 |
| 15 | 47 / 66 | 39 / 70 | 34 / 66 | 73 / 96 | 51 / 77 | 37 / 37 | 44 / 44 | 47 / 60 | 44 / 46 | 48 / 64 |
| 16 | 55 / 74 | 43 / 75 | 36 / 72 | 79 / 108 | 59 / 89 | 39 / 39 | 47 / 47 | 52 / 67 | 47 / 49 | 51 / 69 |
| 17 | 57 / 85 | 46 / 81 | 39 / 76 | 88 / 113 | 61 / 93 | 42 / 42 | 50 / 50 | 54 / 72 | 51 / 54 | 55 / 74 |
| 18 | 61 / 86 | 48 / 86 | 42 / 82 | 93 / 122 | 65 / 100 | 44 / 45 | 54 / 55 | 62 / 77 | 54 / 57 | 59 / 79 |
| 19 | 64 / 93 | 52 / 92 | 44 / 86 | 98 / 127 | 68 / 104 | 46 / 47 | 57 / 58 | 65 / 81 | 57 / 60 | 64 / 84 |
| 20 | 71 / 100 | 55 / 97 | 46 / 92 | 107 / 143 | 74 / 114 | 49 / 49 | 61 / 61 | 70 / 87 | 61 / 63 | 66 / 89 |
| 21 | 73 / 108 | 57 / 103 | 49 / 96 | 112 / 148 | 77 / 118 | 51 / 51 | 64 / 64 | 73 / 92 | 64 / 66 | 70 / 94 |
| 22 | 77 / 112 | 61 / 108 | 52 / 102 | 117 / 158 | 81 / 125 | 54 / 55 | 67 / 67 | 75 / 96 | 67 / 69 | 73 / 99 |
| 23 | 80 / 116 | 64 / 114 | 54 / 106 | 122 / 163 | 84 / 129 | 56 / 57 | 70 / 70 | 81 / 101 | 70 / 72 | 78 / 106 |
| 24 | 89 / 126 | 66 / 119 | 56 / 112 | 134 / 180 | 93 / 142 | 58 / 59 | 73 / 73 | 85 / 106 | 73 / 75 | 81 / 109 |
| 25 | 92 / 137 | 70 / 125 | 59 / 116 | 138 / 184 | 95 / 146 | 60 / 61 | 76 / 76 | 88 / 110 | 76 / 78 | 86 / 114 |
| 26 | 97 / 140 | 73 / 130 | 62 / 122 | 146 / 194 | 99 / 153 | 63 / 63 | 79 / 79 | 93 / 115 | 79 / 81 | 89 / 121 |
| 27 | 99 / 145 | 75 / 136 | 64 / 126 | 149 / 199 | 102 / 157 | 65 / 65 | 82 / 82 | 96 / 120 | 82 / 84 | 94 / 126 |
| 28 | 106 / 152 | 79 / 141 | 66 / 132 | 158 / 212 | 110 / 167 | 68 / 69 | 85 / 85 | 100 / 125 | 85 / 87 | 98 / 131 |
| 29 | 108 / 160 | 82 / 147 | 69 / 136 | 162 / 217 | 112 / 171 | 70 / 71 | 88 / 88 | 103 / 130 | 88 / 90 | 101 / 134 |
| 30 | 112 / 164 | 84 / 152 | 72 / 142 | 167 / 226 | 116 / 178 | 72 / 73 | 91 / 91 | 108 / 135 | 91 / 95 | 106 / 141 |
| 31 | 115 / 168 | 88 / 158 | 74 / 146 | 171 / 231 | 119 / 182 | 74 / 75 | 96 / 96 | 111 / 139 | 95 / 98 | 108 / 145 |
| 32 | 124 / 181 | 91 / 163 | 76 / 152 | 189 / 247 | 129 / 197 | 76 / 77 | 98 / 99 | 115 / 144 | 98 / 101 | 110 / 150 |
| 33 | 127 / 192 | 93 / 169 | 79 / 156 | 193 / 252 | 131 / 201 | 79 / 79 | 101 / 102 | 118 / 148 | 101 / 104 | 115 / 153 |
| 34 | 133 / 197 | 97 / 174 | 82 / 162 | 203 / 261 | 135 / 208 | 82 / 83 | 105 / 105 | 123 / 154 | 105 / 107 | 117 / 160 |
| 35 | 134 / 200 | 100 / 180 | 84 / 166 | 206 / 270 | 138 / 212 | 84 / 85 | 108 / 108 | 126 / 159 | 108 / 110 | 122 / 165 |
| 36 | 141 / 209 | 102 / 185 | 86 / 172 | 212 / 279 | 145 / 222 | 86 / 87 | 111 / 111 | 130 / 164 | 111 / 113 | 125 / 170 |
| 37 | 142 / 216 | 106 / 191 | 89 / 176 | 218 / 285 | 147 / 226 | 88 / 89 | 114 / 114 | 133 / 168 | 113 / 116 | 130 / 173 |
| 38 | 146 / 220 | 109 / 196 | 92 / 182 | 221 / 296 | 151 / 233 | 90 / 91 | 117 / 117 | 137 / 173 | 117 / 119 | 132 / 179 |
| 39 | 149 / 223 | 111 / 202 | 94 / 186 | 228 / 302 | 154 / 237 | 92 / 93 | 120 / 120 | 140 / 177 | 120 / 122 | 137 / 182 |
| 40 | 157 / 240 | 115 / 207 | 96 / 192 | 241 / 320 | 163 / 250 | 94 / 95 | 123 / 123 | 145 / 182 | 123 / 125 | 143 / 188 |
| 41 | 161 / 244 | 118 / 213 | 99 / 196 | 244 / 326 | 165 / 254 | 96 / 99 | 126 / 126 | 148 / 186 | 126 / 128 | 145 / 191 |
| 42 | 165 / 248 | 120 / 218 | 102 / 202 | 250 / 334 | 169 / 261 | 100 / 101 | 129 / 129 | 152 / 191 | 129 / 131 | 147 / 196 |
| 43 | 168 / 252 | 124 / 224 | 104 / 206 | 255 / 339 | 172 / 265 | 102 / 103 | 131 / 132 | 155 / 195 | 132 / 134 | 152 / 200 |
| 44 | 174 / 259 | 127 / 229 | 106 / 212 | 262 / 352 | 179 / 275 | 104 / 105 | 135 / 135 | 160 / 201 | 135 / 137 | 156 / 207 |
| 45 | 176 / 266 | 129 / 235 | 109 / 216 | 267 / 358 | 181 / 279 | 106 / 107 | 138 / 138 | 163 / 206 | 138 / 140 | 160 / 212 |
| 46 | 180 / 270 | 133 / 240 | 112 / 222 | 271 / 366 | 185 / 286 | 108 / 109 | 141 / 141 | 167 / 211 | 141 / 143 | 162 / 217 |
| 47 | 183 / 274 | 136 / 246 | 114 / 226 | 275 / 371 | 188 / 290 | 110 / 111 | 144 / 144 | 170 / 215 | 144 / 146 | 167 / 221 |
| 48 | 195 / 288 | 138 / 251 | 116 / 232 | 298 / 391 | 199 / 306 | 112 / 113 | 147 / 147 | 174 / 220 | 147 / 149 | 172 / 226 |
| 49 | 200 / 302 | 142 / 257 | 119 / 236 | 301 / 396 | 201 / 310 | 114 / 117 | 150 / 150 | 177 / 224 | 150 / 152 | 176 / 230 |
| 50 | 203 / 307 | 145 / 262 | 122 / 242 | 307 / 406 | 206 / 317 | 116 / 119 | 153 / 153 | 181 / 229 | 154 / 157 | 178 / 234 |
| 51 | 205 / 311 | 147 / 268 | 124 / 246 | 311 / 413 | 209 / 321 | 120 / 121 | 156 / 156 | 184 / 233 | 156 / 158 | 183 / 238 |
| 52 | 212 / 318 | 151 / 273 | 126 / 252 | 319 / 424 | 216 / 331 | 122 / 123 | 159 / 159 | 189 / 238 | 159 / 161 | 186 / 244 |
| 53 | 217 / 323 | 154 / 279 | 129 / 256 | 321 / 429 | 217 / 335 | 124 / 125 | 162 / 162 | 192 / 242 | 162 / 164 | 190 / 248 |
| 54 | 219 / 329 | 156 / 284 | 132 / 262 | 326 / 437 | 221 / 342 | 126 / 127 | 165 / 165 | 196 / 247 | 165 / 167 | 193 / 253 |
| 55 | 222 / 331 | 160 / 290 | 134 / 266 | 330 / 442 | 224 / 346 | 128 / 129 | 168 / 168 | 199 / 251 | 168 / 170 | 197 / 257 |
| 56 | 228 / 343 | 163 / 295 | 136 / 272 | 341 / 460 | 234 / 359 | 130 / 131 | 171 / 171 | 204 / 258 | 171 / 173 | 203 / 264 |
| 57 | 232 / 353 | 165 / 301 | 139 / 276 | 344 / 465 | 236 / 363 | 132 / 133 | 174 / 174 | 207 / 262 | 174 / 176 | 206 / 268 |
| 58 | 237 / 358 | 169 / 306 | 142 / 282 | 349 / 473 | 240 / 370 | 134 / 137 | 177 / 177 | 211 / 267 | 177 / 179 | 210 / 273 |
| 59 | 239 / 361 | 172 / 312 | 144 / 286 | 353 / 478 | 243 / 374 | 136 / 139 | 180 / 180 | 214 / 271 | 180 / 182 | 212 / 277 |
| 60 | 245 / 368 | 174 / 317 | 146 / 292 | 361 / 491 | 250 / 384 | 138 / 141 | 183 / 183 | 218 / 276 | 183 / 185 | 215 / 281 |
| 61 | 249 / 375 | 178 / 323 | 149 / 296 | 364 / 496 | 252 / 388 | 142 / 143 | 186 / 186 | 221 / 280 | 186 / 188 | 221 / 286 |
| 62 | 251 / 379 | 181 / 328 | 152 / 302 | 369 / 505 | 256 / 395 | 144 / 145 | 189 / 189 | 225 / 286 | 189 / 191 | 222 / 290 |
| 63 | 254 / 382 | 183 / 334 | 154 / 306 | 373 / 510 | 259 / 399 | 146 / 147 | 192 / 192 | 228 / 289 | 192 / 194 | 227 / 295 |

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

