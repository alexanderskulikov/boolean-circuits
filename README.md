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

Red points are the sizes below; the gray line is the least-squares fit
(`util/plot.py` redraws all plots).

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
| 6 | 13 / 15 | 12 / 21 | 12 / 22 | 21 / 24 | 16 / 24 | 13 / 13 | 13 / 15 | 13 / 15 | 13 / 17 | 11 / 19 |
| 7 | 16 / 20 | 16 / 26 | 14 / 26 | 27 / 32 | 19 / 28 | 16 / 16 | 17 / 18 | 16 / 20 | 17 / 20 | 16 / 24 |
| 8 | 21 / 25 | 19 / 31 | 16 / 32 | 33 / 38 | 25 / 37 | 19 / 19 | 21 / 21 | 21 / 25 | 20 / 23 | 22 / 29 |
| 9 | 23 / 30 | 21 / 37 | 19 / 36 | 37 / 46 | 27 / 41 | 21 / 21 | 24 / 24 | 24 / 30 | 23 / 28 | 24 / 34 |
| 10 | 28 / 35 | 25 / 42 | 22 / 42 | 43 / 58 | 31 / 48 | 24 / 25 | 28 / 29 | 29 / 35 | 28 / 31 | 29 / 39 |
| 11 | 31 / 42 | 28 / 48 | 24 / 46 | 49 / 63 | 34 / 52 | 27 / 27 | 31 / 32 | 32 / 40 | 30 / 34 | 32 / 44 |
| 12 | 38 / 49 | 30 / 53 | 26 / 52 | 58 / 75 | 41 / 62 | 29 / 29 | 34 / 35 | 39 / 45 | 34 / 37 | 35 / 49 |
| 13 | 39 / 56 | 34 / 59 | 29 / 56 | 62 / 80 | 43 / 66 | 32 / 32 | 38 / 38 | 39 / 50 | 38 / 40 | 40 / 54 |
| 14 | 44 / 63 | 37 / 64 | 32 / 62 | 68 / 90 | 48 / 73 | 34 / 35 | 41 / 41 | 44 / 55 | 41 / 43 | 44 / 59 |
| 15 | 47 / 66 | 39 / 70 | 34 / 66 | 73 / 96 | 51 / 77 | 37 / 37 | 44 / 44 | 47 / 60 | 44 / 46 | 48 / 64 |
| 16 | 55 / 74 | 43 / 75 | 36 / 72 | 80 / 108 | 59 / 89 | 39 / 39 | 47 / 47 | 52 / 67 | 47 / 49 | 51 / 69 |
| 17 | 57 / 85 | 46 / 81 | 39 / 76 | 88 / 113 | 61 / 93 | 42 / 43 | 50 / 50 | 54 / 72 | 51 / 54 | 55 / 74 |
| 18 | 61 / 89 | 48 / 86 | 42 / 82 | 93 / 122 | 65 / 100 | 44 / 45 | 54 / 55 | 62 / 77 | 54 / 57 | 59 / 79 |
| 19 | 64 / 93 | 52 / 92 | 44 / 86 | 98 / 129 | 68 / 104 | 46 / 47 | 57 / 58 | 65 / 81 | 57 / 60 | 64 / 84 |
| 20 | 71 / 101 | 55 / 97 | 46 / 92 | 107 / 143 | 74 / 114 | 49 / 49 | 61 / 61 | 70 / 87 | 61 / 63 | 66 / 89 |
| 21 | 73 / 108 | 57 / 103 | 49 / 96 | 112 / 148 | 77 / 118 | 51 / 51 | 64 / 64 | 73 / 92 | 64 / 66 | 70 / 94 |
| 22 | 77 / 112 | 61 / 108 | 52 / 102 | 118 / 158 | 81 / 125 | 54 / 55 | 67 / 67 | 78 / 96 | 67 / 69 | 73 / 99 |
| 23 | 80 / 116 | 64 / 114 | 54 / 106 | 122 / 163 | 84 / 129 | 56 / 57 | 70 / 70 | 81 / 101 | 70 / 72 | 78 / 106 |
| 24 | 89 / 127 | 66 / 119 | 56 / 112 | 134 / 180 | 93 / 142 | 58 / 59 | 73 / 73 | 85 / 106 | 73 / 75 | 81 / 109 |
| 25 | 92 / 137 | 70 / 125 | 59 / 116 | 140 / 185 | 95 / 146 | 60 / 61 | 76 / 76 | 88 / 110 | 76 / 78 | 86 / 114 |
| 26 | 97 / 142 | 73 / 130 | 62 / 122 | 146 / 194 | 99 / 153 | 63 / 63 | 79 / 79 | 93 / 115 | 79 / 81 | 89 / 121 |
| 27 | 100 / 145 | 75 / 136 | 64 / 126 | 149 / 199 | 102 / 157 | 65 / 65 | 82 / 82 | 96 / 120 | 82 / 84 | 94 / 126 |
| 28 | 106 / 152 | 79 / 141 | 66 / 132 | 158 / 212 | 110 / 167 | 68 / 69 | 85 / 85 | 100 / 125 | 85 / 87 | 98 / 131 |
| 29 | 108 / 160 | 82 / 147 | 69 / 136 | 163 / 217 | 112 / 171 | 70 / 71 | 88 / 88 | 103 / 130 | 88 / 90 | 101 / 134 |
| 30 | 112 / 164 | 84 / 152 | 72 / 142 | 169 / 226 | 116 / 178 | 72 / 73 | 91 / 91 | 108 / 135 | 91 / 95 | 106 / 141 |
| 31 | 115 / 168 | 88 / 158 | 74 / 146 | 174 / 231 | 119 / 182 | 74 / 75 | 96 / 96 | 111 / 139 | 95 / 98 | 108 / 146 |
| 32 | 124 / 181 | 91 / 163 | 76 / 152 | 190 / 250 | 129 / 197 | 76 / 77 | 98 / 99 | 115 / 144 | 99 / 101 | 110 / 151 |
| 33 | 128 / 192 | 93 / 169 | 79 / 156 | 200 / 253 | 131 / 201 | 79 / 79 | 102 / 102 | 118 / 148 | 102 / 104 | 115 / 156 |
| 34 | 133 / 197 | 97 / 174 | 82 / 162 | 204 / 264 | 135 / 208 | 82 / 83 | 105 / 105 | 123 / 154 | 105 / 107 | 117 / 163 |
| 35 | 134 / 200 | 100 / 180 | 84 / 166 | 208 / 270 | 138 / 212 | 84 / 85 | 108 / 108 | 126 / 159 | 108 / 110 | 122 / 166 |
| 36 | 141 / 209 | 102 / 185 | 86 / 172 | 212 / 280 | 145 / 222 | 86 / 87 | 111 / 111 | 130 / 164 | 111 / 113 | 125 / 171 |
| 37 | 142 / 216 | 106 / 191 | 89 / 176 | 220 / 285 | 147 / 226 | 88 / 89 | 114 / 114 | 133 / 168 | 114 / 116 | 130 / 176 |
| 38 | 146 / 220 | 109 / 196 | 92 / 182 | 227 / 297 | 151 / 233 | 90 / 91 | 117 / 117 | 137 / 173 | 117 / 119 | 132 / 183 |
| 39 | 149 / 223 | 111 / 202 | 94 / 186 | 229 / 302 | 154 / 237 | 92 / 93 | 120 / 120 | 140 / 177 | 120 / 122 | 137 / 186 |
| 40 | 157 / 240 | 115 / 207 | 96 / 192 | 241 / 320 | 163 / 250 | 94 / 95 | 123 / 123 | 145 / 182 | 123 / 125 | 143 / 193 |
| 41 | 161 / 244 | 118 / 213 | 99 / 196 | 245 / 326 | 165 / 254 | 96 / 99 | 126 / 126 | 148 / 186 | 126 / 128 | 145 / 196 |
| 42 | 166 / 248 | 120 / 218 | 102 / 202 | 250 / 334 | 169 / 261 | 100 / 101 | 129 / 129 | 152 / 191 | 129 / 131 | 147 / 203 |
| 43 | 168 / 252 | 124 / 224 | 104 / 206 | 256 / 339 | 172 / 265 | 102 / 103 | 131 / 134 | 155 / 195 | 132 / 134 | 152 / 206 |
| 44 | 174 / 259 | 127 / 229 | 106 / 212 | 262 / 352 | 179 / 275 | 104 / 105 | 135 / 137 | 160 / 201 | 135 / 137 | 156 / 211 |
| 45 | 176 / 266 | 129 / 235 | 109 / 216 | 268 / 358 | 181 / 279 | 106 / 107 | 138 / 138 | 163 / 206 | 138 / 140 | 160 / 218 |
| 46 | 180 / 270 | 133 / 240 | 112 / 222 | 275 / 366 | 185 / 286 | 108 / 109 | 141 / 141 | 167 / 211 | 143 / 147 | 162 / 222 |
| 47 | 183 / 274 | 136 / 246 | 114 / 226 | 275 / 371 | 188 / 290 | 110 / 111 | 144 / 144 | 170 / 215 | 144 / 146 | 167 / 227 |
| 48 | 195 / 288 | 138 / 251 | 116 / 232 | 299 / 391 | 199 / 306 | 112 / 113 | 147 / 147 | 174 / 220 | 147 / 149 | 172 / 233 |
| 49 | 200 / 304 | 142 / 257 | 119 / 236 | 306 / 396 | 201 / 310 | 114 / 117 | 150 / 150 | 177 / 224 | 150 / 152 | 176 / 238 |
| 50 | 203 / 309 | 145 / 262 | 122 / 242 | 308 / 406 | 206 / 317 | 116 / 119 | 153 / 153 | 181 / 229 | 154 / 157 | 179 / 245 |
| 51 | 205 / 313 | 147 / 268 | 124 / 246 | 316 / 413 | 209 / 321 | 120 / 121 | 156 / 156 | 184 / 233 | 156 / 158 | 185 / 239 |
| 52 | 212 / 318 | 151 / 273 | 126 / 252 | 323 / 424 | 216 / 331 | 122 / 123 | 159 / 159 | 189 / 238 | 159 / 161 | 187 / 251 |
| 53 | 217 / 323 | 154 / 279 | 129 / 256 | 328 / 429 | 217 / 335 | 124 / 125 | 162 / 162 | 192 / 242 | 162 / 164 | 190 / 258 |
| 54 | 219 / 329 | 156 / 284 | 132 / 262 | 334 / 437 | 222 / 342 | 126 / 127 | 165 / 165 | 196 / 247 | 165 / 167 | 194 / 262 |
| 55 | 222 / 331 | 160 / 290 | 134 / 266 | 338 / 442 | 224 / 346 | 128 / 129 | 168 / 168 | 199 / 251 | 168 / 170 | 197 / 266 |
| 56 | 228 / 343 | 163 / 295 | 136 / 272 | 344 / 460 | 234 / 359 | 130 / 131 | 171 / 171 | 204 / 258 | 171 / 173 | 203 / 272 |
| 57 | 232 / 353 | 165 / 301 | 139 / 276 | 349 / 465 | 236 / 363 | 132 / 133 | 174 / 174 | 207 / 262 | 174 / 176 | 206 / 275 |
| 58 | 237 / 358 | 169 / 306 | 142 / 282 | 355 / 473 | 240 / 370 | 134 / 137 | 177 / 177 | 211 / 267 | 177 / 179 | 210 / 281 |
| 59 | 239 / 361 | 172 / 312 | 144 / 286 | 358 / 478 | 243 / 374 | 136 / 139 | 180 / 180 | 214 / 271 | 180 / 182 | 212 / 286 |
| 60 | 245 / 368 | 174 / 317 | 146 / 292 | 365 / 491 | 250 / 384 | 138 / 141 | 183 / 183 | 218 / 276 | 183 / 185 | 215 / 290 |
| 61 | 249 / 375 | 178 / 323 | 149 / 296 | 370 / 496 | 252 / 388 | 142 / 143 | 186 / 186 | 221 / 280 | 186 / 188 | 221 / 296 |
| 62 | 251 / 379 | 181 / 328 | 152 / 302 | 377 / 505 | 256 / 395 | 144 / 145 | 189 / 189 | 225 / 286 | 189 / 191 | 222 / 301 |
| 63 | 254 / 382 | 183 / 334 | 154 / 306 | 380 / 510 | 259 / 399 | 146 / 147 | 192 / 192 | 228 / 289 | 192 / 194 | 227 / 310 |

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

