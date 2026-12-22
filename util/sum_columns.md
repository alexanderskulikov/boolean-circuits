# Opening odd MDFA columns with a Stockmeyer block

Put m=bit_length(n)=ceil(log2(n+1)), p=popcount(n), and let d10 be the
number of occurrences of the digits 10 in the binary representation of n
(for example d10(42)=d10(101010_2)=3). For every n>=2,

$$
C_{B2}(\mathrm{SUM}_n)\le 4n+\lfloor n/2\rfloor-2m-2p-d_{10}.
$$

This sharpens the bound 4n+floor(n/2)-2m-2p-e of
[mdfa_bounds.md](mdfa_bounds.md), where e is the indicator that the first
two binary digits of n are 10; e counts only the leading occurrence of 10,
so d10>=e. The leading coefficient stays 4.5. Literature novelty is not
claimed. The bound equals every SUM/B2 size stored in the repository for
2<=n<=63 and for n=127; before this construction 21 of those records
(n=21, 28, 29, 36, 37, 40-45, 50-53, 56-61) were one gate larger.

## The saving

Use the tokens, MDFA (8 gates; 6 when its ordinary input is 0) and
Stockmeyer block (4 gates; 1 when its ordinary input is 0) exactly as in
[mdfa_bounds.md](mdfa_bounds.md). Column j receives P_j=floor(n/2^(j+1))
tokens and b_j (bit j of n) ordinary bits.

Consider a column with b_j=0 and P_j=2k+1 odd, k>=1. The MDFA accounting
runs MDFA with ordinary input 0, then k-1 full MDFAs, then a full
Stockmeyer block on the running parity and the last token:
6+8(k-1)+4=8k+2 gates. Instead, first apply the one-gate Stockmeyer
block with ordinary input 0 to one token. Its low output x XOR y is an
existing wire and becomes the running ordinary bit; its high output
x AND y goes to column j+1 as an ordinary bit. Then run k full MDFAs.
This costs 1+8k gates, one less. Both versions emit the column's parity
bit, k tokens and one ordinary bit for column j+1, so the invariant of
the column accounting (P_{j+1} tokens and b_{j+1} ordinary bits) is
unchanged and the next columns are untouched.

P_j is odd exactly when bit j+1 of n is 1, and P_j>=3 exactly when
j+1<=m-2, that is, when bit j+1 is not the leading bit. So the saving
applies once for every occurrence of 10 in binary n except the leading
one, which is the occurrence already counted by e (the P_j=1 column).
Hence the new count is the old bound minus d10-e, which is the displayed
bound. The arithmetic identities of both blocks are the ones verified in
`test_mdfa_bounds.py`, so every column still preserves the weighted sum.

## How it was found

`sum_columns.py` also contains a search over six known blocks: token
preparation (1 gate), MDFA (8 or 6), Stockmeyer (4 or 1), full adder (5),
half adder (2) and splitting a token into two bits (1). A shortest path
inside each column and a dynamic program over the columns find the
cheapest mix. Through n=80 it never does better than the rule above,
and it reproduces every earlier record, including the records
that beat the MDFA accounting, such as n=6 (16), n=12 (41) and n=26 (99) that beat the MDFA
accounting. Those records use other mixes (full or half adders in column
0) of the same cost, or the rule above.

## Reproduction

Run `.venv/bin/python util/sum_columns.py --install`. It builds the
circuit for every n, checks it by full BDD equivalence through n=160
(sampled checks at 255, 256, 511, 512, 1023, 1024, 4095), compares it
with the block search through n=64 (`--dp-max`; slow beyond that), and installs strict improvements.
The report is `util/data/sum_columns.json`. The construction also feeds
the B2 sorting bound of [uniform_sort.md](uniform_sort.md), which becomes
6n+floor(n/2)-3m-3p-d10.
