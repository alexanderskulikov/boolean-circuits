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

{{COEFFICIENTS}}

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

