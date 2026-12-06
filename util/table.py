"""Print the table of the best sizes (markdown) and optionally re-verify all
stored circuits.

Usage: python table.py [--verify]
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spec import FUNCTIONS, BASES, NS  # noqa: E402
from store import best_path  # noqa: E402
from verify import verify_file  # noqa: E402


def markdown():
    out = []
    out.append('| n | ' + ' | '.join(FUNCTIONS) + ' |')
    out.append('|---|' + '---|' * len(FUNCTIONS))
    for n in NS:
        row = []
        for f in FUNCTIONS:
            cells = []
            for b in BASES:
                p = best_path(f, b, n)
                cells.append(str(p[0]) if p else '–')
            row.append(' / '.join(cells))
        out.append('| %d | %s |' % (n, ' | '.join(row)))
    return '\n'.join(out)


if __name__ == '__main__':
    if '--verify' in sys.argv:
        bad = 0
        for f in FUNCTIONS:
            for b in BASES:
                for n in NS:
                    p = best_path(f, b, n)
                    if p:
                        ok, msg = verify_file(p[1])
                        if not ok:
                            bad += 1
                            print('FAIL', p[1], msg)
        print('verification failures:', bad)
    print(markdown())
