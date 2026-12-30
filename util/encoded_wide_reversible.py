"""Nonlinear three-wire count encodings from reversible preparations.

Dijkstra over CNOT and positive-control Toffoli paths supplies checked
preparations and inverses, not a claim of optimal Boolean preparation.
All 30 cube-symmetry classes with multiplicities 1,3,3,1 are covered.
"""

import argparse
from functools import lru_cache
import heapq
import itertools
import json
from pathlib import Path

from chain import ser,deser
from exact import check_rows,synth,SAT
from xaig import XAIG,xor_to_and


def canonical(encoding):
    variants=[]
    for perm in itertools.permutations(range(3)):
        row=[None]*8
        for code in range(8):row[sum(((code>>perm[i])&1)<<i for i in range(3))]=encoding[code]
        variants.append((tuple(row),perm))
    return min(variants)


def all_encodings():
    encodings=set()
    for full in range(1,8):
        for ones in itertools.combinations([c for c in range(1,8) if c!=full],3):
            e=[2]*8;e[0]=0;e[full]=3
            for code in ones:e[code]=1
            encodings.add(canonical(e)[0])
    assert len(encodings)==30
    return sorted(encodings)


def build_path(path,perm,basis,inverse=False):
    c=XAIG(3);xs=c.inputs();w=([xs[perm.index(i)] for i in range(3)] if inverse else xs[:])
    for operation in (reversed(path) if inverse else path):
        i,*controls=operation
        term=w[controls[0]] if len(controls)==1 else c.AND(*(w[j] for j in controls))
        w[i]=c.XOR(w[i],term)
    c.outputs=w if inverse else [w[i] for i in perm]
    return (xor_to_and(c) if basis=='u2' else c).cleanup()


@lru_cache(maxsize=2)
def reversible_preparations(basis):
    from encoded_wide import bits,preparation_rows
    assert basis in ('b2','u2')
    initial=(0xaa,0xcc,0xf0);heap=[(0,initial,())];distances={initial:0};out={}
    operations=[(i,j) for i,j in itertools.permutations(range(3),2)]
    operations += [(i,)+tuple(j for j in range(3) if j!=i) for i in range(3)]
    while heap:
        cost,state,path=heapq.heappop(heap)
        if cost!=distances[state]:continue
        e=[None]*8
        for raw in range(8):
            code=sum(((function>>raw)&1)<<i for i,function in enumerate(state))
            assert e[code] is None;e[code]=raw.bit_count()
        encoding,perm=canonical(e)
        if encoding not in out:
            prep=build_path(path,perm,basis);inverse=build_path(path,perm,basis,True)
            assert prep.size()<=cost and check_rows(prep,preparation_rows(encoding))
            combined=XAIG(3);combined.outputs=combined.compose(inverse,combined.compose(prep,combined.inputs()))
            assert check_rows(combined,[(bits(code),bits(code)) for code in range(8)])
            out[encoding]=dict(preparation=prep,inverse=inverse,path=path,output_permutation=perm,
                               path_cost=cost,boolean_optimality_claim=False)
        for operation in operations:
            i,*controls=operation;nxt=list(state)
            term=state[controls[0]] if len(controls)==1 else state[controls[0]]&state[controls[1]]
            nxt[i]^=term;nxt=tuple(nxt)
            step=(1 if basis=='b2' else 3) if len(controls)==1 else (2 if basis=='b2' else 4)
            new=cost+step
            if new<distances.get(nxt,10**6):
                distances[nxt]=new;heapq.heappush(heap,(new,nxt,path+(operation,)))
    assert len(distances)==5040 and sorted(out)==all_encodings()
    return out


def refine_preparations(timeout=2):
    """Try exact small relational preparations; timeout is not optimality."""
    from encoded_wide import linear_preparations,preparation_rows
    old={canonical(e)[0] for e in linear_preparations()};out=[]
    for basis in ('b2','u2'):
        for encoding,data in sorted(reversible_preparations(basis).items()):
            if encoding in old:continue
            best=data['preparation'];initial=best.size();gates=min(initial-1,6 if basis=='b2' else 8)
            rows=preparation_rows(encoding);queries=[]
            while gates>=0:
                status,c0=synth(4,3,[(xs+(0,),ys) for xs,ys in rows],gates,basis,timeout=timeout)
                queries.append(dict(gates=gates,status=status))
                if status!=SAT:break
                c=XAIG(3);c.outputs=c.compose(c0,c.inputs()+[0]);c=c.cleanup()
                assert check_rows(c,rows) and (basis!='u2' or c.is_aig())
                if c.size()<best.size():best=c
                gates=c.size()-1
            out.append(dict(basis=basis,encoding=encoding,circuit=ser(best),size=best.size(),
                            initial_size=initial,queries=queries,optimality_claim=False))
    return out


def make_tasks(budget=60,refinements=None):
    from encoded_wide import linear_preparations
    from encoded_wide import preparation_rows
    old={canonical(e)[0] for e in linear_preparations()};tasks=[]
    refined={(d['basis'],tuple(d['encoding'])):deser(d['circuit']) for d in (refinements or [])}
    for basis in ('b2','u2'):
        for encoding,data in sorted(reversible_preparations(basis).items()):
            if encoding in old:continue
            prep=data['preparation'];candidate=refined.get((basis,encoding))
            if candidate is not None:
                assert candidate.n==3 and len(candidate.outputs)==3 and check_rows(candidate,preparation_rows(encoding))
                assert basis!='u2' or candidate.is_aig()
                if candidate.size()<prep.size():prep=candidate
            gates=(13 if basis=='b2' else 20)-prep.size()
            if gates<1:continue
            tasks.append(dict(kind='sum_opt',wide_tokens=True,encoding=encoding,n=7,basis=basis,
                preparation=ser(prep),gates=gates,budget=budget,priority=182,attempt=0,
                campaign='nonlinear-three-wire-encodings',reversible_path=data['path'],
                output_permutation=data['output_permutation'],preparation_optimality_claim=False))
    return tasks


def partial_tasks(refinements,budget=45):
    """Close reachable preparation-code subsets under the same macro.

    Inputs outside the declared valid subset are don't-cares; outputs
    MUST remain inside it. Every input weight still has a valid code.
    """
    from encoded_prefix import evaluate
    from encoded_wide import bits,preparation_rows
    best={}
    for data in refinements:
        basis=data['basis'];encoding=tuple(data['encoding']);prep=deser(data['circuit'])
        used={sum(v<<j for j,v in enumerate(evaluate(prep,bits(raw)))) for raw in range(8)}
        unused=[code for code in range(8) if code not in used]
        subsets={tuple(unused)}|{(code,) for code in unused}
        for removed in sorted(subsets):
            if not removed:continue
            partial=list(encoding)
            for code in removed:partial[code]=9
            target,perm=canonical(partial);c=XAIG(3);ys=c.compose(prep,c.inputs())
            c.outputs=[ys[i] for i in perm];c=c.cleanup()
            assert check_rows(c,preparation_rows(target))
            key=(basis,target)
            if key not in best or c.size()<best[key][0].size():best[key]=(c,encoding,perm,removed)
    tasks=[]
    for (basis,encoding),(prep,parent,perm,removed) in sorted(best.items()):
        gates=(13 if basis=='b2' else 20)-prep.size()
        if gates<1:continue
        tasks.append(dict(kind='sum_opt',wide_tokens=True,encoding=encoding,n=7,basis=basis,
            preparation=ser(prep),gates=gates,budget=budget,priority=181,attempt=0,
            campaign='closed-partial-three-wire-codes',parent_encoding=parent,
            parent_wire_permutation=perm,unused_parent_codes=removed,
            valid_codes=sum(value!=9 for value in encoding)))
    return tasks


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tasks-out',type=Path)
    p.add_argument('--refine-preparations-out',type=Path);p.add_argument('--preparations',type=Path)
    p.add_argument('--partial',action='store_true')
    p.add_argument('--budget',type=int,default=60);a=p.parse_args()
    if a.refine_preparations_out:
        data=refine_preparations()
        a.refine_preparations_out.write_text(json.dumps(data,indent=2)+'\n')
        print('Checked',len(data),'preparations;',sum(d['size']<d['initial_size'] for d in data),'smaller')
    else:
        if a.tasks_out is None:p.error('--tasks-out or --refine-preparations-out required')
        refined=json.loads(a.preparations.read_text()) if a.preparations else None
        tasks=partial_tasks(refined,a.budget) if a.partial else make_tasks(a.budget,refined)
        a.tasks_out.write_text(json.dumps(tasks,indent=2)+'\n')
        print('Wrote',len(tasks),'nonlinear three-wire targets')
