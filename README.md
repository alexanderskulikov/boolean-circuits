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
| $\mathrm{MAJ}$ | `majority` | 1 | $[s > n/2]$ (for even $n$, a tie gives 0) |
| $\mathrm{MOD}_3$ | `mod3` | 1 | $[s \equiv 0 \pmod 3]$ |
| $\mathrm{SORT}$ | `sort` | $n$ | the input bits sorted ascending: $y_i = [s \ge n+1-i]$, so $y_1 \le \dotsb \le y_n$ |
| $\mathrm{SUM}$ | `sum` | $\lceil \log_2(n+1) \rceil$ | the binary representation of $s$; output $s_j$ is bit $j$ ($s_0$ is the least significant) |
| $\mathrm{THR}_2$ | `threshold2` | 1 | $[s \ge 2]$ |
| $\mathrm{THR}_3$ | `threshold3` | 1 | $[s \ge 3]$ |
| $\mathrm{EXACT}_2$ | `exact2` | 1 | $[s = 2]$ |
| $\mathrm{EXACT}_3$ | `exact3` | 1 | $[s = 3]$ |

MAJ, SORT and SUM are defined as in [arXiv:2412.14933](https://arxiv.org/abs/2412.14933);
$\mathrm{MOD}_3$ is $\mathrm{MOD}_n^{3,0}$ of [arXiv:2102.12579](https://arxiv.org/abs/2102.12579).
For $n = 2$, $\mathrm{THR}_3$ and $\mathrm{EXACT}_3$ are the constant 0,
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
| 5 | 9 / 10 | 10 / 15 | 15 / 18 | 11 / 17 | 10 / 10 | 9 / 10 | 9 / 14 | 9 / 14 |
| 6 | 13 / 15 | 12 / 21 | 21 / 24 | 16 / 24 | 13 / 13 | 13 / 15 | 13 / 17 | 11 / 19 |
| 7 | 17 / 20 | 16 / 26 | 27 / 32 | 19 / 28 | 16 / 16 | 18 / 18 | 18 / 20 | 16 / 24 |
| 8 | 21 / 25 | 19 / 31 | 34 / 38 | 25 / 37 | 19 / 19 | 21 / 21 | 21 / 23 | 22 / 29 |
| 9 | 23 / 30 | 21 / 37 | 37 / 46 | 27 / 41 | 21 / 21 | 24 / 24 | 23 / 28 | 24 / 34 |
| 10 | 28 / 35 | 25 / 42 | 43 / 58 | 31 / 48 | 24 / 25 | 29 / 29 | 28 / 31 | 29 / 39 |
| 11 | 31 / 42 | 28 / 48 | 49 / 63 | 34 / 52 | 27 / 27 | 31 / 32 | 31 / 34 | 32 / 44 |
| 12 | 38 / 49 | 30 / 53 | 58 / 75 | 41 / 62 | 29 / 29 | 34 / 35 | 34 / 37 | 35 / 49 |
| 13 | 41 / 56 | 34 / 59 | 62 / 80 | 43 / 66 | 32 / 32 | 38 / 38 | 38 / 40 | 40 / 54 |
| 14 | 44 / 63 | 37 / 64 | 68 / 90 | 48 / 73 | 34 / 35 | 41 / 41 | 41 / 43 | 45 / 59 |
| 15 | 48 / 66 | 39 / 70 | 73 / 96 | 51 / 77 | 37 / 37 | 44 / 44 | 44 / 46 | 48 / 66 |
| 16 | 55 / 74 | 43 / 75 | 80 / 120 | 59 / 89 | 39 / 39 | 47 / 47 | 47 / 49 | 52 / 71 |
| 17 | 60 / 85 | 46 / 81 | 88 / 113 | 61 / 93 | 42 / 43 | 50 / 50 | 51 / 54 | 55 / 74 |
| 18 | 61 / 90 | 48 / 86 | 93 / 122 | 65 / 100 | 44 / 45 | 55 / 55 | 55 / 57 | 59 / 81 |
| 19 | 64 / 93 | 52 / 92 | 98 / 130 | 68 / 104 | 46 / 47 | 57 / 58 | 57 / 60 | 64 / 84 |
| 20 | 71 / 101 | 55 / 97 | 110 / 143 | 75 / 114 | 49 / 49 | 61 / 61 | 61 / 63 | 68 / 91 |
| 21 | 73 / 108 | 57 / 103 | 113 / 148 | 77 / 118 | 51 / 51 | 64 / 64 | 64 / 66 | 70 / 96 |
| 22 | 77 / 112 | 61 / 108 | 118 / 158 | 81 / 125 | 54 / 55 | 67 / 67 | 67 / 69 | 73 / 99 |
| 23 | 80 / 116 | 64 / 114 | 122 / 163 | 84 / 129 | 56 / 57 | 70 / 70 | 70 / 72 | 79 / 106 |
| 24 | 89 / 127 | 66 / 119 | 137 / 180 | 94 / 142 | 58 / 59 | 73 / 73 | 73 / 75 | 81 / 111 |
| 25 | 93 / 137 | 70 / 125 | 141 / 185 | 95 / 146 | 60 / 61 | 76 / 76 | 76 / 78 | 86 / 114 |
| 26 | 98 / 143 | 73 / 130 | 147 / 194 | 99 / 153 | 63 / 63 | 79 / 79 | 79 / 81 | 91 / 121 |
| 27 | 100 / 147 | 75 / 136 | 151 / 199 | 102 / 157 | 65 / 65 | 82 / 82 | 82 / 84 | 94 / 126 |
| 28 | 106 / 153 | 79 / 141 | 158 / 212 | 110 / 167 | 68 / 69 | 85 / 85 | 85 / 87 | 98 / 131 |
| 29 | 108 / 161 | 82 / 147 | 163 / 217 | 112 / 171 | 70 / 71 | 88 / 88 | 88 / 90 | 101 / 134 |
| 30 | 112 / 164 | 84 / 152 | 169 / 226 | 116 / 178 | 72 / 73 | 91 / 91 | 91 / 95 | 106 / 141 |
| 31 | 115 / 168 | 88 / 158 | 174 / 231 | 119 / 182 | 74 / 75 | 96 / 96 | 95 / 98 | 108 / 146 |
| 32 | 124 / 187 | 91 / 163 | 214 / 280 | 129 / 197 | 76 / 77 | 103 / 103 | 107 / 107 | 129 / 155 |
| 33 | 136 / 206 | 93 / 169 | 218 / 285 | 131 / 201 | 79 / 79 | 108 / 108 | 112 / 112 | 131 / 160 |
| 34 | 138 / 210 | 97 / 174 | 224 / 293 | 136 / 208 | 82 / 83 | 123 / 123 | 125 / 125 | 136 / 165 |
| 35 | 140 / 214 | 100 / 180 | 228 / 298 | 138 / 212 | 84 / 85 | 126 / 126 | 128 / 128 | 139 / 170 |
| 36 | 145 / 220 | 102 / 185 | 235 / 309 | 145 / 222 | 86 / 87 | 129 / 129 | 131 / 131 | 145 / 177 |
| 37 | 150 / 227 | 106 / 191 | 239 / 314 | 147 / 226 | 88 / 89 | 134 / 134 | 136 / 136 | 147 / 184 |
| 38 | 152 / 231 | 109 / 196 | 245 / 322 | 152 / 233 | 90 / 91 | 137 / 137 | 139 / 139 | 152 / 191 |
| 39 | 155 / 235 | 111 / 202 | 249 / 327 | 154 / 237 | 92 / 93 | 140 / 140 | 142 / 142 | 156 / 202 |
| 40 | 161 / 244 | 115 / 207 | 256 / 341 | 163 / 250 | 94 / 95 | 143 / 143 | 145 / 145 | 165 / 203 |
| 41 | 168 / 255 | 118 / 213 | 260 / 346 | 165 / 254 | 97 / 99 | 146 / 146 | 148 / 148 | 167 / 206 |
| 42 | 170 / 259 | 120 / 218 | 266 / 354 | 170 / 261 | 100 / 101 | 149 / 149 | 151 / 151 | 173 / 211 |
| 43 | 172 / 263 | 124 / 224 | 270 / 359 | 172 / 265 | 102 / 103 | 152 / 152 | 154 / 154 | 176 / 216 |
| 44 | 177 / 269 | 127 / 229 | 278 / 370 | 179 / 275 | 104 / 105 | 155 / 155 | 157 / 157 | 182 / 221 |
| 45 | 182 / 276 | 129 / 235 | 282 / 375 | 181 / 279 | 106 / 107 | 158 / 158 | 162 / 162 | 184 / 226 |
| 46 | 184 / 280 | 133 / 240 | 288 / 383 | 186 / 286 | 108 / 109 | 163 / 163 | 167 / 167 | 189 / 231 |
| 47 | 187 / 284 | 136 / 246 | 292 / 388 | 188 / 290 | 110 / 111 | 168 / 168 | 172 / 172 | 193 / 234 |
| 48 | 195 / 296 | 138 / 251 | 302 / 405 | 200 / 306 | 112 / 113 | 173 / 173 | 177 / 177 | 201 / 239 |
| 49 | 205 / 311 | 142 / 257 | 306 / 410 | 202 / 310 | 115 / 117 | 186 / 194 | 186 / 198 | 203 / 246 |
| 50 | 207 / 315 | 145 / 262 | 312 / 418 | 207 / 317 | 117 / 119 | 190 / 199 | 190 / 203 | 208 / 253 |
| 51 | 209 / 319 | 147 / 268 | 316 / 423 | 209 / 321 | 120 / 121 | 194 / 204 | 194 / 208 | 211 / 260 |
| 52 | 213 / 325 | 151 / 273 | 324 / 434 | 216 / 331 | 122 / 123 | 198 / 209 | 198 / 213 | 217 / 267 |
| 53 | 219 / 332 | 154 / 279 | 328 / 439 | 218 / 335 | 124 / 125 | 202 / 229 | 202 / 231 | 219 / 320 |
| 54 | 222 / 336 | 156 / 284 | 334 / 447 | 223 / 342 | 126 / 127 | 206 / 233 | 206 / 236 | 224 / 347 |
| 55 | 224 / 340 | 160 / 290 | 338 / 452 | 225 / 346 | 128 / 129 | 210 / 238 | 210 / 240 | 228 / 351 |
| 56 | 228 / 343 | 163 / 295 | 344 / 460 | 234 / 359 | 130 / 131 | 214 / 234 | 214 / 242 | 236 / 272 |
| 57 | 232 / 354 | 165 / 301 | 349 / 465 | 236 / 363 | 132 / 133 | 174 / 174 | 174 / 176 | 212 / 276 |
| 58 | 237 / 359 | 169 / 306 | 355 / 475 | 241 / 370 | 134 / 137 | 177 / 177 | 177 / 179 | 212 / 283 |
| 59 | 240 / 368 | 172 / 312 | 359 / 484 | 243 / 374 | 136 / 139 | 180 / 180 | 180 / 182 | 247 / 288 |
| 60 | 245 / 374 | 174 / 317 | 366 / 495 | 250 / 384 | 138 / 141 | 183 / 183 | 183 / 185 | 253 / 293 |
| 61 | 250 / 381 | 178 / 323 | 371 / 500 | 252 / 388 | 142 / 143 | 186 / 186 | 186 / 188 | 255 / 296 |
| 62 | 251 / 385 | 181 / 328 | 377 / 508 | 257 / 395 | 144 / 145 | 189 / 189 | 189 / 191 | 260 / 305 |
| 63 | 254 / 389 | 183 / 334 | 381 / 513 | 259 / 399 | 146 / 147 | 192 / 192 | 192 / 194 | 264 / 311 |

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

