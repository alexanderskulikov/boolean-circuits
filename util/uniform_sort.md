# Sorting with a bounded binary-to-unary decoder

Put m=bit_length(n)=ceil(log2(n+1)), p=popcount(n), let e indicate
that the first two binary digits of n are10, and let d10>=e be the number
of occurrences of the digits 10 in binary n. For every n>=2,

$$
\begin{aligned}
C_{B2}(\mathrm{SORT}_n)&\le6n+\lfloor n/2\rfloor-3m-3p-d_{10},\\
C_{U2}(\mathrm{SORT}_n)&\le9n-5m-4p.
\end{aligned}
$$

The leading coefficients6.5 and9 are unchanged. The improvement relative
to the repository's previously displayed bounds is the replacement of
a positive O(sqrt(n)) remainder by explicit logarithmic savings. These
are constructive upper bounds, with no optimality or literature novelty
claim. The generator is [uniform_sort.py](uniform_sort.py).

## The decoder and its input domain

Given an m-bit word x whose numerical value v is in0,...,n, output all
thresholds [v>=1],...,[v>=n]. Counts greater than n are don't-cares;
this assumption holds automatically when the word is SUM_n. The decoder
uses only AND and OR and costs at most

$$D(n)=2n-\operatorname{bit\_length}(n)-\operatorname{popcount}(n).$$

For n=0 there are no outputs or gates. For n=1 return the sole input
wire. For n>=2 write n=L+r, L=2^(m-1),0<=r<L, and let h be the highest
word bit. Write l for its lower m-1 bits.

For thresholds1,...,L-1, OR every lower bit with h, costing m-1 gates,
and run the full-range decoder of capacity L-1 on the resulting word u.
When h=0, u=l and these are the required thresholds. When h=1, every
bit of u is1 and every lower threshold is true, as required.

Threshold L is h itself. For the upper thresholds L+1,...,L+r, AND h
with the lowest m_r=bit_length(r) bits of l, costing m_r gates. Call
the resulting word w. If h=0 then w=0 and all upper thresholds are
false. If h=1, the domain v<=L+r implies l<=r, so all omitted higher
bits of l are0 and w=l. In both cases w lies in0,...,r, and its capacity-r
decoder returns exactly the upper thresholds. This proves correctness
by induction for every n, including r=0 and every rounding case.

## Counting gates for every capacity

For L-1, the proposed bound simplifies to

$$D(L-1)=2L-2m.$$

The recursive construction costs at most

$$
D(L-1)+(m-1)+D(r)+m_r.
$$

Since popcount(n)=1+popcount(r), substituting the inductive bounds gives

$$
(2L-2m)+(m-1)+(2r-m_r-\operatorname{popcount}(r))+m_r
=2n-m-\operatorname{popcount}(n).
$$

This also covers r=0 with D(0)=m_r=popcount(0)=0. Thus the closed
integer bound holds for every n. A full-range decoder needs2n-2m
gates; for non-full ranges the restricted input domain is essential in
the upper recursive branch.

## Composing with known summation circuits

The MDFA construction of [sum_columns.md](sum_columns.md) (the MDFA
columns of [mdfa_bounds.md](mdfa_bounds.md), with odd columns opened by
a Stockmeyer block) computes SUM_n within 4n+floor(n/2)-2m-2p-d10 B2
gates, where d10 counts the occurrences of 10 in binary n. Adding D(n) proves the B2 sorting
bound above. Full and half adders compute SUM_n within7n-4m-3p U2 gates,
as proved in [partial_sum.md](partial_sum.md). Adding the same AND/OR
decoder proves the U2 bound. Reverse the threshold output list to match
the repository's ascending sorted-output convention.

The formerly observed finite-range inequality SORT/B2<=6.5n-11 now also
holds for all n>=2. At n=2 use the two-gate comparator. For n>=3,
3m+3p+d10>=3m+3p+e>=12: if p>=2, m>=2; otherwise n is a power of two at least4,
so m>=3 and e=1. Our bound is therefore at most floor(6.5n)-12 there.
This consequence uses integer inequalities and an explicit base case,
not an extrapolation from the database.

## Reproduction and verification

Run `.venv/bin/python util/uniform_sort.py --install`. Every valid count
word is checked for decoder capacities1,...,256 and511,512,1023,1024.
Complete SORT circuits are checked by full BDD equivalence through128
and at255,256 in both bases; larger demonstration circuits use sampled
checks, explicitly marked as such. The induction and composition above
establish the all-n bounds independently of those tests.

For database sizes the program may substitute a smaller stored SUM,
after independently verifying it, and then checks the entire SORT
specification before installation. It records source hashes and all
strict improvements in [data/uniform_sort.json](data/uniform_sort.json).
