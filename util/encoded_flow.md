# Stationary mixtures of arithmetic encodings

This is a search method and an all-n construction from checked macros.
The currently checked blocks do not beat the leading SUM coefficients
9/2 in B2 or 7 in U2. A hypothetical smaller block is not an upper bound.

Fix q=2 or 3. Every token type s is a two-wire encoding of 0,...,q;
its preparation on q ordinary input bits costs a_s gates. A macro e
takes a bit z and tokens of types A_e,B_e and returns a bit p and
a token of type C_e. Its t_e gates must satisfy, on every valid code,

$$z+V_{A_e}(u)+V_{B_e}(v)=p+2V_{C_e}(w).$$

Let nonnegative rational frequencies x_e sum to 1 and satisfy, for
every type s, the exact flow balance

$$\sum_e x_e([A_e=s]+[B_e=s])=2\sum_e x_e[C_e=s].$$

Write p_s=sum_{e:C_e=s} x_e. Discard unused types. Then all n admit

$$C(\mathrm{SUM}_n)\le
\frac{\sum_e x_e(t_e+a_{C_e})}{q}\,n+O(\log n).$$

The hidden constant depends on this fixed rational flow. It need not
be small if the common denominator is large.

## Construction and proof

Let d be a common denominator of all frequencies. Initially choose
N_0=2d ceil(n/(2qd)), append zeroes to the raw inputs, and prepare
N_0 p_s tokens of each type. This adds fewer than 2qd raw zeroes and
costs N_0 sum_s p_s a_s gates before structural simplification.

At a column with N tokens in proportions p, round its size up to
M=2d ceil(N/(2d)) by appending zero-valued tokens in the same proportions.
Each encoding has a known constant code of value zero. N and M are
multiples of d, so these padding counts are integers. Apply M x_e/2
copies of each macro e. The balance equations give exactly M p_s
input tokens of each type and M p_s/2 output tokens of each type.
Thus all inputs are consumed and the next column again has proportions p.

Thread z through every macro of the column, starting with z=0. The
local identities telescope to

$$\sum_{\text{input tokens}}V_s
=p_{last}+2\sum_{\text{output tokens}}V_s.$$

Retain p_last as this sum bit. Continue while N>2d, then decode the
remaining O(d) tokens into ordinary bits and use ordinary full and half
adders. Each operation preserves a nonnegative weighted sum. Padding
therefore changes no function, and bits above the bit length of n are
identically zero. This also justifies the generator's early end for
small n with structurally present zero-valued higher tokens.

If N_j is the token count before a column, the successor is
N_{j+1}=d ceil(N_j/(2d))=N_j/2+O(d). Whenever N_j>2d this decreases
by a fixed factor at most 2/3, since N_j/d is an integer at least 3.
There are O(log n) columns. Their total number of macro copies is

$$\sum_j N_{j+1}=N_0+O(d\log n).$$

The constant-size decoded tail costs O(d), and rounding costs O(d)
per column. Adding preparations and macro costs gives
N_0(sum_s p_s a_s+sum_e x_e t_e)+O(log n), proving the claim.
These are identities and recurrences for every n, independently of
any finite sample of generated circuits.

## Exact certificates after numerical proposals

Reverse the flow to obtain a finite Markov decision problem. State C
chooses a macro (A,B)->C, moves to A or B with probability 1/2 each,
and pays t_e+a_C. `encoded_flow.py` uses discounted policy iteration
in NumPy to propose a policy. It makes no numerical optimality claim.

For each closed strongly connected class of that policy, the code solves
the stationary equations with exact rational arithmetic, checks positivity,
normalization, every type balance equation and the rational objective.
Every used preparation and macro is checked on its entire local relation.
The resulting feasible flow is a certificate regardless of how its
policy was proposed. A numerical failure to propose a flow excludes none.

Conditional search targets replace one gate cost by a hypothetical integer
and require an exactly verified improving flow containing that block.
The hypothetical coefficient is recorded as conditional. Only an actual
verified circuit can replace the hypothetical cost in a final certificate.

For an improving actual flow, complete SUM circuits at n=1,...,40 and
63,64,127 are checked by full BDD equivalence before writing a certificate
under `found/flow_...`. Tests also exercise a genuinely mixed two-type
flow with frequencies 1/3 and 2/3, including intermediate padding,
both bases and both q values. Local and family tests supplement the
all-n proof; they do not establish literature novelty.

Reproduce the checked analysis with
`.venv/bin/python util/encoded_flow.py --run RUN --out REPORT.json`.
Add `--tasks` to propose conditional targets, then submit that file
through `uniform_research.py enqueue --run RUN --tasks FILE`.
