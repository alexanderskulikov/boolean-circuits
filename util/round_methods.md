# Synthesis and simplification of symmetric circuits

The December 2026 run compared candidates with the repository snapshot
`048ca85a282f771053141b32edf98a506a1de943`. A record is a strict decrease
in the number of binary gates for one function, basis and input count.
NOT and BUFF are free. The search gives upper bounds. It does not prove
optimality or priority in the literature.

## Repeating a search

Run the following from the repository root with its Python dependencies
installed. Use a fresh directory for each independent run. The reference
snapshot must be present in the local Git object database. A different
commit, including HEAD, gives a different starting table.

```sh
run=work/new-round
mkdir -p "$run/search"
git archive 048ca85a282f771053141b32edf98a506a1de943 | tar -xf - -C "$run/search"
.venv/bin/python util/round_search.py "$run" --sweep 20261230
.venv/bin/python -m unittest discover -s util -p 'test_round*.py'
```

The sweep tries direct constructions in increasing order of input count.
Saved terminals can be reused by larger circuits. Try additional seeds
to change pairings, variable order and other implementation choices.
The tests use the store next to the test files.

The timed phase also uses the adapters in the snapshot's `util/tools.py`.
Configure ABC, ESLIM_PY, ESLIM and MTX for the local executables.
MTX is the executable built from the snapshot's `util/mtx/mtx.cpp` with
mockturtle. The original run used mockturtle revision
`a113aa4491ffa6eac8ca99a93d81c365a45358d7`. With no MTX adapter or
executable, the controller falls back to eSLIM for that step.

```sh
.venv/bin/python util/round_search.py "$run" --hours 10 --workers 7
```

The working store is `$run/search`. The controller writes `baseline.json`,
`run.json`, `state.json`, `queue.jsonl`, `events.jsonl` and `REPORT.md` in
the run directory. Create `$run/STOP` for an early stop. To resume, remove
that marker and run the same command before the deadline in `run.json`.
Independent workers share the current best table, so results can vary
with their completion order. Individual job seeds are recorded in the
queue. The controller does not commit or publish results.

## Constructions

* [Carry sorting](round_sort.py) writes the weight as twice a carry count
  plus one parity bit. The sorted carries give all even thresholds.
  Interpolation with the parity bit gives the odd ones. In B2, reordering
  the initial XOR gates lets a double full adder supply an encoded pair
  directly to the smaller sorter.
* [Majority columns](round_majority.py) pass ordered carries to a stored
  smaller circuit. [B2 majority](round_majority_b2.py) reuses the XOR of
  the previous column's carry and low bit. [U2 terminals](round_odd.py)
  handle the last four or five unit bits together with a weight-two bit.
* [Low thresholds](round_counter.py) combine MDFA carry pairs, collision
  flags and partial matchings. On a column with at most one carry, the
  last test has a weight-two input. A nine-gate block handles THR4 on
  four ordinary bits and that input. Twelve gates handle EXACT3 on five
  ordinary bits and the weight-two input.
* [THR2](round_two.py) labels inputs by distinct graph edges. A nonempty
  set of selected edges hits at least two vertices. Omitting unreachable
  weight-one cases shortens the six-part decoder in B2.
* [MOD4](round_mod.py) encodes the residue of four bits as a two-bit Gray
  code. Swapping the two output wires negates the residue. Two such
  blocks and a comparison yield MOD4 on eight inputs in 31 U2 gates.
* [Restrictions](round_lift.py) use constants, opposite polarities of
  live inputs and duality to reuse a larger circuit. [Joint local
  rewriting](round_rewrite.py) tests changes to two signals at once
  and uses a SAT equivalence check before accepting a move.

## Checking a result

The store checks each proposed improvement against the specification.
To check a serialized result again, pass its BENCH path to
`$run/search/util/verify.py`. The verifier counts the written binary
gates, checks the basis, and compares every output with the specification
by exhaustive simulation below 26 inputs or by BDDs from 26 inputs on.
When comparing depths, count one level per binary gate and ignore edge
polarity. Prefer a shallower circuit only after comparing sizes.
