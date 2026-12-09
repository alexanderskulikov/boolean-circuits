"""Regenerate README.md (static text + the table of the best sizes)."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import FUNCTIONS, BASES, NS  # noqa: E402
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
                mark = '**' if e and e.get('optimal') and e.get('size') == bp[0] else ''
                cells.append('%s%d%s' % (mark, bp[0], mark))
            row.append(' / '.join(cells))
        out.append('| %d | %s |' % (n, ' | '.join(row)))
    return '\n'.join(out)


# Leading coefficients of the known bounds (section "Known bounds" of
# README_head.md): (lower, upper) for each function and basis; None when no
# bound with an explicit linear coefficient is known.
BOUNDS = {
    'majority b2': (2.5, 4.5), 'majority u2': (2.5, 7),
    'mod3 b2': (2.5, 3), 'mod3 u2': (4, 5.5),
    'mod4 b2': (2.5, 2.5), 'mod4 u2': (4, 5),
    'sort b2': (3, 6.5), 'sort u2': (3, None),
    'sum b2': (2.5, 4.5), 'sum u2': (4, 7),
    'threshold2 b2': (2, 2), 'threshold2 u2': (2, 2),
    'threshold3 b2': (2, 3), 'threshold3 u2': (2, 3),
    'threshold4 b2': (2, 3.5), 'threshold4 u2': (2, 4),
    'exact2 b2': (2, 4.5), 'exact2 u2': (2, 7),
    'exact3 b2': (2, 4.5), 'exact3 u2': (2, 7),
}


def coefficients():
    p = os.path.join(REPO, 'util', 'data', 'coefficients.json')
    coef = json.load(open(p)) if os.path.exists(p) else {}
    fmt = lambda x: '–' if x is None else ('%g' % x)  # noqa: E731
    rows = ['| function | basis | lower | predicted | upper |', '|---|---|:---:|:---:|:---:|']
    for f in FUNCTIONS:
        for b in BASES:
            e = coef.get('%s %s' % (f, b))
            if not e:
                pred = '–'
            elif e['uncertain']:
                pred = '%.2f ? (%.2f–%.2f)' % (e['a'], e['low'], e['high'])
            else:
                pred = '%.2f' % e['a']
            lo, up = BOUNDS['%s %s' % (f, b)]
            rows.append('| %s | %s | %s | %s | %s |' % (f, b, fmt(lo), pred, fmt(up)))
    return '\n'.join(rows)


def plots():
    rows = ['| b2 | u2 |', '|---|---|']
    for f in FUNCTIONS:
        rows.append('| ![%s b2](%s/%s_b2.png) | ![%s u2](%s/%s_u2.png) |' % (f, f, f, f, f, f))
    return '\n'.join(rows)


if __name__ == '__main__':
    with open(os.path.join(REPO, 'README.md'), 'w') as f:
        f.write(HEAD.replace('{{TABLE}}', table()).replace('{{PLOTS}}', plots())
                .replace('{{COEFFICIENTS}}', coefficients()))
    print('README.md written')
