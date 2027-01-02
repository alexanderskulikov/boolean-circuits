# Changing capacity in the first SUM column

This is a conditional search, with no improved coefficient claimed before
a completely checked positive witness. It differs from both two-token
changing-code layers and fixed-width redundant-token self loops.

Let E be a two-wire representation of every value0,1,2 and F a two-wire
representation of0,1,2,3. Aliases and invalid codes are allowed. A first
column block consumes a bit z and **three** E-tokens and returns a bit p
and one F-token, with the exact identity

$$z+V_E(a)+V_E(b)+V_E(c)=p+2V_F(w).$$

Every valid input code and every alias is constrained and checked. Let
preparing E from two raw bits cost a, the block cost t, and a checked
finite/periodic homogeneous q3 tail have discounted macro cost V. Then
for every n the construction gives

$$C(\mathrm{SUM}_n)\le\frac{3a+t+V}{6}n+O(\log n).$$

Pad with at most five zeroes. Divide the raw inputs into N=ceil(n/6)
groups. Prepare three E-tokens in every group, and pass the initial
running bit0 through the N blocks, retaining each returned p as the next
block's running bit. Their exact identities telescope to

$$\sum_i x_i=p_{last}+2\sum_{j=1}^N V_F(w_j).$$

Use the checked q3 tail on these N tokens. At tail level j there are at
most N/2^j tokens, up to a constant rounding term, and at most half that
many macro applications. A single leftover token is decoded into three
ordinary bits. Full/half adders handle the bounded number of ordinary
carry bits; their height is bounded because each column divides their
previous count by two and adds at most a constant. This costs O(1) per
column. The total tail macro cost is at most NV+O(log n), since its
finite and periodic discounted sum is checked with exact fractions.
Preparations and first-column blocks cost N(3a+t), proving the bound.

All terms in every arithmetic identity are nonnegative. After producing
m=n.bit_length() outputs, the residual sum has weight at least2^m. The
input sum is at most n<2^m, so that residual must be zero. Thus the
outputs are the full SUM specification for every n, including all
padding and small cases. Finite tests exercise the implementation; this
identity and the size accounting prove the all-n assertion.

`encoded_batch.py` generates strict targets using the actual preparation
cost and a serialized, checked q3 tail from the current database. For
example, when a=1 and V=10 over B2, a 13-gate first-column block would
give coefficient13/3. This is a target, **not an achieved bound**.

Jobs use `kind=sum_opt,batch_tokens=true` and positives have status
`batch_verified`; they must never enter the two-token homogeneous graph.
A qualifying local block is saved before complete family BDD checks
through40 and at63,64,127. The source and tail all-alias relations and
basis membership are checked independently after synthesis. A positive
control costing more than the baseline only validates the machinery.
No literature novelty is established.
