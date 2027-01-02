"""Checkpointed research on uniform circuit upper bounds, with a hard deadline.

Counters use three wires and arbitrary encodings of min(weight, cap), with
optional redundant codes. Every found transition is exhaustively checked.
Arithmetic macros and full SUM circuits are optimized separately. A found
small circuit is not called a uniform improvement until its amortized cost
beats the stated baseline. No git operations are performed.
"""

import argparse
from datetime import datetime
from fractions import Fraction
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import random
import signal
import subprocess
import sys
import time
import traceback

from chain import deser, ser
from exact import SAT, UNKNOWN, check_rows, synth
from store import REPO, best_circuit, best_size, save
from xaig import XAIG, read_bench, write_bench

ROOT = Path(REPO) / 'work/uniform_research'
SCRIPT = Path(__file__).resolve()
PYTHON = Path(REPO) / '.venv/bin/python'


def atomic(path, value):
    path = Path(path)
    tmp = path.with_suffix('.%d.tmp' % os.getpid())
    tmp.write_text(json.dumps(value, indent=2) + '\n')
    tmp.replace(path)


def bits(code):
    return tuple((code >> j) & 1 for j in range(3))


TRANSFORMS = []
for perm in itertools.permutations(range(3)):
    for mask in range(8):
        TRANSFORMS.append(tuple(sum(((code >> perm[i]) & 1) << i for i in range(3)) ^ mask
                                for code in range(8)))


def canonical(encoding):
    """Only input/output complements and permutations are quotiented out."""
    best = None
    for transform in TRANSFORMS:
        row = [9] * 8
        for old, new in enumerate(transform):
            row[new] = encoding[old]
        row = tuple(row)
        if best is None or row < best:
            best = row
    return best


def encoding_score(e, cap):
    representatives = [next(i for i, s in enumerate(e) if s == j) for j in range(cap+1)]
    return (sum((a ^ b).bit_count() for a, b in zip(representatives, representatives[1:])), e)


def encodings(cap, redundant=80):
    result = set()
    for codes in itertools.permutations(range(8), cap+1):
        e = [9] * 8
        for state, code in enumerate(codes):
            e[code] = state
        result.add(canonical(e))
    singles = sorted(result, key=lambda e: encoding_score(e, cap))
    rng = random.Random(1729 + cap)
    extras = set()
    while len(extras) < redundant:
        base = list(rng.choice(singles))
        for code, state in enumerate(base):
            if state == 9:
                base[code] = rng.choice(list(range(cap+1)) + [9])
        e = canonical(base)
        if e not in result:
            extras.add(e)
    return singles, sorted(extras, key=lambda e: encoding_score(e, cap))


def transition_rows(cap, k, source, target, modulus=None):
    assert modulus is None or cap == modulus-1
    for code, state in enumerate(source):
        if state > cap:
            continue
        for xs in itertools.product((0, 1), repeat=k):
            new = ((state + sum(xs)) % modulus if modulus else
                   min(cap, state + sum(xs)))
            allowed = frozenset(bits(code2) for code2, value in enumerate(target) if value == new)
            assert allowed
            yield bits(code) + xs, allowed


def encoding_id(e):
    return ''.join('-' if x == 9 else str(x) for x in e)


def task_id(task):
    return hashlib.sha256(json.dumps(task, sort_keys=True).encode()).hexdigest()[:20]


def singleton_partitions(total, parts, limit=None):
    """Input/output symmetries leave only these singleton-routing cases."""
    if parts == 0:
        if total == 0:
            yield ()
        return
    limit = min(total, total if limit is None else limit)
    for first in range(limit,-1,-1):
        if total-first > first*(parts-1):
            continue
        for rest in singleton_partitions(total-first,parts-1,first):
            yield (first,)+rest


def baseline(cap, basis, modulus=None):
    if modulus == 3:
        return Fraction(3) if basis == 'b2' else Fraction(11,2)
    if modulus == 4:
        return Fraction(5,2) if basis == 'b2' else Fraction(5)
    return Fraction(3) if cap == 3 else Fraction(7, 2) if basis == 'b2' else Fraction(4)


def initial_tasks():
    tasks = []
    for pairs, budget, priority in ((2, 30, 120), (3, 120, 160), (4, 300, 420)):
        for basis in ('b2', 'u2'):
            tasks.append({'kind': 'pair_front', 'pairs': pairs, 'basis': basis,
                          'gates': 3*pairs-2, 'budget': budget, 'priority': priority,
                          'attempt': 0})
    for mode,b,k,budget in [('permuted',2,4,30),('permuted',3,6,120),
                            ('saturated',2,4,30),('saturated',2,5,120),
                            ('saturated',3,6,120),('saturated',3,7,210)]:
        for basis in ('b2','u2'):
            tasks.append({'kind':'pair_front','mode':mode,'pairs':b,'inputs':k,
                          'basis':basis,'gates':3*(k-b)-2,'budget':budget,
                          'priority':140+(k>5)*30,'attempt':0})
    for cap in (3, 4):
        singles, extras = encodings(cap)
        overflow_aliases = sorted({canonical(tuple(cap if s == 9 else s for s in e))
                                   for e in singles})
        for e in overflow_aliases:
            for basis in ('b2', 'u2'):
                alpha = baseline(cap, basis)
                for k, budget, priority in ((1, 15, 220), (2, 30, 270), (3, 60, 350)):
                    tasks.append({'kind': 'counter', 'cap': cap, 'basis': basis, 'k': k,
                                  'source': e, 'target': e, 'gates': math.ceil(alpha*k)-1,
                                  'budget': budget, 'priority': priority, 'attempt': 0})
        for i, e in enumerate(singles + extras):
            group = 0 if i < min(40, len(singles)) else 1 if i < len(singles) else 2
            for basis in ('b2', 'u2'):
                alpha = baseline(cap, basis)
                for k, budget in ((1, 15), (2, 30), (3, 60)):
                    tasks.append({'kind': 'counter', 'cap': cap, 'basis': basis, 'k': k,
                                  'source': e, 'target': e, 'gates': math.ceil(alpha*k)-1,
                                  'budget': budget, 'priority': 100+80*k+250*group,
                                  'attempt': 0})
        # A cycle can be cheaper than every fixed-encoding loop. Initially
        # probe pairs of nearby code assignments, including asymmetric edges.
        for i, e in enumerate(singles[:32]):
            neighbors = sorted((f for f in singles if f != e),
                               key=lambda f: sum(a != b for a, b in zip(e, f)))[:3]
            for f in neighbors:
                for basis in ('b2', 'u2'):
                    for k in (1, 2):
                        alpha = baseline(cap, basis)
                        tasks.append({'kind': 'counter', 'cap': cap, 'basis': basis, 'k': k,
                                      'source': e, 'target': f, 'gates': math.ceil(alpha*k)+1,
                                      'budget': 25, 'priority': 280+170*(i//8)+20*(k-1),
                                      'attempt': 0})
    tasks += optimizer_tasks(0)
    return tasks


def optimizer_tasks(round_number):
    result = []
    for basis in ('b2', 'u2'):
        for n in (7, 8, 9, 11, 15, 23, 31, 47, 55, 63):
            for kind in ('sum_opt', 'clip_opt'):
                for method in ('eslim', 'abc'):
                    result.append({'kind': kind, 'basis': basis, 'n': n, 'method': method,
                                   'seed': 1729 + 104729*round_number + 97*n + (kind == 'clip_opt'),
                                   'budget': 45 if method == 'eslim' else 25,
                                   'priority': 400 + (n > 15)*100 + 50*round_number,
                                   'attempt': round_number})
    return result


def decode(c, wires, encoding, states):
    out = 0
    for code, state in enumerate(encoding):
        if state not in states:
            continue
        term = 1
        for i, wire in enumerate(wires):
            term = c.AND(term, wire ^ (1 - ((code >> i) & 1)))
        out = c.OR(out, term)
    return out


def build_counter_cycle(edges, n, function):
    """All edges contain verified source/target encodings and transition XAIGs."""
    assert edges
    for i, edge in enumerate(edges):
        assert edge['target'] == edges[(i+1) % len(edges)]['source']
        assert all(edge.get(key)==edges[0].get(key) for key in ('cap','basis','modulus'))
    start = edges[0]['source']
    cap = edges[0]['cap']
    zero_code = next(i for i, state in enumerate(start) if state == 0)
    c, pos = XAIG(n), 0
    wires = list(bits(zero_code))  # 0 and 1 are the constant literals.
    period = sum(e['k'] for e in edges)
    for _ in range((n + period - 1)//period):
        for edge in edges:
            xs = [c.input(i+1) if i < n else 0 for i in range(pos, pos + edge['k'])]
            wires = c.compose(deser(edge['circuit']), wires + xs)
            pos += edge['k']
    if function.startswith('mod'):
        assert edges[0].get('modulus') == int(function[3:])
        states = {0}
    else:
        assert not edges[0].get('modulus')
        state = int(function.removeprefix('exact').removeprefix('threshold'))
        states = {state} if function.startswith('exact') else set(range(state, cap+1))
    c.outputs = [decode(c, wires, start, states)]
    return c.cleanup()


def verify_counter_result(result):
    c = deser(result['circuit'])
    assert c.n == 3 + result['k'] and c.size() == result['size'] and c.topo_ok()
    assert result['basis'] != 'u2' or c.is_aig()
    assert check_rows(c, list(transition_rows(result['cap'], result['k'],
                                             result['source'], result['target'],result.get('modulus'))))


def pair_front_rows(pairs, mode='fixed', inputs=None, partition=None):
    """Exact ORs, redistributed ORs, or a more general capped-count relation."""
    n = inputs or 2*pairs
    for xs in itertools.product((0, 1), repeat=n):
        if mode in ('fixed','permuted'):
            assert n == 2*pairs
            us = tuple(xs[2*i] | xs[2*i+1] for i in range(pairs))
            flag = int(any(xs[2*i] & xs[2*i+1] for i in range(pairs)))
            if mode == 'fixed':
                allowed = us+(flag,)
            else:
                allowed = frozenset(v+(flag,) for v in itertools.product((0,1),repeat=pairs)
                                    if sum(v)==sum(us))
        elif mode == 'saturated':
            weight = sum(xs)
            def valid(u,a):
                if weight==0:return u==0 and a==0
                if weight==1:return u==1 and a==0
                if weight==2:return (u,a) in ((2,0),(1,1))
                return (u>=3 and a==0) or (u>=2 and a==1)
            allowed = frozenset(v+(a,) for v in itertools.product((0,1),repeat=pairs)
                                for a in (0,1) if valid(sum(v),a))
            if partition is not None and weight == 1:
                assert len(partition)==pairs and sum(partition)==n
                index=xs.index(1)
                for output,count in enumerate(partition):
                    if index<count:
                        allowed=frozenset([tuple(int(i==output) for i in range(pairs))+(0,)])
                        break
                    index-=count
        else:
            raise ValueError(mode)
        yield xs, allowed


def build_pair_front_family(macro, n, function):
    """Batch level flags: slope (t+1)/(k-B), logarithmic coefficient 1/log2(k/B)."""
    from uniform_bounds import joint_low, or_all
    from uniform_collision import auxiliary
    k,b = macro.n,len(macro.outputs)-1
    assert k>b>=2
    c = XAIG(n)
    xs=c.inputs();levels=[]
    while len(xs)>=k:
        us, flags = [], []
        full=len(xs)//k*k
        for i in range(0, full, k):
            block = xs[i:i+k]
            ys = c.compose(macro, block)
            us.extend(ys[:-1])
            flags.append(ys[-1])
        # A leftover input is a valid singleton group with flag zero.  By
        # passing it through, each level has exactly the amortized cost,
        # rather than paying a rounding penalty for a padded full macro.
        us.extend(xs[full:])
        levels.append(or_all(c,flags))
        xs=us
    ts=joint_low(c,xs,3)
    # The nested predicates ts[3]<=ts[2] encode a saturated count 0,1,2.
    # Appending both as flags gives precisely that state to the auxiliary.
    q,r=auxiliary(c,levels+[ts[2],ts[3]])
    c.outputs = [r if function == 'threshold3' else c.AND(q, r ^ 1)]
    return c.cleanup()


def front_improvement(k,b,size):
    """Use exact integer comparisons for linear and critical-log gains."""
    assert k>b>=2 and size>=0
    ratio=Fraction(size+1,k-b)
    linear=ratio<3
    logarithmic=ratio==3 and k>2*b
    return dict(ratio=str(ratio),linear_bound_beaten=linear,
                logarithmic_bound_beaten=logarithmic,
                uniform_bound_beaten=linear or logarithmic,
                improvement_kind='linear' if linear else 'logarithmic' if logarithmic else 'none',
                logarithmic_coefficient='1/log2(%d/%d)'%(k,b),
                logarithmic_remainder='O(sqrt(log n))')


def build_clipped_family(macro, n, function):
    """Macro outputs parity, second bit, and [weight>=4]."""
    from uniform_bounds import joint12, or_all
    c, pos, parity, twos, highs = XAIG(n), 0, 0, [], []
    consumed = macro.n-1
    assert consumed >= 1 and len(macro.outputs) == 3
    while pos < n:
        xs = [c.input(i+1) if i < n else 0 for i in range(pos, pos+consumed)]
        parity, two, high = c.compose(macro, [parity]+xs)
        twos.append(two)
        highs.append(high)
        pos += consumed
    q, r = joint12(c, twos)
    h = or_all(c, highs)
    if function == 'threshold4':
        out = c.OR(r, h)
    elif function == 'exact3':
        out = c.AND(parity, c.AND(q, c.AND(r ^ 1, h ^ 1)))
    else:
        raise ValueError(function)
    c.outputs = [out]
    return c.cleanup()


def build_sum_family(macro, n, basis):
    """Use a fixed SUM macro until each weight column has bounded height."""
    c = XAIG(n)
    k, m = macro.n, macro.n.bit_length()
    assert len(macro.outputs) == m and k > m
    columns = {0: c.inputs()}
    while True:
        level = next((i for i in sorted(columns) if len(columns[i]) >= k), None)
        if level is None:
            break
        xs = [columns[level].pop() for _ in range(k)]
        ys = c.compose(macro, xs)
        for j, y in enumerate(ys):
            columns.setdefault(level+j, []).append(y)
    fa, ha = best_circuit('sum', basis, 3), best_circuit('sum', basis, 2)
    for level in range(n.bit_length()):
        col = columns.setdefault(level, [])
        while len(col) > 1:
            block = fa if len(col) >= 3 else ha
            xs = [col.pop() for _ in range(block.n)]
            p, q = c.compose(block, xs)
            col.append(p)
            columns.setdefault(level+1, []).append(q)
    c.outputs = [columns[i][0] if columns[i] else 0 for i in range(n.bit_length())]
    return c.cleanup()


def certify_arithmetic_family(task, result, folder):
    from spec import spec
    from verify import check_bdd
    macro = deser(result['circuit'])
    found = folder.parent.parent / 'found' / folder.name
    found.mkdir(parents=True, exist_ok=True)
    functions = ('sum',) if task['kind'] == 'sum_opt' else ('exact3', 'threshold4')
    for function in functions:
        for n in (7, 8, 15, 16, 31, 32, 63, 64, 127):
            c = (build_sum_family(macro, n, task['basis']) if function == 'sum'
                 else build_clipped_family(macro, n, function))
            assert task['basis'] != 'u2' or c.is_aig()
            tables = spec(function, n)
            assert len(c.outputs) == len(tables)
            ok, msg = check_bdd(c, tables)
            assert ok, (function, n, msg)
            write_bench(c, str(found / ('%s_%s_n%d_size%d.bench' %
                                      (function, task['basis'], n, c.size()))))
    proof = ('Apply the SUM macro to any column of at least k equal-weight bits. '
             'Each application reduces the number of live bits by k-m. At termination '
             'only O(log n) bits remain; finish with full/half adders. Cost '
             '<= (t/(k-m))*n+O(log n).' if task['kind'] == 'sum_opt' else
             'Chain the macro with a running parity, consuming k-1 new inputs per step. '
             'Any high flag certifies total weight>=4. When all high flags are zero, '
             'weight=final_parity+2*sum(second_bits). Compute OR and THR2 of these bits '
             'jointly in 2r+O(sqrt(r)) gates and OR the high flags. Thus EXACT3 and '
             'THR4 cost <= ((t+3)/(k-1))*n+O(sqrt(n)); zero padding covers every n.')
    atomic(found/'certificate.json', {'task': task, 'result': result, 'uniform_proof': proof})


def clipped_tables(n, relaxed=False):
    return [[v%2 if not relaxed or v<4 else None for v in range(n+1)],
            [(v//2)%2 if not relaxed or v<4 else None for v in range(n+1)],
            [int(v>=4) for v in range(n+1)]]


def verify_clipped_macro(c, relaxed=False):
    """Exhaustive BDD check, including the permitted overflow don't-cares."""
    from verify import check_bdd
    assert len(c.outputs)==3
    checked=XAIG(c.n)
    p,q,h=checked.compose(c,checked.inputs())
    checked.outputs=[checked.AND(p,h^1),checked.AND(q,h^1),h] if relaxed else [p,q,h]
    tables=clipped_tables(c.n,relaxed)
    tables=[[0 if value is None else value for value in table] for table in tables]
    ok,msg=check_bdd(checked,tables)
    assert ok,msg


def optimize_task(task, folder):
    import tools
    from spec import spec
    from verify import check_bdd
    n, basis = task['n'], task['basis']
    c = best_circuit('sum', basis, n)
    before = c.size()
    if task['kind'] == 'clip_opt':
        high = 0
        for out in c.outputs[2:]:
            high = c.OR(high, out)
        c.outputs = c.outputs[:2] + [high]
        c.output_names = ['parity','second','high']
        c = c.cleanup()
    if task['method'] == 'sat':
        tables = (spec('sum', n) if task['kind'] == 'sum_opt' else
                  clipped_tables(n,task.get('relaxed',False)))
        rows = [(xs+(0,), tuple(table[sum(xs)] for table in tables))
                for xs in itertools.product((0,1), repeat=n)]
        status, candidate0 = synth(n+1,len(tables),rows,task['gates'],basis,
                                   timeout=task['budget'],first_gate_pair=task.get('first_gate_pair'))
        if status != SAT:
            return {'status':status}
        candidate = XAIG(n)
        candidate.outputs = candidate.compose(candidate0,candidate.inputs()+[0])
    elif task['method'] == 'eslim':
        candidate = tools.eslim(c, basis, T=task['budget'], seed=task['seed'],
                                timeout=2*task['budget']+20)
    elif basis == 'b2':
        candidate = tools.abc_b2(c, timeout=task['budget']+20)
    else:
        candidate = tools.abc_u2(c, script='deepfast', T=task['budget'],
                                 seed=task['seed'], timeout=task['budget']+30)
    if candidate is None:
        return {'status': 'tool_no_output'}
    candidate = candidate.cleanup()
    tables = (spec('sum', n) if task['kind'] == 'sum_opt' else
              clipped_tables(n,task.get('relaxed',False)))
    assert len(candidate.outputs) == len(tables)
    assert basis != 'u2' or candidate.is_aig()
    if task['kind']=='sum_opt':
        ok, msg = check_bdd(candidate, tables)
        assert ok, msg
    else:
        verify_clipped_macro(candidate,task.get('relaxed',False))
    size = candidate.size()
    write_bench(candidate, str(folder / 'candidate.bench'))
    if task['kind'] == 'sum_opt':
        ratio = Fraction(size, n-n.bit_length())
        alpha = Fraction(9, 2) if basis == 'b2' else Fraction(7)
        if size < before:
            save(candidate, 'sum', basis, n, 'uniform_research.py: verified SUM macro optimization')
    else:
        ratio = Fraction(size+3, n-1)
        alpha = Fraction(7, 2) if basis == 'b2' else Fraction(4)
    return {'status': 'verified', 'size': size, 'before': c.size(), 'ratio': str(ratio),
            'baseline': str(alpha), 'uniform_bound_beaten': ratio < alpha,
            'circuit': ser(candidate)}


def work(task, folder):
    from exact import SELECTION_ONEHOT
    token=SELECTION_ONEHOT.set(bool(task.get('selection_onehot',False)))
    try:
        return _work(task,folder)
    finally:
        SELECTION_ONEHOT.reset(token)


def _work(task, folder):
    try:
        try:
            os.nice(10)
        except OSError:
            pass  # Some desktop sandboxes prohibit even lowering priority.
        start = time.time()
        if task.get('batch_tokens'):
            from encoded_batch import search_task
            result=search_task(task,folder)
        elif task.get('low_counter'):
            from encoded_low_counter import search_task
            result=search_task(task,folder)
        elif task.get('decoder_search'):
            from uniform_decoder_search import search_task
            result=search_task(task,folder)
        elif task.get('wide_counter'):
            from encoded_wide_counter import search_task
            result=search_task(task,folder)
        elif task.get('wide_tokens'):
            from encoded_wide import search_task
            result=search_task(task,folder)
        elif task['kind'] == 'counter':
            rows = list(transition_rows(task['cap'], task['k'], task['source'], task['target'],task.get('modulus')))
            rows0 = [(xs + (0,), allowed) for xs, allowed in rows]
            status, c = synth(4+task['k'], 3, rows0, task['gates'], task['basis'],
                              timeout=task['budget'])
            result = {'status': status}
            if status == SAT:
                restricted = XAIG(3+task['k'])
                restricted.outputs = restricted.compose(c, restricted.inputs() + [0])
                restricted = restricted.cleanup()
                result.update({k: task[k] for k in ('cap', 'basis', 'k', 'source', 'target')})
                if task.get('modulus'):
                    result['modulus']=task['modulus']
                result.update(size=restricted.size(), circuit=ser(restricted))
                verify_counter_result(result)
                result['ratio'] = str(Fraction(restricted.size(), task['k']))
                result['uniform_bound_beaten'] = (task['source'] == task['target'] and
                    Fraction(restricted.size(), task['k']) < baseline(task['cap'], task['basis'],task.get('modulus')))
                if all(lit > 1 for lit in restricted.outputs):
                    write_bench(restricted, str(folder / 'transition.bench'))
                else:
                    result['bench_omitted'] = 'Constant output; serialized XAIG is in result.json.'
        elif task['kind']=='encoded_adder':
            from encoded_adders import search_task
            result=search_task(task,folder)
        elif task['kind']=='encoded_layer':
            if task.get('mixed_inputs'):
                from encoded_mixed import search_task
            else:
                from encoded_layers import search_task
            result=search_task(task,folder)
        elif task['kind'] == 'pair_front':
            b = task['pairs']
            k = task.get('inputs',2*b)
            rows = list(pair_front_rows(b,task.get('mode','fixed'),k,task.get('singleton_partition')))
            status, candidate = synth(k+1, b+1, [(xs+(0,), ys) for xs,ys in rows],
                                       task['gates'], task['basis'], task['budget'])
            result = {'status': status}
            if status == SAT:
                c = XAIG(k)
                c.outputs = c.compose(candidate, c.inputs()+[0])
                c = c.cleanup()
                assert check_rows(c, rows) and (task['basis'] != 'u2' or c.is_aig())
                if task.get('singleton_partition'):
                    assert check_rows(c,list(pair_front_rows(b,task.get('mode','fixed'),k)))
                result.update(size=c.size(),circuit=ser(c),**front_improvement(k,b,c.size()))
                if all(lit>1 for lit in c.outputs):
                    write_bench(c, str(folder/'pair_front.bench'))
                else:
                    result['bench_omitted']='Constant output; serialized XAIG is in result.json.'
                if result['uniform_bound_beaten']:
                    from spec import spec
                    from verify import check_bdd
                    found = folder.parent.parent/'found'/folder.name
                    found.mkdir(parents=True, exist_ok=True)
                    for function in ('exact2', 'threshold3'):
                        for n in (7, 8, 15, 16, 31, 32, 63, 64, 127):
                            family = build_pair_front_family(c, n, function)
                            assert check_bdd(family, spec(function,n))[0]
                            write_bench(family, str(found/('%s_n%d_size%d.bench' %
                                                         (function,n,family.size()))))
                    atomic(found/'certificate.json', {'result': result, 'task': task,
                        'uniform_proof': 'For each k-input group emit B ordinary bits of weight U '
                        'and a flag A. S=0 maps to (U,A)=(0,0); S=1 to (1,0); '
                        'S=2 to (2,0) or (1,1); S>=3 to U>=3,A=0 or U>=2,A=1. '
                        'This relation composes across groups using sum(U) and OR(A). '
                        'Pass leftover inputs through at every level and collect OR(A) as '
                        'one flag per level. Decode the constant-size base into nested '
                        'predicates T2,T3 and append both as flags. Joint OR/THR2 of this '
                        'flag list computes the original T2,T3. For L levels the front '
                        'cost is (t+1)*(n-n_base)/(k-B)-L, and the final auxiliary '
                        'cost is 2L+O(sqrt(L)). Since L<=log_{k/B}(n)+O(1), the '
                        'linear coefficient is (t+1)/(k-B), logarithmic coefficient '
                        '1/log2(k/B), remainder O(sqrt(log n)). At linear coefficient3, '
                        'k>2B improves the already proved logarithmic coefficient1.',
                        'uniform_proof_source':'util/research_fronts.md',
                        'literature_novelty_established':False})
        else:
            result = optimize_task(task, folder)
            if result.get('uniform_bound_beaten'):
                certify_arithmetic_family(task, result, folder)
        result.update(seconds=time.time()-start, task=task)
    except Exception:
        result = {'status': 'error', 'traceback': traceback.format_exc(), 'task': task}
    result['script_sha256'] = hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
    if task.get('selection_onehot'):
        result['synthesis_encoder_sha256']=hashlib.sha256(SCRIPT.with_name('exact.py').read_bytes()).hexdigest()
    atomic(folder / 'result.json', result)
    if (task['kind'] in ('encoded_adder','encoded_layer') and
        result['status'] in (SAT,'mixed_verified')):
        # A mixed positive need not improve its one-column construction:
        # it can still participate in a better stationary type flow.
        try:
            from encoded_flow import analyze as analyze_flow
            report=analyze_flow(folder.parent.parent)
            atomic(folder/'flow_analysis.json',report)
        except Exception:
            (folder/'flow-analysis-errors.log').write_text(traceback.format_exc())


def analyze_cycles(run):
    from consequences import cycle_certificate
    from spec import spec
    from verify import check_bdd
    groups = {}
    for path in (run / 'jobs').glob('*/result.json'):
        result = json.loads(path.read_text())
        if result.get('status') != SAT or 'source' not in result:
            continue
        key = (result['cap'], result['basis'],result.get('modulus'))
        graph, witnesses = groups.setdefault(key, ({}, {}))
        name = 'MID%d_%s_%s' % (result['k'], encoding_id(result['source']), encoding_id(result['target']))
        if name not in graph or result['size'] < graph[name]['size']:
            graph[name] = {'size': result['size']}
            witnesses[name] = result
    certificates = []
    for (cap, basis, modulus), (graph, witnesses) in groups.items():
        try:
            cert = cycle_certificate(graph)
        except AssertionError:  # no directed cycle in a partially searched graph
            continue
        cert.update(cap=cap, basis=basis, modulus=modulus,baseline=str(baseline(cap, basis,modulus)))
        cert['uniform_bound_beaten'] = Fraction(cert['ratio']) < baseline(cap, basis,modulus)
        if cert['uniform_bound_beaten']:
            edges = [witnesses[key] for key in cert['cycle']]
            for edge in edges:
                verify_counter_result(edge)
            label=('mod%d' % modulus) if modulus else ('cap%d' % cap)
            target = run / 'found' / ('%s_%s_%s' % (label, basis, cert['ratio'].replace('/', 'over')))
            target.mkdir(parents=True, exist_ok=True)
            functions=(('mod%d' % modulus,) if modulus else
                       ('exact2','threshold3') if cap==3 else ('exact3','threshold4'))
            for function in functions:
                for n in (7, 8, 13, 16, 31, 32, 63, 64, 127):
                    c = build_counter_cycle(edges, n, function)
                    assert c.n == n and len(c.outputs) == 1
                    ok, msg = check_bdd(c, spec(function, n))
                    assert ok, (function, n, msg)
                    write_bench(c, str(target / ('%s_%s_n%d_size%d.bench' % (function, basis, n, c.size()))))
            atomic(target / 'certificate.json', {'cycle_certificate': cert, 'edges': edges,
                'uniform_proof': 'Start at a constant encoding of zero. Repeat the verified cycle '
                'ceil(n/period) times with zero padding, then decode the final counter state. '
                'Cost <= cycle_cost*ceil(n/period) + 23; every transition relation was exhausted.'})
        certificates.append(cert)
    atomic(run / 'cycles.json', certificates)
    from encoded_layers import analyze
    analyze(run)


def stop_process(proc):
    if proc.poll() is not None:
        return
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()
    except ProcessLookupError:
        pass


def receive_tasks(run,queue):
    """The only concurrent admission API; writers never edit queue.json."""
    inbox=run/'inbox'
    inbox.mkdir(exist_ok=True)
    known={j['id'] for j in queue}
    for path in sorted(inbox.glob('*.json')):
        try:
            tasks=json.loads(path.read_text())
            assert isinstance(tasks,list)
            for task in tasks:
                assert task['kind'] in ('counter','pair_front','sum_opt','clip_opt','encoded_adder','encoded_layer')
                assert task['budget']>0 and isinstance(task['priority'],int)
            for task in tasks:
                ident=task_id(task)
                if ident not in known:
                    queue.append({'id':ident,'task':task,'status':'pending'})
                    known.add(ident)
            # Save before acknowledging, so a crash cannot lose admitted tasks.
            atomic(run/'queue.json',queue)
            path.replace(path.with_suffix('.done'))
        except Exception:
            with (run/'inbox-errors.log').open('a') as log:
                log.write(str(path)+'\n'+traceback.format_exc())
            path.replace(path.with_suffix('.rejected'))


def controller_poll_delay(tasks):
    """Avoid a three-second dispatch floor for millisecond cap2 probes.

    This changes polling only; worker count, SAT budgets, process wall
    limits and the fixed deadline remain controlled by their usual fields.
    """
    return (0.25 if tasks and all(t.get('low_counter') and t['k']<=2
                                 and t['budget']<=20 for t in tasks) else 3)


def controller(run):
    import fcntl
    lock = (run / 'controller.lock').open('w')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    config = json.loads((run / 'config.json').read_text())
    if config.get('keepawake') and Path('/usr/bin/caffeinate').exists():
        try:
            with (run/'keepawake.log').open('a') as log:
                awake=subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())],
                    stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            atomic(run/'runtime.json',{'controller_pid':os.getpid(),'keepawake_pid':awake.pid})
        except OSError:
            pass
    deadline = datetime.fromisoformat(config['until']).timestamp()
    queue_path = run / 'queue.json'
    queue = json.loads(queue_path.read_text())
    for entry in queue:
        if entry['status'] == 'running':
            path = run / 'jobs' / entry['id'] / 'result.json'
            entry['status'] = 'done' if path.exists() else 'pending'
    active, stopping, last_analysis, next_round = {}, False, 0, 1
    def request_stop(*_):
        nonlocal stopping
        stopping = True
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    try:
        while time.time() < deadline and not stopping:
            if (run / 'STOP').exists():
                stopping = True
                break
            receive_tasks(run,queue)
            for ident, (proc, started, wall, log) in list(active.items()):
                entry = next(j for j in queue if j['id'] == ident)
                if proc.poll() is None and time.time()-started < wall:
                    continue
                if proc.poll() is None:
                    stop_process(proc)
                    atomic(run / 'jobs' / ident / 'result.json',
                           {'status': 'wall_timeout', 'task': entry['task']})
                log.close()
                path = run / 'jobs' / ident / 'result.json'
                if not path.exists():
                    atomic(path, {'status': 'worker_exited', 'exit_code': proc.returncode,
                                  'task': entry['task']})
                result = json.loads(path.read_text())
                entry.update(status='done', result=result['status'], finished=time.time())
                del active[ident]
                if (result['status'] == SAT and
                    entry['task']['kind'] in ('counter','encoded_adder','encoded_layer') and
                    entry['task'].get('method','sat')=='sat' and result['size'] > 0):
                    improve = dict(entry['task'])
                    improve.update(gates=result['size']-1, budget=min(120, improve['budget']*2),
                                   priority=improve['priority']-20, attempt=0)
                    iid = task_id(improve)
                    if not any(j['id'] == iid for j in queue):
                        queue.append({'id': iid, 'task': improve, 'status': 'pending'})
                if result['status'] in (UNKNOWN, 'wall_timeout') and entry['task'].get('attempt', 0) < 2:
                    retry = dict(entry['task'])
                    retry.update(attempt=retry['attempt']+1, budget=min(600, retry['budget']*4),
                                 priority=retry['priority']+1200)
                    queue.append({'id': task_id(retry), 'task': retry, 'status': 'pending'})
            pending = sorted((j for j in queue if j['status'] == 'pending'),
                             key=lambda j: (j['task']['priority'], j['id']))
            if not pending and not active:
                queue.extend({'id': task_id(t), 'task': t, 'status': 'pending'}
                             for t in optimizer_tasks(next_round))
                next_round += 1
                continue
            for entry in pending[:max(0, config['jobs']-len(active))]:
                if deadline-time.time() < 5:
                    break
                task, ident = entry['task'], entry['id']
                folder = run / 'jobs' / ident
                folder.mkdir(parents=True, exist_ok=True)
                atomic(folder / 'task.json', task)
                log = (folder / 'worker.log').open('a')
                proc = subprocess.Popen([str(PYTHON), str(SCRIPT), 'worker', str(folder)],
                    cwd=REPO, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
                wall = min(deadline-time.time(), max(60, 3*task['budget']+30))
                active[ident] = proc, time.time(), wall, log
                entry.update(status='running', pid=proc.pid, started=time.time())
            atomic(queue_path, queue)
            if time.time()-last_analysis > 90:
                try:
                    analyze_cycles(run)
                except Exception:
                    (run / 'analysis-errors.log').open('a').write(traceback.format_exc())
                last_analysis = time.time()
            counts = {status: sum(j['status'] == status for j in queue)
                      for status in ('pending', 'running', 'done')}
            atomic(run / 'status.json', {'pid': os.getpid(), 'running': True, 'until': config['until'],
                'updated': datetime.now().astimezone().isoformat(), 'counts': counts,
                'active': [{'id': i, 'pid': p.pid, 'seconds': time.time()-s} for i,(p,s,_,_) in active.items()]})
            active_tasks=[entry['task'] for entry in queue if entry['id'] in active]
            time.sleep(controller_poll_delay(active_tasks))
    finally:
        for ident, (proc, _, _, log) in active.items():
            stop_process(proc)
            log.close()
            entry = next(j for j in queue if j['id'] == ident)
            entry.update(status='stopped_at_deadline' if not stopping else 'stopped')
        atomic(queue_path, queue)
        try:
            analyze_cycles(run)
        except Exception:
            (run / 'analysis-errors.log').open('a').write(traceback.format_exc())
        atomic(run / 'status.json', {'pid': os.getpid(), 'running': False,
            'until': config['until'], 'stopped': datetime.now().astimezone().isoformat(),
            'reason': 'requested_stop' if stopping else 'deadline',
            'completed': sum(j['status'] == 'done' for j in queue), 'total': len(queue)})
        lock.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('start')
    p.add_argument('--until', required=True)
    p.add_argument('--jobs', type=int, default=3)
    p.add_argument('--run', type=Path)
    p = sub.add_parser('controller')
    p.add_argument('run', type=Path)
    p = sub.add_parser('worker')
    p.add_argument('folder', type=Path)
    p = sub.add_parser('status')
    p.add_argument('--run', type=Path)
    p = sub.add_parser('stop')
    p.add_argument('--run', type=Path)
    p = sub.add_parser('resume')
    p.add_argument('--run', type=Path)
    p.add_argument('--retry-errors', action='store_true')
    p = sub.add_parser('enqueue')
    p.add_argument('--run',type=Path)
    p.add_argument('--tasks',type=Path,required=True)
    args = parser.parse_args()
    if args.command == 'worker':
        work(json.loads((args.folder / 'task.json').read_text()), args.folder)
    elif args.command == 'controller':
        controller(args.run)
    elif args.command in ('status', 'stop', 'resume','enqueue'):
        run = args.run or Path((ROOT / 'latest.txt').read_text().strip())
        if args.command=='enqueue':
            tasks=json.loads(args.tasks.read_text())
            assert isinstance(tasks,list)
            (run/'inbox').mkdir(exist_ok=True)
            atomic(run/'inbox'/('%d.json' % time.time_ns()),tasks)
            print('Submitted',len(tasks),'tasks through the controller inbox')
            return
        if args.command == 'resume':
            config = json.loads((run / 'config.json').read_text())
            status = json.loads((run / 'status.json').read_text())
            if status.get('running'):
                parser.error('stop the existing controller before resuming')
            if datetime.fromisoformat(config['until']).timestamp() <= time.time():
                parser.error('the original deadline has passed')
            queue = json.loads((run / 'queue.json').read_text())
            for entry in queue:
                if entry['status'] in ('stopped', 'running') or (args.retry_errors and entry.get('result') == 'error'):
                    entry['status'] = 'pending'
            atomic(run / 'queue.json', queue)
            config.setdefault('resumed', []).append({'time': datetime.now().astimezone().isoformat(),
                'script_sha256': hashlib.sha256(SCRIPT.read_bytes()).hexdigest()})
            config['keepawake']=True
            atomic(run / 'config.json', config)
            (run / 'STOP').unlink(missing_ok=True)
            log = (run / 'controller.log').open('a')
            proc = subprocess.Popen([str(PYTHON), str(SCRIPT), 'controller', str(run)],
                cwd=REPO, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            log.close()
            print('Resumed', run, 'PID', proc.pid, 'until', config['until'])
            return
        if args.command == 'stop':
            status = json.loads((run / 'status.json').read_text())
            if status.get('running'):
                (run / 'STOP').write_text('Cooperative stop requested.\n')
                print('Stop requested for', run)
            return
        print((run / 'status.json').read_text())
        if (run / 'cycles.json').exists():
            print((run / 'cycles.json').read_text())
    else:
        until = datetime.fromisoformat(args.until)
        if until.tzinfo is None or until.timestamp() <= time.time():
            parser.error('--until must be a future, timezone-aware timestamp')
        ROOT.mkdir(parents=True, exist_ok=True)
        run = args.run or ROOT / datetime.now().strftime('%Y%m%d_%H%M%S')
        run.mkdir(parents=True, exist_ok=False)
        (run / 'jobs').mkdir()
        (run / 'found').mkdir()
        tasks = initial_tasks()
        atomic(run / 'config.json', {'until': until.isoformat(), 'jobs': args.jobs,'keepawake':True,
                                     'created': datetime.now().astimezone().isoformat(),
                                     'script_sha256': hashlib.sha256(SCRIPT.read_bytes()).hexdigest()})
        atomic(run / 'queue.json', [{'id': task_id(t), 'task': t, 'status': 'pending'} for t in tasks])
        log = (run / 'controller.log').open('a')
        proc = subprocess.Popen([str(PYTHON), str(SCRIPT), 'controller', str(run)],
            cwd=REPO, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        log.close()
        (ROOT / 'latest.txt').write_text(str(run) + '\n')
        print(json.dumps({'run': str(run), 'pid': proc.pid, 'tasks': len(tasks),
                          'until': until.isoformat()}, indent=2))


if __name__ == '__main__':
    main()
