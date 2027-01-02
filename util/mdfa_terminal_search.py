"""Bounded synthesis of carry-only MDFA terminals, not full-function lower bounds.

A token (p,x) has value x+(x XOR p). Preserve floor((sum(values)+d)/2)
on the successor tokens/bits. Every code is allowed on both sides.
Only a verified positive witness may be used in a uniform construction.
"""

import argparse
import itertools
import json
from pathlib import Path
import time

from chain import ser
from exact import SAT,check_rows,synth
from mdfa_bounds import mdfa
from mdfa_offset import plus_one_token,stockmeyer_carry
from mdfa_terminals import carry_plus_one
from xaig import XAIG


def represented(xs):
    total=sum(xs[j+1]+(xs[j+1]^xs[j]) for j in range(0,len(xs)-1,2))
    return total+(xs[-1] if len(xs)%2 else 0)


def carry_rows(height,constant):
    assert height>=2 and constant in (0,1)
    successor=(height+constant)//2
    allowed={value:frozenset(ys for ys in itertools.product((0,1),repeat=successor)
                            if represented(ys)==value)
             for value in range(successor+1)}
    return [(xs,allowed[(represented(xs)+constant)//2])
            for xs in itertools.product((0,1),repeat=height)]


def threshold_rows(height,threshold):
    assert 1<=threshold<=height
    return [(xs,(int(represented(xs)>=threshold),))
            for xs in itertools.product((0,1),repeat=height)]


def known_terminal(height,constant):
    """The existing compositional upper bound, for positive controls."""
    c=XAIG(height);xs=c.inputs();pairs=[xs[i:i+2] for i in range(0,height-1,2)]
    single=xs[-1] if height%2 else None;had_single=single is not None
    running=single if had_single else constant;out=[]
    if had_single and constant and len(pairs)>=2 and len(pairs)%2==0:
        while len(pairs)>2:
            a,b=pairs[-2:];del pairs[-2:]
            running,token=mdfa(c,running,a,b);out.extend(token)
        token,single=carry_plus_one(c,running,*pairs);out.extend(token)
    else:
        while len(pairs)>=2:
            a,b=pairs[-2:];del pairs[-2:]
            running,token=mdfa(c,running,a,b);out.extend(token)
        if had_single and constant:
            if pairs:out.extend(plus_one_token(c,running,pairs[0]));single=None
            else:single=running
        else:single=stockmeyer_carry(c,running,pairs[0]) if pairs else None
    if single is not None:out.append(single)
    c.outputs=out;c=c.cleanup()
    assert len(out)==(height+constant)//2
    assert check_rows(c,carry_rows(height,constant))
    return c


def search(height,constant,size,budget,basis='b2',first_gate_pair=None,threshold=None):
    rows=(carry_rows(height,constant) if threshold is None else threshold_rows(height,threshold))
    start=time.monotonic();outputs=(height+constant)//2 if threshold is None else 1
    status,c0=synth(height+1,outputs,[(xs+(0,),ys) for xs,ys in rows],
                    size,basis,timeout=budget,first_gate_pair=first_gate_pair)
    result=dict(height=height,constant=constant,threshold=threshold,basis=basis,target=size,status=status,
                seconds=time.monotonic()-start,scope='Only this terminal relation and restrictions',
                first_gate_pair=first_gate_pair)
    if status==SAT:
        c=XAIG(height);c.outputs=c.compose(c0,c.inputs()+[0]);c=c.cleanup()
        assert check_rows(c,rows) and (basis!='u2' or c.is_aig())
        result.update(size=c.size(),circuit=ser(c),every_input_code_checked=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--height',type=int,required=True);p.add_argument('--constant',type=int,choices=(0,1),default=0)
    p.add_argument('--threshold',type=int)
    p.add_argument('--gates',type=int,required=True);p.add_argument('--budget',type=int,default=120)
    p.add_argument('--basis',choices=('b2','u2'),default='b2')
    p.add_argument('--first-gate-pair',type=int,nargs=2)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();d=search(a.height,a.constant,a.gates,a.budget,a.basis,a.first_gate_pair,a.threshold)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))
