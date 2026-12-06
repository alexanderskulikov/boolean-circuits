# Small circuits for symmetric Boolean functions

This repository has the smallest circuits we know for eight symmetric
functions of n = 2..31 inputs, over two bases:

* **b2**: all binary Boolean functions (B2); NOT gates are free.
* **u2**: all binary Boolean functions except XOR and XNOR (U2); NOT gates are
  free.  Equivalently, an AIG whose size is the number of AND gates.

The size of a circuit is the number of binary gates (NOT and BUFF gates are
not counted).

## Functions

Let c = x1 + ... + xn be the number of ones in the input.

| folder | outputs | definition |
|---|---|---|
| `majority` | 1 | MAJ_n = [c > n/2] (for even n, a tie gives 0), as in [arXiv:2412.14933](https://arxiv.org/abs/2412.14933) |
| `mod3` | 1 | MOD3_n = [c ≡ 0 (mod 3)] |
| `sort` | n | the input bits sorted ascending: y1 ≤ y2 ≤ ... ≤ yn, so y_i = [c ≥ n + 1 − i] (as in arXiv:2412.14933) |
| `sum` | ⌈log2(n+1)⌉ | the binary representation of c, outputs s0 (least significant bit), s1, ... |
| `threshold2` | 1 | TH2_n = [c ≥ 2] |
| `threshold3` | 1 | TH3_n = [c ≥ 3] |
| `exact2` | 1 | EX2_n = [c = 2] |
| `exact3` | 1 | EX3_n = [c = 3] |

The paper arXiv:2412.14933 defines SUM, MAJ and SORT.  The definitions of
MOD3, the threshold and the exact functions are our assumptions (MOD3 is
MOD_n^{3,0} of arXiv:2102.12579).  For n = 2, `threshold3` and `exact3` are the
constant 0, so these files are missing.

## Files

`<function>/<function>_<basis>_nNN_sizeS.bench`, for example
`sum/sum_b2_n05_size11.bench`.  Inputs are `x1..xn`; outputs are named as in the
table above.  The first comment lines say where the circuit comes from.
Every circuit was verified on all 2^n inputs (`util/verify.py`; for n = 31
this is 2^31 inputs, done in chunks with 64-bit words).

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

## Notes

{{NOTES}}
