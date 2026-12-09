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

{{BOUNDS}}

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

{{FORECASTS}}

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

{{PLOTS}}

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

{{TABLE}}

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

