"""Exact B2 gate complexity of a single MOD3 residue test [KCKG26].

Source: KnuthConjecture.knuth and KnuthConjecture.conjecture, release v0.1.0:
https://github.com/aristk/knuth-conjecture/releases/tag/v0.1.0
"""


def mod3_b2_size(n, r=0):
    """Minimum charged binary gates, with NOT and constants free."""
    if n < 0:
        raise ValueError(n)
    if n < 2:
        return 0
    if n == 2:
        return 1
    return 3 * n - 5 - int((n + r) % 3 == 0)
