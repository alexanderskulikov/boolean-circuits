# Optional selector normalization in synthesis

`exact.synth(..., selection_onehot=True)` adds sequential at-most-one
constraints to fanin-pair selectors and output-node selectors. Together
with the existing at-least-one clauses these choose exactly one pair
per gate and one node per output. Every ordinary circuit of the requested
size has such a representation. The old default encoding is preserved.
This changes a SAT encoding, not the functional relation being synthesized.

Use the per-task flag `selection_onehot=true` in the research controller.
A ContextVar applies it to synthesis calls within that worker and is reset
afterward. The result records the encoder's SHA256, in addition to the task
and controller hash. Saved positive circuits still undergo independent
exhaustive local checks and the existing all-n composition certification.
No speed improvement is claimed before measuring actual outcomes.

`sat_selection_probe.py --run RUN --tasks-out FILE` selects unresolved
queries only. The first campaign has30 probes:16 unrestricted nonlinear
or partial three-wire SUM macros (four per campaign/basis), and14 critical
two-wire cap2 counters on four fresh bits. Every copied target previously
returned UNKNOWN; each task records its previous job and budget. A known
UNSAT for the same unrestricted macro excludes it. The generator does not
select the closed decoder/critical-front probes or any closed cap2 counter.
The new tasks use120seconds, attempt2 (no automatic retries), and enter
the existing controller through `uniform_research.py enqueue`.

The cardinality helper is tested on every Boolean assignment through eight
selectors. Real SAT/UNSAT controls compare the old and new encodings on
parity in both bases and a relational multi-output specification. A genuine
worker control checks a cap2 counter and confirms context restoration and
provenance. A verified baseline is not an improved bound.
