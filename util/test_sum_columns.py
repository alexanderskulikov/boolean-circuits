import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mdfa_bounds import leading_ten, sum_bound as mdfa_sum_bound  # noqa: E402
from sum_columns import build_sum, dp_size, sum_bound, ten_count  # noqa: E402


def test_closed_form_matches_column_count():
    for n in range(2, 5000):
        m = n.bit_length()
        q = sum(1 for j in range(m - 2) if not (n >> j) & 1 and (n >> (j + 1)) & 1)
        assert ten_count(n) == q + leading_ten(n)
        assert sum_bound(n) == mdfa_sum_bound(n) - q


def test_sizes_and_truth_tables_small():
    from spec import spec
    from verify import check_bdd
    for n in range(2, 40):
        c = build_sum(n)
        assert c.size() == sum_bound(n)
        assert check_bdd(c, spec('sum', n))[0]


def test_block_search_never_beats_rule():
    for n in range(2, 33):
        assert dp_size(n) == sum_bound(n)
