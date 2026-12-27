"""Explicit integer forms of the bounds in README "Known bounds", for plots.

lower(f, basis, n) and upper(f, basis, n) return an integer, or None where
no explicit form is stated for that n. Where the literature gives only
c*n - O(1), an explicit weaker bound with a known constant is used:

* MAJ/B2: Stockmeyer's THR_k bound in the weaker of its two quoted forms
  (Se26 table), 2n + min{k, n-k} - 5 with k = floor(n/2) + 1.
* SUM/B2: the larger of the deductions from MOD3 [KCKG26] and MOD4 [Ko26]
  (see sum_b2_lower); for small n also the bound for its top output, which
  is THR_k for k = 2^(m-1).
* MOD3/B2: the exact size proved in KCKG26.
* MOD4/B2: the exact size floor(5n/2) - 3 - [4 | n] for n >= 5 [Ko26]; for
  smaller n, Schnorr's 2n - 3.
* MOD3/U2, MOD4/U2: Zwick 1991, Theorem 3.3, C >= 4(n - m) - 1 with
  m = max{k+1, l}; MOD3 is in MN_{2,3} (4n - 13), MOD4 in MN_{3,3} (4n - 17).

Every B2 lower bound is also a U2 lower bound; every U2 upper bound is a
B2 upper bound. Each function takes the best applicable value.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2_lower_bounds as b2l  # noqa: E402
import threshold_lower_bounds as u2l  # noqa: E402
from mdfa_bounds import leading_ten  # noqa: E402
from mod3_bounds import mod3_b2_size  # noqa: E402
from sum_columns import sum_bound  # noqa: E402
from mdfa_terminals import majority_bound as majority_b2_bound  # noqa: E402
from uniform_bounds import exact2_b2_bound, exact2_bound  # noqa: E402
from uniform_collision import family_bound  # noqa: E402
from uniform_collision_four import bound as four_bound  # noqa: E402
from uniform_multipartite import joint_bound  # noqa: E402
from uniform_sort import sort_bound  # noqa: E402


def m_of(n):
    return n.bit_length()


def stockmeyer_threshold(n, k):
    return 2 * n + min(k, n - k) - 5


def sum_b2_lower(n):
    """SUM/B2 lower bounds deduced from the exact MOD3 and MOD4 sizes.

    Since 2^j = (-1)^j (mod 3), [s = r (mod 3)] is MOD3 with residue
    r + floor(m/2) of the m literals s_0, not s_1, s_2, not s_3, ... A SUM
    circuit followed by that circuit computes MOD3 with residue r on n
    inputs, so C(SUM_n) >= C(MOD3^r_n) - C(MOD3^{r+floor(m/2)}_m). The
    best r gives 3n - 3m + [n != floor(3m/2) (mod 3)] for n >= 4 (m >= 3).
    Likewise [s = r (mod 4)] is one AND of literals of s_0 and s_1; with
    n != 2r (mod 4) this gives floor(5n/2) - 3 - 1 for n >= 5.
    """
    best = 0
    m = m_of(n)
    if n >= 4:
        best = max(mod3_b2_size(n, r) - mod3_b2_size(m, (r + m // 2) % 3)
                   for r in range(3))
    if n >= 5:
        best = max(best, 5 * n // 2 - 4)
    return best


def lower_b2(f, n):
    if f == 'sum':
        k = 1 << (m_of(n) - 1)
        return max(b2l.threshold_lower(n, k), stockmeyer_threshold(n, k),
                   sum_b2_lower(n))
    if f == 'majority':
        k = n // 2 + 1
        return max(b2l.threshold_lower(n, k), stockmeyer_threshold(n, k))
    if f == 'mod3':
        return mod3_b2_size(n)
    if f == 'mod4':
        if n >= 5:
            return 5 * n // 2 - 3 - int(n % 4 == 0)  # exact [Ko26]
        # Schnorr's exceptions include NOR: MOD4 at n=3.
        return 2 * n - 3 if n >= 4 else n - 1
    if f == 'sort':
        return b2l.sort_lower(n)
    if f.startswith('threshold'):
        k = int(f[-1])
        return max(b2l.threshold_lower(n, k), stockmeyer_threshold(n, k))
    if f.startswith('exact'):
        return b2l.exact_lower(n, int(f[-1]))
    if f == 'aox':
        return 2 * n - 2
    raise ValueError(f)


def lower_u2(f, n):
    if f == 'sum':
        return 4 * n - 5
    if f == 'majority':
        return u2l.majority_lower(n)
    if f == 'mod3':
        return 4 * n - 13
    if f == 'mod4':
        return 4 * n - 17
    if f == 'sort':
        return 4 * n - 6
    if f.startswith('threshold'):
        return u2l.threshold_lower(n, int(f[-1]))
    if f.startswith('exact'):
        return u2l.exact_lower(n, int(f[-1]))
    if f == 'aox':
        return 3 * n - 3
    raise ValueError(f)


def lower(f, basis, n):
    value = lower_b2(f, n)
    if basis == 'u2':
        value = max(value, lower_u2(f, n))
    return max(value, 0)


def upper_u2(f, n):
    m, p = m_of(n), n.bit_count()
    v = (n & -n).bit_length() - 1
    if f == 'sum':
        return 7 * n - 4 * m - 3 * p
    if f == 'majority':
        return 7 * n - 3 * m - 7 * p - 3 * v + 3
    if f == 'mod3':
        return (11 * n - 26 + n % 2) // 2 if n >= 7 else None
    if f == 'mod4':
        return 5 * n - 8 - n % 2 if n >= 7 else None
    if f == 'sort':
        return sort_bound(n, 'u2')
    if f == 'threshold2':
        return joint_bound(n)[0]
    if f == 'threshold3':
        return family_bound(n, 'threshold3') if n >= 3 else None
    if f == 'exact2':
        return min(family_bound(n, 'exact2'), exact2_bound(n)) if n >= 3 else None
    if f in ('threshold4', 'exact3'):
        return four_bound(n, f) if n >= 5 else None
    if f == 'aox':
        return 4 * n - 5 + n % 2
    raise ValueError(f)


def full_adder_column_bound(n, function):
    """THR4/EXACT3 over B2: full-adder column, then joint OR/THR2 of carries."""
    full, half = divmod(n - 1, 2)
    carries = full + half
    return 5 * full + 2 * half + joint_bound(carries)[0] + (2 if function == 'exact3' else 0)


def upper_b2(f, n):
    m, p = m_of(n), n.bit_count()
    if f == 'sum':
        return sum_bound(n)
    if f == 'majority':
        return majority_b2_bound(n)
    if f == 'mod3':
        return mod3_b2_size(n)
    if f == 'mod4':
        return 5 * n // 2 - 3 - int(n % 4 == 0) if n >= 5 else None
    if f == 'sort':
        return sort_bound(n, 'b2')
    if f == 'exact2':
        return min(family_bound(n, 'exact2'), exact2_b2_bound(n)) if n >= 3 else None
    if f in ('threshold4', 'exact3'):
        return full_adder_column_bound(n, f) if n >= 5 else None
    if f == 'aox':
        return 5 * n // 2 - 2 + n % 2
    return None


def upper(f, basis, n):
    values = [upper_u2(f, n)]
    if basis == 'b2':
        values.append(upper_b2(f, n))
    values = [x for x in values if x is not None]
    return min(values) if values else None


if __name__ == '__main__':
    from spec import FUNCTIONS, BASES, NS
    from store import best_path
    for f in FUNCTIONS:
        for b in BASES:
            bad = []
            for n in NS:
                bp = best_path(f, b, n)
                lo, up = lower(f, b, n), upper(f, b, n)
                if bp and lo > bp[0]:
                    bad.append(('lower>size', n, lo, bp[0]))
                if up is not None and lo > up:
                    bad.append(('lower>upper', n, lo, up))
            print(f, b, 'n=63:', lower(f, b, 63), upper(f, b, 63),
                  best_path(f, b, 63)[0] if best_path(f, b, 63) else '-', bad[:5])
