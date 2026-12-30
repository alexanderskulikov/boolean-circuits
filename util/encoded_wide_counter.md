# Four-wire saturated finite-state counters

This is a conditional search family. No improved upper bound has yet
been found. It differs from arithmetic token merging: a finite-state
transition consumes new ordinary inputs and updates a bounded saturated
count. Extra physical wires can retain functions of the count which a
three-wire encoding would have to reconstruct.

The implementation is [encoded_wide_counter.py](encoded_wide_counter.py).
Its distinct `wide_counter=true` dispatch and `wide_counter_verified`
positive status prevent legacy three-wire cycle analysis from misreading
the new witnesses.

## Local specification and all-n proof

An encoding E assigns each four-bit code to a state in0,...,c or to
invalid. Every state is represented. A transition on k new bits must
return a valid code of

```
min(c, V_E(old_code) + sum(new_bits)).
```

Every valid old code and every assignment to new inputs is checked,
including aliases never selected at initialization. Input don't-cares
alone would be insufficient; valid outputs are enforced in the relation.

Initialize with any constant code of state0 and apply the transition
ceil(n/k) times, padding the last input block with zeroes. Inductively
the state after each step is the saturated weight of all inputs processed
so far. For c=3, state2 gives EXACT2 and state3 gives THR3. For c=4,
state3 gives EXACT3 and state4 gives THR4.

Decode a fixed set of final codes by minterms. On four wires this costs
at most63 gates: three per minterm, then OR the at most16 terms. Thus a
checked transition of size t gives, for every n>=1,

```
C(function_n) <= t ceil(n/k) + 63 = (t/k)n + O(1).
```

This is a direct induction on the exact local relation. Finite tests
exercise the implementation and do not replace this universal proof.
Improving positive workers also check complete output functions by full
BDD equivalence for n1,...,80 and127,128,255,256 before saving a family
certificate. The leading comparison uses exact rational arithmetic.

## Selected encodings

For single-code embeddings, normalize the state0 code to0000. Each
physical wire is a nonconstant Boolean function on the other c states.
Choose four distinct such functions, sort the columns to quotient wire
permutations, and retain injective state-code assignments. The initial
campaign includes all35 choices for c=3 and48 c=4 choices ranked by the
total and maximum Hamming changes between successive state codes.
This is a selected family; encodings with repeated or constant wires,
and arbitrary redundant encodings, are not exhausted.

A second family assigns every physical code a state by

```
V_E(code) = min(c, w1 b1 + w2 b2 + w3 b3 + w4 b4),
```

where positive sorted integer weights lie in1,...,c. Retain every tuple
which represents all states. These closed redundant codes permit output
alias choices while checking all16 possible input codes.

The first214 tasks consume k=2 new bits. Strict targets are5 gates
for c=3 in either basis (coefficient5/2), and6 B2 or7 U2 for c=4
(coefficients3 and7/2). These are hypothetical improvements, with no
achieved size asserted.

An additional48 weighted-code targets consume k=1, with two gates for
c=3 or three for c=4. Unlike the single-code four-active-wire embeddings,
redundant output alias choices can permit reusing old wires, so the
four-new-gates argument for unique codes does not apply to these tasks.
The generator includes all262 tasks; existing task identifiers allow
safe deduplication at admission.

Generate tasks with

```
.venv/bin/python util/encoded_wide_counter.py --tasks-out TASKS
```

Submit through the existing `uniform_research.py enqueue` command.
Never add their result to the old three-wire counter graph. A timeout
does not exclude the tested transition, and an UNSAT result covers only
its specified encoding and target size.
