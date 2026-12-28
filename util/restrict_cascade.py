"""Restriction cascade: from n = 62 down, replace a stored B2 circuit by a
restriction of a larger stored one (f_{n+j}(x, consts), THR_{k+1}(x, 1) =
THR_k, ...) when that is smaller; repeat until nothing changes.

Usage: python restrict_cascade.py funcs
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mt_seeds  # noqa: E402
from store import save  # noqa: E402

funcs = sys.argv[1].split(',')
changed = True
while changed:
    changed = False
    for n in range(62, 4, -1):
        for f in funcs:
            try:
                cands = mt_seeds.seeds(f, n)
            except Exception:  # noqa: BLE001
                continue
            for name, c in cands:
                if 'SORT' in name or '&' in name:
                    continue
                if save(c, f, 'b2', n, 'restriction of %s' % name):
                    changed = True
