"""Share the OR-pairing front for joint low thresholds and weight classes.

See the joint-prefix corollary in uniform_collision.md for the all-n count.
This module never installs circuits or launches SAT searches.
"""

import hashlib
import json
from pathlib import Path

from store import REPO
from uniform_collision import auxiliary, auxiliary_bound, collision_flags, depth
from verify import check_bdd
from xaig import XAIG


def bound(n, classes=False):
    assert n >= 1
    if n == 1:
        return 0
    prefix = 3*n-depth(n)-3+auxiliary_bound(depth(n))
    return prefix + (2 if classes else 0)


def build(n, classes=False):
    assert n >= 1
    c = XAIG(n)
    flags = collision_flags(c, c.inputs())
    two, three = auxiliary(c, flags)
    xs = c.inputs()
    while len(xs) > 1:
        m = len(xs)//2
        xs = [c.OR(xs[2*i], xs[2*i+1]) for i in range(m)] + xs[2*m:]
    one = xs[0]
    c.outputs = ([one^1, c.AND(one, two^1), c.AND(two, three^1), three]
                 if classes else [one, two, three])
    return c.cleanup()


def main():
    checks = []
    for n in list(range(1,129)) + [255,256]:
        for classes in (False,True):
            c = build(n, classes)
            tables = ([list(map(int, (s==0, s==1, s==2, s>=3))) for s in range(n+1)]
                      if classes else [list(map(int,(s>=1,s>=2,s>=3))) for s in range(n+1)])
            tables = [list(t) for t in zip(*tables)]
            assert c.is_aig() and c.size() <= bound(n,classes)
            assert check_bdd(c,tables)[0], (n,classes)
            checks.append(dict(n=n,classes=classes,size=c.size(),bound=bound(n,classes)))
    root = Path(REPO)
    report = dict(proof='util/uniform_collision.md',
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        dependency_sha256={name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            for name in ('uniform_collision.py','uniform_bounds.py','uniform_multipartite.py')},
        all_n_integer_bound='joint THR1/2/3 <= 3n-ell-3+H(ell), n>=2; add 2 for classes 0,1,2,>=3',
        literature_novelty_established=False,full_bdd_checks=checks)
    (root/'util/data/uniform_collision_prefix.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Joint-prefix and weight-class full BDD checks:',len(checks))


if __name__ == '__main__':
    main()
