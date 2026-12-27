"""Regenerate README.md (static text + the table of the best sizes)."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import FUNCTIONS, BASES, NS  # noqa: E402
from mod3_bounds import mod3_b2_size  # noqa: E402
from store import best_path, REPO  # noqa: E402

HEAD = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'README_head.md')).read()


def table():
    exact = {}
    p = os.path.join(REPO, 'util', 'data', 'exact_small.json')
    if os.path.exists(p):
        exact = json.load(open(p))
    out = ['| n | ' + ' | '.join(FUNCTIONS) + ' |', '|---:|' + ':---:|' * len(FUNCTIONS)]
    for n in NS:
        row = []
        for f in FUNCTIONS:
            cells = []
            for b in BASES:
                bp = best_path(f, b, n)
                if not bp:
                    cells.append('–')
                    continue
                e = exact.get('%s %s %d' % (f, b, n))
                optimal = e and e.get('optimal') and e.get('size') == bp[0]
                # The all-n theorem is separate from the small SAT records.
                if f == 'mod3' and b == 'b2':
                    optimal = bp[0] == mod3_b2_size(n)
                mark = '**' if optimal else ''
                cells.append('%s%d%s' % (mark, bp[0], mark))
            row.append(' / '.join(cells))
        out.append('| %d | %s |' % (n, ' | '.join(row)))
    return '\n'.join(out)


def forecasts():
    p = os.path.join(REPO, 'util', 'data', 'coefficients.json')
    if not os.path.exists(p):
        return ''
    coef = json.load(open(p))
    known = json.load(open(os.path.join(REPO, 'util', 'data', 'bounds.json')))['functions']
    rows = ['| function | basis | lower | predicted | upper |',
            '|---|---|---:|---:|---:|']
    for f in FUNCTIONS:
        for b in BASES:
            e = coef.get('%s %s' % (f, b))
            predicted = ('%.4f' % e['a']).rstrip('0').rstrip('.') if e else '–'
            d = known[f][b]
            rows.append('| %s | %s | %g | %s | %g |' %
                        (f if b == BASES[0] else '', b.upper(),
                         d['lower_coefficient'], predicted, d['upper_coefficient']))
    return '\n'.join(rows)


def bounds():
    data = json.load(open(os.path.join(REPO, 'util', 'data', 'bounds.json')))['functions']
    labels = {'majority': 'MAJ', 'sum': 'SUM', 'sort': 'SORT', 'mod3': 'MOD_3',
              'mod4': 'MOD_4', 'threshold2': 'THR_2', 'threshold3': 'THR_3',
              'threshold4': 'THR_4', 'exact2': 'EXACT_2', 'exact3': 'EXACT_3', 'aox': 'AOX'}
    rows = ['| function | basis | lower bound | upper bound |', '|---|---|---|---|']
    for f in ('sum', 'majority', 'mod3', 'mod4', 'sort',
              'threshold2', 'threshold3', 'threshold4', 'exact2', 'exact3', 'aox'):
        for b in BASES:
            label = '$\\mathrm{%s}$' % labels[f] if b == 'b2' else ''
            d = data[f][b]
            # Markdown uses | as a cell separator even inside math.
            rows.append('| %s | %s | %s | %s |' %
                        (label, b, d['lower'].replace('|', '\\mid '),
                         d['upper'].replace('|', '\\mid ')))
    return '\n'.join(rows)


def github_math(markdown):
    """Protect inline TeX from Markdown's emphasis and backslash escapes."""
    # GitHub's $`...`$ syntax also works next to parentheses, where $...$
    # can be left unrendered. Keep display math and protected spans intact.
    return re.sub(r'\$\$.*?\$\$|\$`.*?`\$|\$([^$]+)\$',
                  lambda m: ('$`%s`$' % ' '.join(m[1].split())
                             if m[1] is not None else m[0]),
                  markdown, flags=re.DOTALL)


def render():
    return github_math(
        HEAD.replace('{{TABLE}}', table()).replace('{{PLOTS}}', plots())
        .replace('{{FORECASTS}}', forecasts()).replace('{{BOUNDS}}', bounds()))


def plots():
    rows = ['| b2 | u2 |', '|---|---|']
    for f in FUNCTIONS:
        rows.append('| ![%s b2](%s/%s_b2.png) | ![%s u2](%s/%s_u2.png) |' % (f, f, f, f, f, f))
    return '\n'.join(rows)


if __name__ == '__main__':
    with open(os.path.join(REPO, 'README.md'), 'w') as f:
        f.write(render())
    print('README.md written')
