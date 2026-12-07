# Small circuits for symmetric Boolean functions

This repository collects efficient (small) Boolean circuits for eight
symmetric functions — majority, MOD3, sorting, summation, two threshold and
two exact functions — for every $n = 2, \dots, 31$ inputs, over two bases:

* **b2**: all binary Boolean functions (B2); NOT gates are free.
* **u2**: all binary Boolean functions except XOR and XNOR (U2); NOT gates are
  free.  Equivalently, an AIG whose size is the number of AND gates.

The size of a circuit is the number of binary gates (NOT and BUFF gates are
not counted).

## Functions

All eight functions are symmetric: they depend only on the number of ones
in the input,

$$s = x_1 + x_2 + \dotsb + x_n .$$

| function | folder | outputs | definition |
|---|---|---|---|
| $\operatorname{MAJ}_n$ | `majority` | 1 | $[s > n/2]$ (for even $n$, a tie gives 0) |
| $\operatorname{MOD3}_n$ | `mod3` | 1 | $[s \equiv 0 \pmod 3]$ |
| $\operatorname{SORT}_n$ | `sort` | $n$ | the input bits sorted ascending: $y_i = [s \ge n+1-i]$, so $y_1 \le \dotsb \le y_n$ |
| $\operatorname{SUM}_n$ | `sum` | $\lceil \log_2(n+1) \rceil$ | the binary representation of $s$; output $s_j$ is bit $j$ ($s_0$ is the least significant) |
| $\operatorname{THR}_2$ | `threshold2` | 1 | $[s \ge 2]$ |
| $\operatorname{THR}_3$ | `threshold3` | 1 | $[s \ge 3]$ |
| $\operatorname{EXACT}_2$ | `exact2` | 1 | $[s = 2]$ |
| $\operatorname{EXACT}_3$ | `exact3` | 1 | $[s = 3]$ |

MAJ, SORT and SUM are defined as in [arXiv:2412.14933](https://arxiv.org/abs/2412.14933);
MOD3 is $\operatorname{MOD}_n^{3,0}$ of [arXiv:2102.12579](https://arxiv.org/abs/2102.12579).
For $n = 2$, $\operatorname{THR}_3$ and $\operatorname{EXACT}_3$ are the constant 0,
so those files are missing.

## Contributing

Any improvement is welcome!  If you have a smaller circuit for any function,
$n$ and basis, please open a pull request that replaces the file (with the new
size in its name).  Please run `python util/verify.py <file>` first: it checks
the circuit on all $2^n$ inputs and checks the size in the file name.

## Plots

Red points are the sizes below; the gray line is the least-squares fit
(`util/plot.py` redraws all plots).

| b2 | u2 |
|---|---|
| ![majority b2](majority/majority_b2.png) | ![majority u2](majority/majority_u2.png) |
| ![mod3 b2](mod3/mod3_b2.png) | ![mod3 u2](mod3/mod3_u2.png) |
| ![sort b2](sort/sort_b2.png) | ![sort u2](sort/sort_u2.png) |
| ![sum b2](sum/sum_b2.png) | ![sum u2](sum/sum_u2.png) |
| ![threshold2 b2](threshold2/threshold2_b2.png) | ![threshold2 u2](threshold2/threshold2_u2.png) |
| ![threshold3 b2](threshold3/threshold3_b2.png) | ![threshold3 u2](threshold3/threshold3_u2.png) |
| ![exact2 b2](exact2/exact2_b2.png) | ![exact2 u2](exact2/exact2_u2.png) |
| ![exact3 b2](exact3/exact3_b2.png) | ![exact3 u2](exact3/exact3_u2.png) |

## Files

`<function>/<function>_<basis>_nNN_sizeS.bench`, for example
`sum/sum_b2_n05_size11.bench`.  Inputs are `x1..xn`; outputs are named as in the
table above.  The first comment lines say where the circuit comes from.
Every circuit was verified on all 2^n inputs (`util/verify.py`; for n = 31
this is 2^31 inputs, done in chunks with 64-bit words).

## Sizes

Each cell is `b2 / u2`.  **Bold**: proven optimal by exact SAT-based
synthesis (all smaller sizes are UNSAT).

| n | majority | mod3 | sort | sum | threshold2 | threshold3 | exact2 | exact3 |
|---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 2 | **1** / **1** | **1** / **1** | **2** / **2** | **2** / **3** | **1** / **1** | – / – | **1** / **1** | – / – |
| 3 | **4** / **4** | **3** / **5** | **6** / **6** | **5** / **7** | **4** / **4** | **2** / **2** | **4** / **6** | **2** / **2** |
| 4 | **7** / **7** | **7** / 10 | 10 / **10** | 9 / 13 | **7** / **7** | **7** / **7** | **6** / 9 | **7** / 9 |
| 5 | 9 / 10 | 10 / 15 | 16 / 18 | 11 / 17 | 10 / 10 | 9 / 10 | 9 / 14 | 9 / 14 |
| 6 | 13 / 15 | 12 / 21 | 23 / 24 | 16 / 24 | 13 / 13 | 13 / 15 | 13 / 17 | 11 / 19 |
| 7 | 17 / 20 | 16 / 26 | 27 / 32 | 19 / 28 | 16 / 16 | 18 / 18 | 18 / 20 | 16 / 24 |
| 8 | 21 / 25 | 19 / 31 | 34 / 38 | 25 / 37 | 19 / 19 | 21 / 21 | 21 / 23 | 22 / 29 |
| 9 | 23 / 30 | 21 / 37 | 37 / 46 | 27 / 41 | 21 / 21 | 24 / 24 | 24 / 28 | 24 / 34 |
| 10 | 29 / 37 | 25 / 42 | 43 / 58 | 31 / 48 | 25 / 25 | 29 / 29 | 29 / 31 | 29 / 41 |
| 11 | 31 / 42 | 28 / 48 | 49 / 63 | 34 / 52 | 27 / 27 | 32 / 32 | 32 / 34 | 32 / 46 |
| 12 | 38 / 49 | 30 / 53 | 58 / 75 | 41 / 62 | 29 / 29 | 35 / 35 | 35 / 37 | 35 / 49 |
| 13 | 42 / 58 | 34 / 59 | 62 / 80 | 43 / 66 | 32 / 32 | 38 / 38 | 38 / 40 | 40 / 56 |
| 14 | 45 / 65 | 37 / 64 | 68 / 92 | 48 / 73 | 35 / 35 | 41 / 41 | 41 / 43 | 45 / 61 |
| 15 | 48 / 66 | 39 / 70 | 73 / 96 | 51 / 77 | 37 / 37 | 44 / 44 | 44 / 46 | 48 / 66 |
| 16 | 55 / 76 | 43 / 75 | 82 / 120 | 59 / 89 | 39 / 39 | 47 / 47 | 47 / 49 | 52 / 71 |
| 17 | 61 / 90 | 46 / 81 | 91 / 114 | 61 / 93 | 43 / 43 | 50 / 50 | 51 / 54 | 55 / 74 |
| 18 | 64 / 95 | 48 / 86 | 99 / 122 | 65 / 100 | 45 / 45 | 55 / 55 | 55 / 57 | 59 / 81 |
| 19 | 64 / 102 | 52 / 92 | 100 / 130 | 68 / 104 | 47 / 47 | 57 / 58 | 58 / 60 | 64 / 84 |
| 20 | 71 / 101 | 55 / 97 | 112 / 144 | 75 / 114 | 49 / 49 | 61 / 61 | 61 / 63 | 68 / 91 |
| 21 | 76 / 108 | 57 / 103 | 113 / 149 | 77 / 118 | 53 / 53 | 64 / 64 | 64 / 66 | 71 / 96 |
| 22 | 79 / 112 | 61 / 108 | 119 / 158 | 81 / 125 | 55 / 55 | 69 / 69 | 71 / 71 | 88 / 107 |
| 23 | 82 / 116 | 64 / 114 | 122 / 163 | 84 / 129 | 57 / 57 | 70 / 70 | 70 / 72 | 79 / 106 |
| 24 | 89 / 127 | 66 / 119 | 139 / 180 | 94 / 142 | 59 / 59 | 73 / 73 | 73 / 75 | 81 / 111 |
| 25 | 96 / 138 | 70 / 125 | 142 / 185 | 96 / 146 | 61 / 61 | 76 / 76 | 76 / 78 | 86 / 116 |
| 26 | 99 / 143 | 73 / 130 | 148 / 195 | 99 / 153 | 65 / 65 | 79 / 79 | 79 / 81 | 91 / 121 |
| 27 | 101 / 147 | 75 / 136 | 151 / 199 | 102 / 157 | 67 / 67 | 82 / 82 | 82 / 84 | 94 / 126 |
| 28 | 106 / 154 | 79 / 141 | 158 / 212 | 110 / 167 | 69 / 69 | 85 / 85 | 85 / 87 | 98 / 131 |
| 29 | 109 / 161 | 82 / 147 | 163 / 217 | 112 / 171 | 71 / 71 | 88 / 88 | 88 / 90 | 101 / 134 |
| 30 | 114 / 164 | 84 / 152 | 169 / 226 | 116 / 178 | 73 / 73 | 91 / 91 | 91 / 95 | 106 / 141 |
| 31 | 117 / 169 | 88 / 158 | 174 / 231 | 119 / 182 | 77 / 77 | 96 / 96 | 95 / 98 | 108 / 146 |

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
* `chain.py`: for `mod3`, `threshold2`, `threshold3`, `exact2`.  The count of
  ones is reduced to a state (c mod 3, or min(c, K)) and passed along a chain
  of blocks on two wires.  Every block (first block on j inputs, middle block
  on 2 wires + k inputs, last block) is found by exact synthesis for every
  encoding of the states by the 4 codes (several codes may encode the same
  state); a dynamic program picks the best chain for each n.  This
  generalizes the MOD3 construction of arXiv:2102.12579.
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

