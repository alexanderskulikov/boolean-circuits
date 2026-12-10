"""Plot the best circuit sizes: one PNG per function and basis,
<function>/<function>_<basis>.png.  x = n, y = size; red points, gray
curve: finite-size model chosen by rolling validation, labelled with its
explicit formula, a forecast and held-out error. Also writes util/data/coefficients.json,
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


def formula_parts(est):
    symbols = {'n': 'n', '1': '', 'm': 'm', 'popcount(n)': 'p',
               'log2(n)': r'\log_2 n', 'sqrt(n)': r'\sqrt{n}',
               'cbrt(n)': r'n^{1/3}'}
    parts = []
    for term in est['formula_terms']:
        value = round(term['coefficient'], 4)
        if value == 0:
            continue
        feature = term['feature']
        symbol = (r'[n\,\mathrm{mod}\,%d=%d]' % (term['modulus'], term['remainder'])
                  if feature == 'residue' else symbols[feature])
        number = ('%.4f' % abs(value)).rstrip('0').rstrip('.')
        body = symbol if abs(value) == 1 and symbol else number + (r'\,' + symbol if symbol else '')
        sign = '-' if value < 0 else ('+' if parts else '')
        parts.append(sign + body)
    return parts or ['0']


def formula_lines(fig, est):
    """Wrap at term boundaries using the actual rendered math-text width."""
    renderer = fig.canvas.get_renderer()
    lines, line = [], r'\widehat{s}(n)\approx '
    has_term = False
    for part in formula_parts(est):
        candidate = line + ' ' + part
        probe = fig.text(0, 0, '$' + candidate + '$', fontsize=12)
        width = probe.get_window_extent(renderer).width
        probe.remove()
        if has_term and width > 0.86 * fig.bbox.width:
            lines.append('$' + line + '$')
            line = r'\quad ' + part
        else:
            line = candidate
        has_term = True
    return lines + ['$' + line + '$']


def add_formula(fig, est):
    lines = formula_lines(fig, est)
    features = {term['feature'] for term in est['formula_terms']
                if round(term['coefficient'], 4) != 0}
    definitions = []
    if 'm' in features:
        definitions.append(r'$m=\lfloor\log_2 n\rfloor+1$')
    if 'popcount(n)' in features:
        definitions.append(r'$p=\mathrm{popcount}(n)$')
    definitions.append('Coefficients rounded to 4 decimal places.')
    footer_height = 0.26 * len(lines) + 0.38
    height = 5 + footer_height
    fig.set_size_inches(9, height)
    fig.tight_layout(rect=(0, footer_height / height, 1, 1))
    for i, line in enumerate(lines):
        fig.text(0.10, (footer_height - 0.08 - 0.26*i) / height, line,
                 fontsize=12, color='dimgray', va='top')
    fig.text(0.10, 0.10 / height, ';  '.join(definitions),
             fontsize=9, color='dimgray', va='bottom')


def plot(f, basis):
    pts = [(n, best_path(f, basis, n)[0]) for n in NS if best_path(f, basis, n)]
    if len(pts) < 2:
        return None
    est = estimate(pts, f, basis)
    x = np.array([p[0] for p in pts], dtype=float)
    y = np.array([p[1] for p in pts], dtype=float)
    fig, ax = plt.subplots(figsize=(9, 5))
    if est:
        fx = [p[0] for p in est['fitted']]
        fy = [p[1] for p in est['fitted']]
        ax.plot(fx, fy, color='gray', linewidth=1.5, zorder=1,
                label=r'$\widehat{s}(n)$: finite-size fit')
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
    if est:
        add_formula(fig, est)
    else:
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
