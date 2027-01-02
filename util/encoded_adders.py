"""Relational double adders with two-wire encodings of counts 0,1,2.

A macro consumes a bit and two encoded pairs, and emits their parity and
an encoded pair representing half the total. If preparation costs a and
the macro costs t, a fixed encoding gives SUM_n <= (a+t)n/2+O(log n).
Unlike full SUM_5, neither carry bit is required to have a fixed meaning.
"""

from fractions import Fraction
import itertools
import json
from pathlib import Path

from chain import ser,deser
from exact import synth,SAT,check_rows
from partial_sum import half_adder,full_adder
from xaig import XAIG,write_bench,xor_to_and


def code_bits(code):
    return (code&1,(code>>1)&1)


def encodings(maximum=2):
    transforms=[]
    for perm in itertools.permutations(range(2)):
        for mask in range(4):
            transforms.append(tuple(sum(((code>>perm[i])&1)<<i for i in range(2))^mask
                                    for code in range(4)))
    def canonical(e):
        variants=[]
        for transform in transforms:
            row=[9]*4
            for old,new in enumerate(transform):
                row[new]=e[old]
            variants.append(tuple(row))
        return min(variants)
    values=tuple(range(maximum+1))+(9,)
    return sorted({canonical(e) for e in itertools.product(values,repeat=4)
                   if set(range(maximum+1))<=set(e)})


def allowed_codes(encoding,state):
    return [code_bits(i) for i,s in enumerate(encoding) if s==state]


def preparation_rows(encoding):
    maximum=max(s for s in encoding if s!=9)
    return [(xs,frozenset(allowed_codes(encoding,sum(xs))))
            for xs in itertools.product((0,1),repeat=maximum)]


def prepare(encoding,basis):
    rows=preparation_rows(encoding)
    maximum=max(s for s in encoding if s!=9)
    # A verified fallback avoids treating a bounded exact-synthesis timeout
    # as a failure to prepare the representation. It need not be optimal.
    fallback=XAIG(maximum)
    if maximum==2:
        lo,hi=(half_adder(fallback,*fallback.inputs()) if basis=='u2' else
               (fallback.XOR(*fallback.inputs()),fallback.AND(*fallback.inputs())))
    else:
        from store import best_circuit
        lo,hi=fallback.compose(best_circuit('sum',basis,3),fallback.inputs())
    outputs=[]
    for bit in range(2):
        tt=''.join(str((encoding.index(min(p+2*h,maximum))>>bit)&1)
                   for p in (0,1) for h in (0,1))
        outputs.append(fallback.gate_tt(tt,lo,hi))
    fallback.outputs=outputs
    if basis=='u2':fallback=xor_to_and(fallback)
    fallback=fallback.cleanup()
    assert check_rows(fallback,rows)
    for size in range(fallback.size()):
        status,c0=synth(maximum+1,2,[(xs+(0,),ys) for xs,ys in rows],size,basis,timeout=1)
        if status==SAT:
            c=XAIG(maximum);c.outputs=c.compose(c0,c.inputs()+[0]);c=c.cleanup()
            assert check_rows(c,rows) and (basis!='u2' or c.is_aig())
            return c
    return fallback


def macro_rows(source,target=None):
    target=source if target is None else target
    for a,sa in enumerate(source):
        if sa==9:continue
        for b,sb in enumerate(source):
            if sb==9:continue
            for z in (0,1):
                s=sa+sb+z
                yield ((z,)+code_bits(a)+code_bits(b),
                       frozenset((s%2,)+code for code in allowed_codes(target,s//2)))


def decode_state(c,wires,encoding,state):
    out=0
    for code,value in enumerate(encoding):
        if value==state:
            term=c.AND(*(wire^(1-bit) for wire,bit in zip(wires,code_bits(code))))
            out=c.OR(out,term)
    return out


def build_sum(n,encoding,preparation,macro,basis,layers=None,cycle_start=None):
    """An optional layer list changes encoding at successive bit columns.

    Each item is (source, target, macro). With cycle_start=None the last
    item is a repeated self loop. Otherwise repeat layers[cycle_start:].
    """
    c=XAIG(n)
    xs=c.inputs()
    maximum=max(s for s in encoding if s!=9)
    full=n//maximum*maximum
    pairs=[c.compose(preparation,xs[i:i+maximum]) for i in range(0,full,maximum)]
    singles=xs[full:]
    outputs=[]
    for level in range(n.bit_length()):
        target=encoding
        if layers is not None:
            if cycle_start is None:index=min(level,len(layers)-1)
            else:
                assert 0<=cycle_start<len(layers)
                index=(level if level<len(layers) else
                       cycle_start+(level-cycle_start)%(len(layers)-cycle_start))
            source,target,macro=layers[index]
            assert tuple(source)==tuple(encoding)
            assert max(s for s in target if s!=9)==maximum
        single=singles.pop() if singles else 0
        next_pairs=[]
        while len(pairs)>=2:
            a,b=pairs[-2:];del pairs[-2:]
            ys=c.compose(macro,[single]+list(a)+list(b))
            single=ys[0];next_pairs.append(ys[1:])
        current=singles+[single]
        if pairs:
            # Unary decoding preserves the token value as an ordinary sum.
            # Only one token remains, so this is a constant-size terminal.
            for threshold in range(1,maximum+1):
                bit=0
                for state in range(threshold,maximum+1):
                    bit=c.OR(bit,decode_state(c,pairs[0],encoding,state))
                current.append(bit)
        carries=[]
        while len(current)>=3:
            a,b,d=current[-3:];del current[-3:]
            if basis=='u2':
                low,carry=full_adder(c,a,b,d)
            else:
                from store import best_circuit
                low,carry=c.compose(best_circuit('sum','b2',3),[a,b,d])
            current.append(low);carries.append(carry)
        if len(current)==2:
            if basis=='u2':
                low,carry=half_adder(c,*current)
            else:
                low,carry=c.XOR(*current),c.AND(*current)
            current=[low];carries.append(carry)
        outputs.append(current[0] if current else 0)
        pairs=next_pairs;singles=carries;encoding=target
    assert not pairs
    # Any remaining ordinary carry is identically zero, since preservation
    # of the nonnegative weighted sum bounds it by n<2^bit_length(n).
    c.outputs=outputs
    return c.cleanup()


def search_task(task,folder):
    encoding=task['encoding'];basis=task['basis']
    preparation=deser(task['preparation'])
    maximum=max(s for s in encoding if s!=9)
    assert preparation.n==maximum and check_rows(preparation,preparation_rows(encoding))
    assert basis!='u2' or preparation.is_aig()
    rows=list(macro_rows(encoding))
    status,c0=synth(6,3,[(xs+(0,),ys) for xs,ys in rows],task['gates'],basis,
                    timeout=task['budget'],first_gate_pair=task.get('first_gate_pair'),
                    ordered_outputs=task.get('ordered_outputs',()))
    result={'status':status}
    if status!=SAT:return result
    macro=XAIG(5);macro.outputs=macro.compose(c0,macro.inputs()+[0]);macro=macro.cleanup()
    assert check_rows(macro,rows) and (basis!='u2' or macro.is_aig())
    ratio=Fraction(preparation.size()+macro.size(),maximum)
    baseline=Fraction(9,2) if basis=='b2' else Fraction(7)
    result.update(size=macro.size(),preparation_size=preparation.size(),ratio=str(ratio),
                  circuit=ser(macro),uniform_bound_beaten=ratio<baseline)
    if all(l>1 for l in macro.outputs):
        write_bench(macro,str(folder/'macro.bench'))
    if ratio<baseline:
        from spec import spec
        from store import save,best_size
        from verify import check_bdd
        found=folder.parent.parent/'found'/folder.name;found.mkdir(parents=True,exist_ok=True)
        for n in list(range(2,17))+[31,32,63,64,127]:
            c=build_sum(n,encoding,preparation,macro,basis)
            assert check_bdd(c,spec('sum',n))[0],n
            assert basis!='u2' or c.is_aig()
            write_bench(c,str(found/('sum_%s_n%d_size%d.bench' % (basis,n,c.size()))))
            if n<=63 and c.size()<best_size('sum',basis,n):
                save(c,'sum',basis,n,'encoded pair double adder; fully checked uniform family')
        (found/'certificate.json').write_text(json.dumps({'task':task,'result':result,
          'uniform_proof':'For token maximum q, prepare floor(n/q) encoded count tokens. Each macro consumes '
          'two pair tokens and creates one at the next weight, preserving one ordinary '
          'running parity. A last pair at each column is decoded in O(1) gates. '
          'Keep at most q ordinary carry bits per column and handle terminal unary decodings '
          'with full/half adders. There are at most floor(n/q) macros and O(log n) terminals. '
          'Thus SUM_n <=(preparation_cost+macro_cost)*n/q+O(log n). '
          'All input codes and allowed carry codes were exhaustively checked.'},indent=2)+'\n')
    return result
