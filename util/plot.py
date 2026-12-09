"""Plot the best circuit sizes: one PNG per function and basis,
<function>/<function>_<basis>.png.  x = n, y = size; red points, gray
curve: finite-size model chosen by rolling validation, labelled with a
forecast and held-out error. Also writes util/data/coefficients.json,
including the whole outer backtest, for make_readme.py.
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


def label(est):
    return 'n=64: %.0f; held-out MAE %.2f' % (est['forecasts']['64']['size'], est['backtest_mae'])


def plot(f, basis):
    pts = [(n, best_path(f, basis, n)[0]) for n in NS if best_path(f, basis, n)]
    if len(pts) < 2:
        return None
    est = estimate(pts, f, basis)
    x = np.array([p[0] for p in pts], dtype=float)
    y = np.array([p[1] for p in pts], dtype=float)
    fig, ax = plt.subplots(figsize=(8, 5))
    if est:
        fx = [p[0] for p in est['fitted']]
        fy = [p[1] for p in est['fitted']]
        ax.plot(fx, fy, color='gray', linewidth=1.5, zorder=1,
                label='fit: %s' % est['model'])
        ax.annotate(label(est), (0.97, 0.05), xycoords='axes fraction', ha='right',
                    color='dimgray', fontsize=14)
    ax.scatter(x, y, color='red', s=28, zorder=2, label='%s, %s' % (f, basis))
    ax.set_xlabel('n')
    ax.set_ylabel('circuit size')
    ax.set_xticks(list(range(2, max(NS) + 1, 2)))
    ax.set_xlim(min(NS) - 1, max(NS) + 1)
    ax.grid(alpha=0.3)
    ax.legend(loc='upper left')
    ax.set_title('%s over %s: best known sizes' % (f, basis.upper()))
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
