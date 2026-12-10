# Lower bounds for count encodings over U2

For the convention used in this repository (binary gates, free inversions,
free constants),

$$C_{U_2}(\mathrm{SORT}_n)\ge 4n-6\qquad(n\ge2).$$

Thus the leading lower coefficient for SORT/U2 increases from 3 to 4.
This is a deduction using the gate-elimination method of Zwick [Zw91],
not a claim of novelty in the literature. It does not change the upper
coefficient 9, and does not apply to B2.

## A vector version of the elimination argument

Let the outputs be arbitrary symmetric Boolean functions

$$F(x)=E(|x|),$$

where the vectors $E(0),\ldots,E(n)$ are pairwise distinct. Output
complements, repeated outputs and constant outputs are allowed. Every
restriction obtained by fixing one input has the same property: its
encoding is either $E(0),\ldots,E(n-1)$ or $E(1),\ldots,E(n)$.

**Claim.** Every U2 circuit for such a vector has at least $4n-6$ gates.

Normalize gates to AND gates with complemented edges. Remove dead gates,
constant gates, and gates that merely copy or negate another signal.
The following arguments concern the entire output vector, not just one
chosen output.

1. **Every input has at least two gate successors when $n\ge2$.**
   A nonconstant symmetric output depends on every input, so no input
   itself is an output. If an input $x$ feeds only one gate $A$, its other
   input signal is independent of $x$. If that signal is nonconstant,
   assign the other variables so that it blocks $A$. Then changing $x$
   changes the weight but leaves the entire output vector unchanged,
   contradicting injectivity of $E$. A constant signal either blocks $x$
   identically or makes $A$ a removable copy of $x$.

2. **Remove first-level triangles without increasing size.**
   Suppose $B$ has inputs $x,y$ and another gate $A$ has inputs $x,B$
   (with any edge polarities). The function of $x,y$ at $A$ uses two U2
   gates and cannot be XOR or XNOR. Explicitly, on the value of $x$ that
   blocks $A$ it is constant, whereas XOR and XNOR have no such row.
   Consequently $A$ can be replaced by one U2 gate on $x,y$, a literal,
   or a constant. The same holds with $x,y$ exchanged. Repeating this
   removes all such triangles: every replacement reduces the number of
   gate-to-gate edges, or removes a gate.

Consider a triangle-free simplified circuit on $n\ge3$ remaining inputs,
and a first-level gate $B$ on $x,y$. Such a gate exists. It is not an
output, since its support has only two variables. Count fanout to gates;
free output connections do not affect these counts.

* If $x$ or $y$ has fanout at least 3, fix that input to block $B$.
  Its at least three successor gates disappear, as does a successor
  of $B$. The latter is distinct from those gates by triangle-freeness.
  At least four gates disappear.
* Otherwise both inputs have fanout 2. If $B$ has at least two
  successors, blocking it removes $B$, the other gate fed by $x$,
  and two successors of $B$. These are four distinct gates.
* It remains to consider fanout 2 for $x,y$ and fanout 1 for $B$.
  Write $A$ for the other gate fed by $x$, and $C$ for the successor
  of $B$.

  If $A$ is also fed by $y$ and has fanout at least 2, use $A$ in
  place of $B$ and apply the preceding case. If both $A$ and $B$
  have fanout 1, their successors must be different. Otherwise all
  information about $x,y$ would pass through one bit, which cannot
  distinguish their three possible weights. Neither $A$ nor $B$
  can itself be an output when $n\ge3$.

  Now block $B$ by fixing $x$. The gates $A,B,C$ disappear. Before
  any further simplification, $y$ has exactly one gate successor:
  if it fed $A$, the single successor of $A$ now receives $y$;
  otherwise its other original successor remains. Triangle-freeness
  excludes a direct edge from $y$ to $C$.

  If another gate disappears during simplification, four have been
  removed. Otherwise we have a circuit with $n-1\ge2$ inputs and an
  input of fanout 1, contrary to point 1. In particular, if its sole
  successor becomes a copy of $y$, removing that successor is the
  required fourth deletion. This accounts for constant propagation
  and cannot be omitted from this case.

Thus one can fix an input and remove at least four gates, preserving
an injective symmetric output encoding. Repeat until two inputs remain.
At least two gates are required there: a single nonconstant symmetric
signal and its complement distinguish at most two of the three weights,
and a raw input is not symmetric. Therefore

$$C\ge4(n-2)+2=4n-6.$$

For SORT, $E(s)=0^{n-s}1^s$ is injective, so the claim applies.
For the ordinary binary SUM outputs the terminal two-input circuit,
even after a fixed offset has been added to the count, includes XOR or
XNOR as its lowest bit. This needs at least three U2 gates. The same
argument consequently also gives

$$C_{U_2}(\mathrm{SUM}_n)\ge4n-5\qquad(n\ge2).$$

The SUM leading coefficient was already 4 in the repository.

## Independent check of the leading SORT coefficient

The coefficient 4 can also be obtained directly from the published
single-output result, without the vector adaptation above.
Let $T_i=[|x|\ge i]$ be the sorted outputs, fix $k\ge2$, and put
$q=\lfloor n/k\rfloor$. The square-wave function

$$f_{n,k}(x)=\lfloor |x|/k\rfloor\bmod2$$

can be recovered from $T_k,T_{2k},\ldots,T_{qk}$ by

$$T_k\land\neg(T_{2k}\land\neg(T_{3k}\land\neg(\cdots))).$$

This takes $q-1$ U2 gates. Its weight vector has no constant run longer
than $k$ and no alternating run of length 3. In the notation of Zwick's
Definition 3.1 it belongs to $M_k(n)\cap N_2(n)$. For $n\ge k+1$,
the weaker form $C_{U_2}(f)\ge4(n-k-1)-1$ of Theorem 3.3 gives

$$C_{U_2}(\mathrm{SORT}_n)\ge4n-4k-\lfloor n/k\rfloor-4.$$

Choosing $k=\max(2,\lceil\sqrt n/2\rceil)$ proves
$4n-O(\sqrt n)$, independently confirming the improved leading
coefficient. The direct vector argument above gives the stronger
constant remainder.

## Verification and limits

Run `.venv/bin/python util/lower_bounds.py`. It checks every polarity
of the triangle identity; verifies the sparse decoder on sorted words;
checks both integer lower bounds against all stored circuits; and follows
four-gate elimination paths on representative stored SUM/U2 and SORT/U2
circuits. Every circuit along these paths is checked by exact BDDs against
the restricted original specification. Results are saved in
[data/lower_bounds.json](data/lower_bounds.json).

These finite checks validate the transformations and implementations.
The assertion for arbitrary circuits and all n follows from the proof,
not from those checks or from failed synthesis attempts.

The argument needs the full output vector to distinguish all weights.
MAJ, MOD3, MOD4, fixed thresholds and fixed exact-weight functions do not
have this property. It therefore supplies no larger leading coefficient
for them. Monotone-circuit lower bounds cannot be transferred to U2
merely because the target function is monotone. Likewise, lower bounds
for a fixed block architecture do not lower-bound unrestricted circuits.

[Zw91] U. Zwick, *A 4n Lower Bound on the Combinational Complexity of
Certain Symmetric Boolean Functions over the Basis of Unate Dyadic
Boolean Functions*, SIAM J. Comput. 20(3):499–505, 1991.
[DOI](https://doi.org/10.1137/0220032), especially Lemma 3.2 and Theorem 3.3.
