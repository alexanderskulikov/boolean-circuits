# Critical-cost counters for the collision auxiliary

This is a **conditional search**, separate from the cap3/cap4 counters,
arithmetic token layers and binary-to-unary decoder blocks.

A width-w code, w=2 or3, represents the saturated count min(2,S).
The encoding can have aliases, and symbol9 means an invalid code.
A candidate self transition on k new input bits must map every valid
code of state s to a valid code of min(2,s+sum(new)). All aliases and
all new-bit assignments are checked independently after SAT.

Start at any constant zero code. Apply the transition ceil(n/k) times,
padding the final input group with zeros. State validity and its saturated
value follow by induction, for **every n**. Decode states{1,2} for OR
and state{2} for THR2. Both decoders together cost at most
2(w*2^w-1), so a t-gate transition proves the all-n joint bound

$$t\lceil n/k\rceil+2(w2^w-1).$$

In particular t=2k would prove 2n+O(1), improving the established
2n+sqrt(2n)+O(n^(1/3)) auxiliary remainder. Composed with
[uniform_collision.md](uniform_collision.md), it would prove
EXACT2 and THR3 <=3n+ceil(log2(n))+O(1). These targets have **not**
been achieved merely by generating the tasks or verifying a larger baseline.
NOT gates are free; the monotone square-root lower bound does not apply
to arbitrary U2 circuits with complemented internal edges.

The initial campaign includes all9 two-wire representations with invalid
codes allowed, modulo wire permutations/complements, at k1..4. It also
includes all204 total three-wire representations, modulo the same
symmetries, at k1,2. Relabelling the counter values is not quotiented out.
This does not exhaust partial three-wire representations or cycles between
different encodings. Each initial target is 2k gates. Attempt2 disables
automatic retries, keeping the campaign's initial compute budget bounded.

The separate `low_counter_probe.py` campaign closes this omission for
three-wire **self** transitions with k=1,2: all1056 partial representations
modulo wire complements/permutations, with 3 through7 valid wire codes.
There are4224 basis/representation/k targets, each at2k gates. It excludes
relations already in the controller queue even if their campaign name or
budget differs. It does not repeat the204 total representations, the9
two-wire representations or the earlier one-hot probes. It uses precisely
the same all-alias transition relation, verification and all-n induction
as above. Generating these targets is not an achieved bound. Cycles between
different encodings remain outside this campaign.

Dispatcher flag low_counter=true, kind=counter; positive status
low_counter_verified. Never send these results to the old cap3/cap4 cycle
graphs or encoded arithmetic graphs. Check uniform_bound_beaten and the
actual ratio. Positive qualifying local blocks are saved immediately in
found/low_counter_*/block.json, followed by full joint OR/THR2 BDD checks
through80 and at127,128,255,256 before certificate.json. Baseline controls
costing more than2k are functional checks only, not improved bounds.
