# Optimality by exact synthesis with input-symmetry breaking

[sym_exact.py](sym_exact.py) encodes "a circuit with exactly s gates computes
f" as CNF, as [exact.py](exact.py) does, and solves it with CaDiCaL. It adds
constraints that some minimum circuit always satisfies (each gate has one
predecessor pair, the last gate is an output, every gate is used, and
interchangeable inputs are first read in index order). For a symmetric
function all n inputs are interchangeable, so the search shrinks by a
factor of up to n!. This solves sizes that exact.py left open.

The encoding was checked on known optima: for 12 entries with n = 3, 4
(MAJ, MOD3, MOD4, THR2, THR3, EXACT2, AOX, SORT, SUM; B2 and U2) it returns
UNSAT at the optimum minus one and SAT at the optimum.

## New optimal sizes (January 2027)

Each row is UNSAT at size s-1, so the stored size s is optimal.
NOT gates are free.

| function | basis | n | size s | solver time for s-1 |
|---|---|---|---|---|
| MOD3 | U2 | 4 | 10 | 106 s |
| EXACT3 | U2 | 4 | 9 | 15 s |
| SUM | B2 | 4 | 9 | 12 s |
| AOX | U2 | 4 | 11 | 325 s |
| MAJ | U2 | 5 | 10 | 762 s |
| THR2 | U2 | 5 | 10 | 220 s |
| THR3 | U2 | 5 | 10 | 620 s |
| THR4 | U2 | 5 | 10 | 703 s |
| SUM | B2 | 5 | 11 | 1176 s |

Repeat a row with

```sh
python util/sym_exact.py sum b2 5 10 --timeout 3600
```

With `--drat FILE` CaDiCaL also writes a DRAT proof next to the CNF, which
drat-trim can check (`drat-trim FILE.cnf FILE`). For EXACT3/U2 with n = 4 at
size 8 the proof is 27 MB and drat-trim prints `s VERIFIED` in 21 s. The
other proofs are not stored in the repository.

The same encoding shows that the weighted block a+b+d+e+2p >= 4 used by the
THR4 constructions needs 9 B2 gates, so the block is optimal: 7 gates are
UNSAT in 17 s and 8 gates in 17 min.
