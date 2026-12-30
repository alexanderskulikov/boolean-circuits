# Mixed input encodings in a SUM column

This is a conditional search framework. It does not assert an improved
leading coefficient before a qualifying macro is found and verified.

Let A, B and C be two-wire encodings of all values 0,...,q, with unused
or redundant codes permitted. The two input encodings need not agree.
Require the arithmetic identity, for every allowed input code and bit z,

$$
z+V_A(u)+V_B(v)=p+2V_C(w).
$$

Outputs may choose any allowed C-code of the required value. Let t be the
gate count, and let preparations of A and B on q raw bits cost a and b.
After the mixed column, use a checked finite prefix and periodic sequence
of homogeneous-input macros starting at C. Write its discounted value as

$$
V=\sum_{j\ge0}t_j/2^{j+1}.
$$

Every term here comes from an exhaustively verified arithmetic macro.
The geometric sum of the periodic part is evaluated as an exact rational.
Then the following circuit family works for every n:

$$
C(\mathrm{SUM}_n)\le\frac{a+b+t+V}{2q}\,n+O(\log n).
$$

## Uniform construction and accounting

Pad the raw inputs with at most 2q-1 constant zeroes, and divide them into
N=ceil(n/(2q)) groups of 2q bits. Prepare one A-token and one B-token in
each group. Starting with an ordinary bit z=0, apply the mixed macro to
these pairs in succession, passing each low parity p to the next macro.
Retain the final parity as the least significant output. Collect the N
C-tokens on the next weight column. Telescoping the macro identities gives

$$
\sum_i x_i=p_{last}+2\sum_i V_C(w_i).
$$

Use the ordinary changing-code construction from [encoded_adders.md](encoded_adders.md)
on these N tokens. At tail level j there are at most N/2^j tokens and at
most N/2^(j+1) macros. A leftover token is decoded into q ordinary bits.
Full and half adders handle those bits and the bounded number of ordinary
carries. Since q is fixed, this costs O(1) per column and O(log n) overall.
The tail macro cost is at most NV. Initial preparations and mixed macros
cost N(a+b+t), which proves the displayed coefficient for every n.

Each operation preserves the nonnegative weighted sum. Thus after producing
n.bit_length() outputs all higher unconsumed values are identically zero,
including when padding leaves a structurally present token in a very
small circuit. Padding changes no function, and its cost is O(1).

## Search and certificates

`encoded_mixed.py` enumerates pairs of different input encodings and chooses
strict improvement targets using the formula above. The initial candidate
upper bounds come from explicit two-wire recodings around known adders;
their recoding gates are charged. Every positive SAT witness is checked on
all allowed input codes. A positive with a better coefficient also causes
complete SUM circuits at n=1,...,40 and n=63,64,127 to be built and checked
by full BDD equivalence before a `found/.../certificate.json` is written.
No database circuit is installed by this search module.

Tasks use the existing controller's `encoded_layer` queue kind, with
`mixed_inputs=true`. A fully checked positive has status `mixed_verified`
and solver_status `sat`, so an older homogeneous analyzer cannot mistakenly
interpret different input encodings as a homogeneous graph edge. Restricted
UNSAT results only concern the stated arithmetic macro and restrictions.

Examples of conditional targets, assuming the checked tails stated here:

* B2 raw and MDFA tokens, preparation costs 0 and 1, output MDFA with
  tail value 8: an eight-gate mixed macro would give coefficient 17/4.
* B2 raw and (0,2,unused,1), preparation costs 0 and 2, output MDFA with
  tail value 8: a seven-gate mixed macro would also give 17/4.

These are targets, not achieved upper bounds. The known nine-gate first
example gives 4.5 and supplies a positive construction control.

Generate tasks with `encoded_mixed.py --run RUN --tasks-out tasks.json`,
then submit them via `uniform_research.py enqueue`. Tests check mixed
relations and complete zero-padded families in both bases and for q=2,3,
including a changing-code periodic tail. Any literature novelty must be
assessed separately if an improvement is eventually found.
