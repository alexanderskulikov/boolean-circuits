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


def coefficients():
    p = os.path.join(REPO, 'util', 'data', 'coefficients.json')
    if not os.path.exists(p):
        return ''
    coef = json.load(open(p))
    rows = ['| function | b2 | u2 |', '|---|:---:|:---:|']
    for f in FUNCTIONS:
        cells = []
        for b in BASES:
            e = coef.get('%s %s' % (f, b))
            if not e:
                cells.append('–')
            elif e['uncertain']:
                cells.append('%.2f ? (%.2f–%.2f)' % (e['a'], e['low'], e['high']))
            else:
                cells.append('%.2f' % e['a'])
        rows.append('| %s | %s |' % (f, ' | '.join(cells)))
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
