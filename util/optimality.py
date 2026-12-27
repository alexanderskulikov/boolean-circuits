"""Which stored sizes are proved optimal.

A stored size is optimal if exact SAT-based synthesis refuted every smaller
size (data/exact_small.json, which also holds sizes proved in the
literature), or if it equals a proved lower bound of known_bounds.py.
"""

import functools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import known_bounds  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'exact_small.json')


@functools.lru_cache(maxsize=None)
def exact_records():
    with open(DATA) as fp:
        return json.load(fp)


def is_optimal(f, basis, n, size):
    e = exact_records().get('%s %s %d' % (f, basis, n))
    if e and e.get('optimal') and e['size'] == size:
        return True
    return known_bounds.lower(f, basis, n) == size
