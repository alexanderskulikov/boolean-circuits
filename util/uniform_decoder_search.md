# Repeated full-range decoder improvements

This is a conditional search following the verified decoder in
[uniform_sort.md](uniform_sort.md). No smaller full-range block is
asserted to exist.

A decoder on b input bits has capacity M=2^b-1 and baseline cost
d_b=2M-2b. Suppose a fully checked circuit of cost d_b-s exists, s>0.
Insert it whenever the recursive bounded-word decoder reaches capacity
M. No other step changes. Every invocation receives a word in0,...,M,
so exhaustive verification of this finite block is its entire local
specification.

The number of inserted copies at capacity n is exactly

$$N_b(n)=\left\lfloor\frac{n+1}{2^b}\right\rfloor.$$

It is0 below M and1 at M. At other recursive steps n=L+r, the count is
N_b(L-1)+N_b(r). When L>=2^b, the first term is L/2^b, giving exactly
floor((n+1)/2^b); below that range both sides are0. Thus induction gives
the explicit all-n decoder bound

$$
D'(n)\le2n-m-p-s\left\lfloor\frac{n+1}{2^b}\right\rfloor,
$$

with m=bit_length(n), p=popcount(n). Its leading coefficient is
2-s/2^b. Together with the known SUM constructions, the sorting leading
coefficient becomes6.5-s/2^b in B2, or9-s/2^b in U2 if the block uses
only U2 gates. A U2 block also applies over B2. This is a genuine
uniform consequence of an actual checked block, with no numerical fit.

[uniform_decoder_search.py](uniform_decoder_search.py) searches one gate
below the full-width3 and4 baselines by SAT, and uses eSLIM, ABC(U2) and
circuit improvement on full-width3 through6 circuits. Every result is
checked on every one of the2^b count words and against its stated basis.
The status `decoder_verified` alone does not mean an improvement; check
the actual saving and `uniform_bound_beaten`.

An improving seed is saved immediately as `found/decoder_.../block.json`.
Complete SORT examples for n1,...,32 and63,64,127 then pass full BDD
equivalence before a final family certificate is written. The exact
counting induction above proves the all-n assertion. Tests exercise
seed insertion at every full/truncated capacity through64 and at127,128,
plus a genuine SAT baseline worker control.

Tasks use `kind=sum_opt,decoder_search=true`, with dispatch before the
other optimizer branches. They never enter the encoded token or counter
graphs. Generate and submit through the existing controller inbox:

```
.venv/bin/python util/uniform_decoder_search.py --tasks-out TASKS
```

Negative SAT answers cover the exact stated full-range decoder and gate
count; optimizer failure to save a gate proves no lower bound.
