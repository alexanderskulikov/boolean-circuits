"""Charged, checked arithmetic synthesis after a fixed circuit prefix.

Prefix outputs begin with fixed actual macro outputs; the remaining
prefix outputs expose intermediates. UNSAT only excludes this prefix.
"""

import argparse
from functools import lru_cache
import itertools
import json
from pathlib import Path

from exact import check_rows,synth,SAT
from xaig import XAIG


def evaluate(c,xs):
    values=[0]+list(xs)
    for kind,a,b in c.nodes[c.n+1:]:
        x,y=values[a>>1]^(a&1),values[b>>1]^(b&1)
        values.append(x&y if kind=='AND' else x^y)
    return tuple(values[lit>>1]^(lit&1) for lit in c.outputs)


def expose(prefix,fixed):
    """Expose every gate, preserving the fixed output's actual polarity."""
    nodes={lit>>1 for lit in fixed}
    # Call before cleanup while the old literal numbers still apply.
    prefix.outputs=list(fixed)+[2*v for v in range(prefix.n+1,len(prefix.nodes)) if v not in nodes]
    return prefix.cleanup()


def search(rows,prefix,total_size,basis,timeout,fixed_outputs=1):
    assert basis!='u2' or prefix.is_aig()
    remaining=total_size-prefix.size()
    if remaining<0:return 'prefix_over_budget',None
    extended=[]
    for xs,ys in rows:
        extra=evaluate(prefix,xs)
        assert all(tuple(y[:fixed_outputs])==extra[:fixed_outputs] for y in ys)
        extended.append((tuple(xs)+extra+(0,),frozenset(tuple(y[fixed_outputs:]) for y in ys)))
    outputs=len(next(iter(rows[0][1])))-fixed_outputs
    status,c0=synth(prefix.n+len(prefix.outputs)+1,outputs,extended,remaining,basis,timeout=timeout)
    if status!=SAT:return status,None
    c=XAIG(prefix.n);extra=c.compose(prefix,c.inputs())
    c.outputs=extra[:fixed_outputs]+c.compose(c0,c.inputs()+extra+[0]);c=c.cleanup()
    assert c.size()<=total_size and check_rows(c,rows) and (basis!='u2' or c.is_aig())
    return status,c


def xor3(c,a,b,variant):
    if variant:return c.OR(c.AND(a,b^1),c.AND(a^1,b))
    return c.AND(c.OR(a,b),c.AND(a,b)^1)


def two_wire_tasks(preparations,budget=30):
    """Two parity tree shapes and the two standard U2 XOR expansions."""
    from chain import ser
    tasks=[]
    for encoding,prep in preparations.items():
        assert tuple(encoding) in ((0,1,9,2),(0,1,2,1))
        for shape,v1,v2 in itertools.product(range(2),repeat=3):
            c=XAIG(5);z,a,b,d,e=c.inputs()
            if tuple(encoding)==(0,1,9,2):pa,pb=c.AND(a,b^1),c.AND(d,e^1)
            else:pa,pb=a,d
            aa,bb,cc=(pa,pb,z) if shape==0 else (z,pa,pb)
            parity=xor3(c,xor3(c,aa,bb,v1),cc,v2);prefix=expose(c,[parity])
            tasks.append(dict(kind='encoded_layer',source_encoding=encoding,target_encoding=encoding,
                preparation=ser(prep),basis='u2',gates=13-prep.size(),budget=budget,priority=174,
                attempt=0,campaign='fixed-parity-u2-prefix',prefix_circuit=ser(prefix),
                fixed_outputs=1,parity_tree_shape=shape,xor_variants=[v1,v2]))
    return tasks


@lru_cache(maxsize=None)
def xor_trees(leaves,colored=True):
    """Unordered binary trees, optionally choosing each U2 XOR expansion.

    Leaf permutations are immaterial only for the raw seven-input macro.
    This enumerates XOR-tree prefixes, not arbitrary parity circuits.
    """
    assert leaves>=1
    if leaves==1:return (None,)
    out=set()
    for left in range(1,leaves//2+1):
        right=leaves-left
        for a,b in itertools.product(xor_trees(left,colored),xor_trees(right,colored)):
            a,b=sorted((a,b),key=repr)
            for variant in (range(2) if colored else (0,)):
                out.add((variant,a,b))
    return tuple(sorted(out,key=repr))


def tree_prefix(tree,basis):
    def count(t):return 1 if t is None else count(t[1])+count(t[2])
    c=XAIG(count(tree));inputs=iter(c.inputs())
    def build(t):
        if t is None:return next(inputs)
        variant,a,b=t;x,y=build(a),build(b)
        return xor3(c,x,y,variant) if basis=='u2' else c.XOR(x,y)
    return expose(c,[build(tree)])


def raw_tree_tasks(u2_budget=10,b2_budget=30):
    """Search 616 charged U2 and 11 B2 parity-tree restrictions.

    The remaining outputs are redundant ordinary carry bits, so their
    individual truth tables are free. Every actual gate remains charged.
    """
    from chain import ser
    prep=XAIG(3);prep.outputs=prep.inputs();tasks=[]
    encoding=tuple(code.bit_count() for code in range(8))
    for basis,budget,priority in (('u2',u2_budget,172),('b2',b2_budget,173)):
        for tree in xor_trees(7,basis=='u2'):
            prefix=tree_prefix(tree,basis)
            tasks.append(dict(kind='sum_opt',wide_tokens=True,encoding=encoding,n=7,
                basis=basis,preparation=ser(prep),gates=20 if basis=='u2' else 13,
                budget=budget,priority=priority,attempt=0,
                campaign='raw-seven-input-parity-trees',prefix_circuit=ser(prefix),
                fixed_outputs=1,xor_tree=tree,restricted_search_only=True))
    return tasks


def refine_parity_decoders(representations,timeout=1):
    """Find checked small decoders for inexpensive wide preparations.

    Only valid codes constrain the decoder. Timeouts at smaller sizes do
    not imply optimality of the first decoder found.
    """
    from chain import deser,ser
    from encoded_wide import bits,preparation_rows
    best={}
    for task in representations:
        basis=task['basis'];encoding=tuple(task['encoding']);prep=deser(task['preparation'])
        if prep.size()>(2 if basis=='b2' else 3):continue
        if encoding==tuple(code.bit_count() for code in range(8)):continue
        assert check_rows(prep,preparation_rows(encoding))
        key=(basis,encoding)
        if key not in best or prep.size()<best[key].size():best[key]=prep
    data=[]
    for (basis,encoding),prep in sorted(best.items()):
        gates=(13 if basis=='b2' else 20)-prep.size()
        maximum=(gates-(2 if basis=='b2' else 6))//2
        rows=[(bits(code),(value%2,)) for code,value in enumerate(encoding) if value!=9]
        item=dict(basis=basis,encoding=encoding,preparation=ser(prep),queries=[],
                  optimality_claim=False)
        for size in range(maximum+1):
            status,c0=synth(4,1,[(xs+(0,),ys) for xs,ys in rows],size,basis,timeout=timeout)
            item['queries'].append(dict(gates=size,status=status))
            if status!=SAT:continue
            c=XAIG(3);c.outputs=c.compose(c0,c.inputs()+[0]);c=c.cleanup()
            assert check_rows(c,rows) and (basis!='u2' or c.is_aig())
            item.update(decoder=ser(c),decoder_size=c.size());break
        data.append(item)
    return data


def wide_parity_tasks(decoders,budget=15):
    from chain import deser,ser
    from encoded_wide import macro_rows
    tasks=[]
    for data in decoders:
        if 'decoder' not in data:continue
        basis=data['basis'];encoding=tuple(data['encoding']);decoder=deser(data['decoder'])
        prep=deser(data['preparation']);gates=(13 if basis=='b2' else 20)-prep.size()
        for shape in range(2):
            for v1,v2 in (itertools.product(range(2),repeat=2) if basis=='u2' else [(0,0)]):
                c=XAIG(7);z,*xs=c.inputs()
                pa=c.compose(decoder,xs[:3])[0];pb=c.compose(decoder,xs[3:])[0]
                aa,bb,cc=(pa,pb,z) if shape==0 else (z,pa,pb)
                join=lambda a,b,v:xor3(c,a,b,v) if basis=='u2' else c.XOR(a,b)
                prefix=expose(c,[join(join(aa,bb,v1),cc,v2)])
                if prefix.size()>gates:continue
                for xs,ys in macro_rows(encoding):
                    assert {y[0] for y in ys}=={evaluate(prefix,xs)[0]}
                tasks.append(dict(kind='sum_opt',wide_tokens=True,encoding=encoding,n=7,basis=basis,
                    preparation=data['preparation'],gates=gates,budget=budget,priority=175,
                    attempt=0,campaign='partial-wide-parity-prefix',prefix_circuit=ser(prefix),
                    fixed_outputs=1,decoder=data['decoder'],parity_tree_shape=shape,
                    xor_variants=[v1,v2],restricted_search_only=True))
    return tasks


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-trees',action='store_true')
    parser.add_argument('--wide-tasks',type=Path,nargs='+')
    parser.add_argument('--decoders-out',type=Path)
    parser.add_argument('--tasks-out',type=Path,required=True)
    parser.add_argument('--u2-budget',type=int,default=10)
    parser.add_argument('--b2-budget',type=int,default=30)
    args=parser.parse_args()
    if args.raw_trees:
        tasks=raw_tree_tasks(args.u2_budget,args.b2_budget)
    elif args.wide_tasks:
        representations=[t for path in args.wide_tasks for t in json.loads(path.read_text())]
        data=refine_parity_decoders(representations)
        if args.decoders_out:args.decoders_out.write_text(json.dumps(data,indent=2)+'\n')
        tasks=wide_parity_tasks(data)
    else:parser.error('select --raw-trees or --wide-tasks')
    args.tasks_out.write_text(json.dumps(tasks,indent=2)+'\n')
    print('Wrote',len(tasks),'charged parity-tree restrictions')
