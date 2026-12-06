"""Get circuits for n inputs from stored circuits for N > n inputs by fixing
N - n inputs to constants (gate elimination).  For example,
TH_k^{N}(x, 0) = TH_k^{N-1}(x), TH_k^{N}(x, 1) = TH_{k-1}^{N-1}(x),
MAJ_9(x, 0) = MAJ_8(x).  Outputs that become constant are dropped; the result is
tried against every function (import_existing.identify).

Usage: python restrict.py [max fixed inputs, default 3]
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xaig import XAIG  # noqa: E402
from spec import FUNCTIONS, BASES, NS  # noqa: E402
from store import best_circuit, save  # noqa: E402
from import_existing import identify  # noqa: E402


def fix(c, zeros, ones):
    n = c.n - zeros - ones
    d = XAIG(n)
    lits = d.inputs() + [0] * zeros + [1] * ones
    outs = d.compose(c, lits)
    d.outputs = [o for o in outs if o > 1]
    return d.cleanup()


def main(maxfix=3):
    for f in FUNCTIONS:
        for b in BASES:
            for N in NS:
                c = best_circuit(f, b, N)
                if c is None:
                    continue
                for z in range(0, maxfix + 1):
                    for o in range(0, maxfix + 1 - z):
                        if z + o == 0 or N - z - o < 2:
                            continue
                        d = fix(c, z, o)
                        if not d.outputs:
                            continue
                        for g, e in identify(d):
                            src = '%s_%s_n%02d with %d inputs fixed to 0 and %d to 1' % (f, b, N, z, o)
                            if e.is_aig():
                                save(e, g, 'u2', e.n, src)
                            save(e, g, 'b2', e.n, src)


if __name__ == '__main__':
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
