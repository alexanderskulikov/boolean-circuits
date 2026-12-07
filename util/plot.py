"""Plot the best circuit sizes: one PNG per function and basis,
<function>/<function>_<basis>.png.  x = n, y = size; red points, gray
least-squares line with its equation.  Rerun after the sizes improve.

Usage: python plot.py
"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import FUNCTIONS, BASES, NS  # noqa: E402
from store import best_path, REPO  # noqa: E402


def fmt_num(x):
    """Short form of a coefficient: integer or 2 decimals."""
    if abs(x - round(x)) < 0.005:
        return '%d' % round(x)
    return '%.2f' % x


def equation(a, b):
    s = 'n' if fmt_num(a) == '1' else '%sn' % fmt_num(a)
    if fmt_num(abs(b)) != '0':
        s += ' %s %s' % ('+' if b > 0 else '−', fmt_num(abs(b)))
    return s


def plot(f, basis):
    pts = [(n, best_path(f, basis, n)[0]) for n in NS if best_path(f, basis, n)]
    if len(pts) < 2:
        return None
    x = np.array([p[0] for p in pts], dtype=float)
    y = np.array([p[1] for p in pts], dtype=float)
    a, b = np.polyfit(x, y, 1)
    fig, ax = plt.subplots(figsize=(8, 5))
    xs = np.array([min(NS), max(NS)], dtype=float)
    ax.plot(xs, a * xs + b, color='gray', linewidth=1.5, zorder=1)
    ax.scatter(x, y, color='red', s=28, zorder=2, label='%s, %s' % (f, basis))
    xm = 0.62 * max(NS) + 0.38 * min(NS)
    ax.annotate(equation(a, b), (xm, a * xm + b), xytext=(-10, 12), textcoords='offset points',
                color='dimgray', fontsize=12, ha='right')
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
    return path, equation(a, b)


if __name__ == '__main__':
    for f in FUNCTIONS:
        for b in BASES:
            r = plot(f, b)
            if r:
                print(r[0], r[1])
