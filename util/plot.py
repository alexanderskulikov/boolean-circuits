"""Plot the best circuit sizes: one PNG per function and basis,
<function>/<function>_<basis>.png.  x = n, y = size; red points: stored
sizes, green if proved optimal (optimality.py); gray points: the explicit
lower and upper bounds of known_bounds.py.
Also fits the finite-size forecast model chosen by rolling validation and
writes util/data/coefficients.json, including the whole outer backtest, for
make_readme.py.
Rerun after the sizes improve.

Usage: python plot.py
"""

import json
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import FUNCTIONS, BASES, NS  # noqa: E402
from store import best_path, REPO  # noqa: E402
from forecast import estimate  # noqa: E402
import known_bounds  # noqa: E402
from optimality import is_optimal  # noqa: E402


def label(est):
    return 'n=64: %.0f; held-out MAE %.2f' % (est['forecasts']['64']['size'], est['backtest_mae'])


def plot(f, basis):
    pts = [(n, best_path(f, basis, n)[0]) for n in NS if best_path(f, basis, n)]
    if len(pts) < 2:
        return None
    est = estimate(pts, f, basis)
    x = np.array([p[0] for p in pts], dtype=float)
    y = np.array([p[1] for p in pts], dtype=float)
    fig, ax = plt.subplots(figsize=(9, 5))
    for bound in (known_bounds.lower, known_bounds.upper):
        bp = [(n, bound(f, basis, n)) for n in NS]
        bp = [(n, v) for n, v in bp if v is not None]
        ax.scatter([p[0] for p in bp], [p[1] for p in bp], color='gray', s=14, zorder=1)
    proved = np.array([is_optimal(f, basis, n, size) for n, size in pts])
    ax.scatter(x[~proved], y[~proved], color='red', s=28, zorder=2)
    ax.scatter(x[proved], y[proved], color='green', s=28, zorder=2)
    ax.set_xlabel('n')
    ax.set_ylabel('circuit size')
    ax.set_xticks(list(range(2, max(NS) + 1, 2)))
    ax.set_xlim(min(NS) - 1, max(NS) + 1)
    ax.grid(alpha=0.3)
    ax.set_title('%s over %s: %s' % (f, basis.upper(),
                                    'exact sizes' if proved.all() else 'best known sizes'))
    path = os.path.join(REPO, f, '%s_%s.png' % (f, basis))
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    return path, est


if __name__ == '__main__':
    coef = {}
    for f in FUNCTIONS:
        for b in BASES:
            r = plot(f, b)
            if r and r[1]:
                est = dict(r[1])
                del est['fitted']
                coef['%s %s' % (f, b)] = est
                print(r[0], label(r[1]), est['model'])
    with open(os.path.join(REPO, 'util', 'data', 'coefficients.json'), 'w') as fp:
        json.dump(coef, fp, indent=1, sort_keys=True)
