"""Conditional larger raw-token arithmetic targets with charged parity trees.

Four-bit tokens represent counts 0..4. A nine-input/five-output macro
of size27 U2 or17 B2 would give uniform coefficients27/4 or17/4.
Neither target is asserted to be achieved.
"""

import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path

from chain import ser
from encoded_prefix import xor_trees,tree_prefix,evaluate
from encoded_wide import macro_rows
from xaig import XAIG


def decorate(tree,variant):
    if tree is None:return None
    return (variant,decorate(tree[1],variant),decorate(tree[2],variant))


def selected_trees(leaves,limit):
    """Keep every shape in both uniform expansions, then a stable sample."""
    shapes=xor_trees(leaves,False)
    selected={decorate(tree,variant) for tree in shapes for variant in (0,1)}
    all_trees=xor_trees(leaves,True)
    # Canonical ordering can differ after decoration. Match canonical
    # decorated trees by a recursive unordered normalization.
    def canonical(tree):
        if tree is None:return None
        a,b=sorted((canonical(tree[1]),canonical(tree[2])),key=repr)
        return (tree[0],a,b)
    selected={canonical(tree) for tree in selected}
    ranked=sorted((tree for tree in all_trees if tree not in selected),
                  key=lambda tree:hashlib.sha256(repr(tree).encode()).hexdigest())
    selected.update(ranked[:max(0,limit-len(selected))])
    return tuple(sorted(selected,key=repr))


def make_tasks(limit=128,u2_budget=15,b2_budget=20):
    width=4;encoding=tuple(code.bit_count() for code in range(2**width))
    prep=XAIG(width);prep.outputs=prep.inputs();tasks=[]
    rows=list(macro_rows(encoding))
    for basis,trees,gates,budget,priority in (
            ('u2',selected_trees(9,limit),27,u2_budget,177),
            ('b2',xor_trees(9,False),17,b2_budget,178)):
        for tree in trees:
            prefix=tree_prefix(tree,basis)
            for xs,ys in rows:assert {y[0] for y in ys}=={evaluate(prefix,xs)[0]}
            tasks.append(dict(kind='sum_opt',wide_tokens=True,encoding=encoding,n=9,
                basis=basis,preparation=ser(prep),gates=gates,budget=budget,priority=priority,
                attempt=0,campaign='raw-four-bit-token-parity-trees',prefix_circuit=ser(prefix),
                fixed_outputs=1,xor_tree=tree,restricted_search_only=True,
                conditional_coefficient=str(Fraction(gates,width))))
    return tasks


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tasks-out',type=Path,required=True)
    p.add_argument('--u2-prefixes',type=int,default=128);a=p.parse_args()
    tasks=make_tasks(a.u2_prefixes)
    a.tasks_out.write_text(json.dumps(tasks,indent=2)+'\n')
    print('Wrote',len(tasks),'four-bit token parity-prefix targets')
