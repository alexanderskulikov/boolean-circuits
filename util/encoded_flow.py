"""Rational stationary flows of verified arithmetic macros.

Numerical discounted policy iteration proposes a policy only. Closed-class
stationary distributions, type balance and the resulting coefficient are
then checked with exact Fractions. No numerical optimality claim is made.
"""

import argparse
from fractions import Fraction
import itertools
import json
from math import ceil,lcm
from pathlib import Path

import numpy as np

from chain import ser,deser
from encoded_adders import code_bits,decode_state,preparation_rows
from encoded_layers import checked_graphs
from encoded_mixed import mixed_fallback,mixed_rows
from exact import check_rows
from partial_sum import full_adder,half_adder
from xaig import XAIG,write_bench


def solve_exact(matrix,rhs):
    n=len(rhs);a=[[Fraction(x) for x in row]+[Fraction(y)] for row,y in zip(matrix,rhs)]
    for j in range(n):
        pivot=next(i for i in range(j,n) if a[i][j])
        a[j],a[pivot]=a[pivot],a[j];v=a[j][j];a[j]=[x/v for x in a[j]]
        for i in range(n):
            if i==j:continue
            v=a[i][j]
            if v:a[i]=[x-v*y for x,y in zip(a[i],a[j])]
    return [row[-1] for row in a]


def components(graph):
    """Strong components; state sets here have at most nine elements."""
    reach={s:{s} for s in graph}
    for s,targets in graph.items():reach[s].update(targets)
    for k in graph:
        for s in graph:
            if k in reach[s]:reach[s].update(reach[k])
    pending=set(graph);out=[]
    while pending:
        s=min(pending);part={t for t in pending if t in reach[s] and s in reach[t]}
        pending-=part;out.append(part)
    return out


def propose_policy(preparation_costs,costs,beta=1-2**-16,max_iterations=256):
    states=sorted(preparation_costs);indices={s:i for i,s in enumerate(states)};n=len(states)
    actions={c:[key for key in costs if key[2]==c] for c in states}
    assert all(actions.values())
    initial=min(states,key=lambda s:preparation_costs[s])
    policy={s:((initial,initial,s) if (initial,initial,s) in costs else min(actions[s],key=costs.get)) for s in states}
    seen=set();converged=False
    for iteration in range(max_iterations):
        signature=tuple(policy[s] for s in states)
        if signature in seen:break
        seen.add(signature);transition=np.zeros((n,n));reward=np.zeros(n)
        for c,key in policy.items():
            a,b,_=key;i=indices[c]
            transition[i,indices[a]]+=0.5;transition[i,indices[b]]+=0.5
            reward[i]=costs[key]+preparation_costs[c]
        values=np.linalg.solve(np.eye(n)-beta*transition,reward)
        changed=False
        for c in states:
            def score(key):
                a,b,_=key
                return costs[key]+preparation_costs[c]+beta*(values[indices[a]]+values[indices[b]])/2
            chosen=min(actions[c],key=score)
            if score(chosen)<score(policy[c])-1e-7:policy[c]=chosen;changed=True
        if not changed:converged=True;break
    return policy,dict(zip(states,map(float,values))),dict(beta=beta,iterations=iteration+1,
        converged=converged,numerical_optimality_claim=False)


def exact_flows(preparation_costs,costs,policy,q):
    graph={c:set(key[:2]) for c,key in policy.items()};out=[]
    for part in components(graph):
        if any(not graph[s]<=part for s in part):continue
        states=sorted(part);n=len(states);matrix=[]
        for target in states[:-1]:
            matrix.append([Fraction(policy[c][:2].count(target),2)-int(c==target) for c in states])
        matrix.append([1]*n);p=solve_exact(matrix,[0]*(n-1)+[1])
        assert all(x>0 for x in p) and sum(p)==1
        rates={policy[c]:weight for c,weight in zip(states,p)}
        for s in preparation_costs:
            assert sum(weight*(key[:2].count(s)-2*int(key[2]==s)) for key,weight in rates.items())==0
        coefficient=sum(weight*(costs[key]+preparation_costs[key[2]]) for key,weight in rates.items())/q
        out.append((coefficient,rates))
    return sorted(out,key=lambda item:item[0])


def checked_macros(run,extra=None):
    graphs={}
    for group,(preps,edges) in checked_graphs(run).items():
        basis,q=group;macros={}
        for a,b in itertools.combinations_with_replacement(sorted(preps),2):
            for c in preps:
                macros[(a,b,c)]=edges[(a,c)] if a==b else mixed_fallback(a,b,c,basis)
        graphs[group]=(preps,macros)
    records=[]
    for path in (run/'jobs').glob('*/result.json'):
        d=json.loads(path.read_text());t=d.get('task',{})
        if d.get('status')=='mixed_verified':records.append((t,d))
    if extra is not None:records.append(extra)
    for t,d in records:
        basis=t['basis'];a,b,c=(tuple(t[k]) for k in ('source_encoding','other_source_encoding','target_encoding'))
        q=max(v for v in a if v!=9);preps,macros=graphs[(basis,q)];block=deser(d['circuit'])
        assert block.size()==d['size'] and check_rows(block,list(mixed_rows(a,b,c)))
        assert basis!='u2' or block.is_aig()
        if b<a:
            swapped=XAIG(5);z,a0,a1,b0,b1=swapped.inputs()
            swapped.outputs=swapped.compose(block,[z,b0,b1,a0,a1]);block=swapped.cleanup();a,b=b,a
        key=(a,b,c)
        if block.size()<macros[key].size():macros[key]=block
    return graphs


def make_certificate(basis,q,preps,macros,rates,metadata=None):
    used={s for key in rates for s in key}
    certificate=dict(basis=basis,maximum=q,preparations=[dict(encoding=s,circuit=ser(preps[s])) for s in sorted(used)],
        flows=[dict(a=a,b=b,target=c,rate=str(rate),circuit=ser(macros[(a,b,c)]))
               for (a,b,c),rate in sorted(rates.items())],proposal=metadata or {})
    validate(certificate)
    return certificate


def validate(certificate):
    basis=certificate['basis'];q=certificate['maximum'];preps={};flows=[];p={}
    assert basis in ('b2','u2') and q in (2,3)
    for item in certificate['preparations']:
        s=tuple(item['encoding']);c=deser(item['circuit'])
        assert s not in preps and len(s)==4 and set(s)-{9}==set(range(q+1))
        assert c.n==q and len(c.outputs)==2 and c.topo_ok()
        assert check_rows(c,preparation_rows(s))
        assert basis!='u2' or c.is_aig();preps[s]=c;p[s]=Fraction(0)
    for item in certificate['flows']:
        a,b,c=(tuple(item[k]) for k in ('a','b','target'));rate=Fraction(item['rate']);block=deser(item['circuit'])
        assert rate>0 and all(s in preps for s in (a,b,c))
        assert block.n==5 and len(block.outputs)==3 and block.topo_ok()
        assert check_rows(block,list(mixed_rows(a,b,c))) and (basis!='u2' or block.is_aig())
        flows.append((a,b,c,rate,block));p[c]+=rate
    assert sum(r for _,_,_,r,_ in flows)==1
    for s in preps:
        assert p[s]>0
        assert sum(rate*(int(a==s)+int(b==s)) for a,b,c,rate,_ in flows)==2*p[s]
    d=lcm(*(rate.denominator for _,_,_,rate,_ in flows))
    coefficient=sum(rate*(block.size()+preps[c].size()) for a,b,c,rate,block in flows)/q
    return preps,flows,p,d,coefficient


def build_sum(n,certificate,force_flow=False):
    assert n>=1
    preps,flows,p,d,_=validate(certificate);q=certificate['maximum'];basis=certificate['basis']
    if n<=2*q*d and not force_flow:
        if basis=='b2':
            from mdfa_bounds import build_sum as ordinary_sum
            return ordinary_sum(n)
        from partial_sum import high_sum
        c=XAIG(n);c.outputs=high_sum(c,c.inputs(),0);return c.cleanup()
    c=XAIG(n);total=ceil(Fraction(n,2*q*d))*2*d;xs=c.inputs()+[0]*(q*total-n)
    # Lay out the token forest backwards. Adjacent children then refer to
    # adjacent input intervals. Grouping all leaves by encoding instead
    # produces crossing subtrees and can make exact BDD checks enormous.
    sizes=[total]
    while len(sizes)<=n.bit_length() and (sizes[-1]>2*d or (force_flow and len(sizes)==1)):
        sizes.append(ceil(Fraction(sizes[-1],2*d))*d)
    types=[s for s in preps for _ in range(int(sizes[-1]*p[s]))]
    schedule=[]
    for before,after in reversed(list(zip(sizes,sizes[1:]))):
        remaining={s:[] for s in preps}
        for a,b,target,rate,block in flows:
            count=after*rate;assert count.denominator==1
            remaining[target].extend([(a,b,block)]*int(count))
        chosen=[remaining[s].pop() for s in types]
        assert all(not blocks for blocks in remaining.values())
        input_types=[s for a,b,_ in chosen for s in (a,b)]
        padding={s:int((2*after-before)*p[s]) for s in preps}
        slots=[True]*len(input_types)
        for i in range(len(input_types)-1,-1,-1):
            s=input_types[i]
            if padding[s]:slots[i]=False;padding[s]-=1
        assert not any(padding.values())
        types=[s for s,real in zip(input_types,slots) if real]
        schedule.append((chosen,slots))
    assert len(types)==total
    tokens=[c.compose(preps[s],xs[q*i:q*(i+1)]) for i,s in enumerate(types)]
    outputs=[];level=0
    for chosen,slots in reversed(schedule):
        iterator=iter(tokens);padded=[]
        for (a,b,_),real_a,real_b in zip(chosen,slots[::2],slots[1::2]):
            padded.append((next(iterator) if real_a else list(code_bits(a.index(0))),
                           next(iterator) if real_b else list(code_bits(b.index(0)))))
        assert next(iterator,None) is None
        following=[];single=0
        for (_,_,block),(aa,bb) in zip(chosen,padded):
            single,*token=c.compose(block,[single]+list(aa)+list(bb));following.append(token)
        tokens=following;outputs.append(single);level+=1
    current=[]
    final_types=[s for s in preps for _ in range(int(sizes[-1]*p[s]))]
    for s,token in zip(final_types,tokens):
        for threshold in range(1,q+1):
            bit=0
            for value in range(threshold,q+1):bit=c.OR(bit,decode_state(c,token,s,value))
            current.append(bit)
    while level<n.bit_length():
        carries=[]
        while len(current)>=3:
            a,b,z=current[-3:];del current[-3:]
            if basis=='u2':low,carry=full_adder(c,a,b,z)
            else:
                from store import best_circuit
                low,carry=c.compose(best_circuit('sum','b2',3),[a,b,z])
            current.append(low);carries.append(carry)
        if len(current)==2:
            low,carry=half_adder(c,*current) if basis=='u2' else (c.XOR(*current),c.AND(*current))
            current=[low];carries.append(carry)
        outputs.append(current[0] if current else 0);current=carries;level+=1
    c.outputs=outputs
    return c.cleanup()


def analyze(run,extra=None):
    from spec import spec
    from verify import check_bdd
    reports=[]
    for (basis,q),(preps,macros) in checked_macros(run,extra).items():
        pc={s:c.size() for s,c in preps.items()};costs={key:c.size() for key,c in macros.items()}
        policy,_,metadata=propose_policy(pc,costs)
        for coefficient,rates in exact_flows(pc,costs,policy,q):
            baseline=Fraction(9,2) if basis=='b2' else Fraction(7)
            cert=make_certificate(basis,q,preps,macros,rates,metadata)
            assert validate(cert)[-1]==coefficient
            reports.append(dict(basis=basis,maximum=q,coefficient=str(coefficient),
                uniform_bound_beaten=coefficient<baseline,certificate=cert))
            if coefficient>=baseline:continue
            found=run/'found'/('flow_%s_q%d_%s'%(basis,q,str(coefficient).replace('/','over')))
            found.mkdir(parents=True,exist_ok=True)
            for n in list(range(1,41))+[63,64,127]:
                c=build_sum(n,cert,force_flow=True)
                assert check_bdd(c,spec('sum',n))[0],n
                assert basis!='u2' or c.is_aig()
                write_bench(c,str(found/('sum_%s_n%d_size%d.bench'%(basis,n,c.size()))))
            (found/'certificate.json').write_text(json.dumps(dict(result=reports[-1],
                proof='util/encoded_flow.md',literature_novelty_established=False),indent=2)+'\n')
    return reports


def make_tasks(run,budget=60):
    """Propose missing blocks only when an exact hypothetical flow improves.

    The changed gate count is a conditional hypothesis, never an achieved
    macro. Every proposed frequency vector satisfies the exact balance
    equations. Numerical policy iteration can miss targets; it cannot
    turn an unbalanced or non-improving vector into a submitted target.
    """
    from encoded_layers import discounted_routes,periodic_route
    previous={}
    for entry in json.loads((run/'queue.json').read_text()):
        t=entry['task']
        if t.get('kind') not in ('encoded_adder','encoded_layer'):continue
        a=tuple(t.get('encoding',t.get('source_encoding')))
        b=tuple(t.get('other_source_encoding',a))
        c=tuple(t.get('encoding',t.get('target_encoding')))
        key=(t['basis'],min(a,b),max(a,b),c)
        if 'gates' in t:previous[key]=max(previous.get(key,-1),t['gates'])
    tasks=[]
    for (basis,q),(preps,macros) in checked_macros(run).items():
        pc={s:c.size() for s,c in preps.items()};costs={key:c.size() for key,c in macros.items()}
        baseline=Fraction(9,2) if basis=='b2' else Fraction(7)
        homogeneous={(a,c):block for (a,b,c),block in macros.items() if a==b}
        routes=discounted_routes(preps,homogeneous)
        for key in sorted(costs):
            a,b,c=key;old=previous.get((basis,a,b,c),-1)
            low=max(0,old+1);high=costs[key]-1;best=None
            while low<=high:
                target=(low+high)//2;trial=dict(costs);trial[key]=target
                policy,_,metadata=propose_policy(pc,trial)
                flows=exact_flows(pc,trial,policy,q)
                improving=[(coefficient,rates) for coefficient,rates in flows
                           if coefficient<baseline and key in rates]
                if improving:
                    best=(target,*improving[0],metadata);low=target+1
                else:high=target-1
            if best is None:continue
            target,coefficient,rates,metadata=best
            task=dict(kind='encoded_layer',source_encoding=a,target_encoding=c,
                preparation=ser(preps[a]),basis=basis,gates=target,budget=budget,
                priority=189,attempt=0,campaign='exact-stationary-flow',
                conditional_flow_coefficient=str(coefficient),
                conditional_flow=[dict(a=aa,b=bb,target=cc,rate=str(rate))
                                  for (aa,bb,cc),rate in sorted(rates.items())],
                proposal=metadata)
            if a!=b:
                value,path,start=periodic_route(routes[c][1],homogeneous)
                task.update(mixed_inputs=True,other_source_encoding=b,
                    other_preparation=ser(preps[b]),tail_value=str(value),tail_cycle_start=start,
                    tail_layers=[dict(source=s,target=t,circuit=ser(homogeneous[s,t])) for s,t in path])
            tasks.append(task)
    return tasks


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--tasks',action='store_true')
    p.add_argument('--budget',type=int,default=60);a=p.parse_args()
    result=make_tasks(a.run,a.budget) if a.tasks else analyze(a.run)
    a.out.write_text(json.dumps(result,indent=2)+'\n')
    print(('Wrote %d conditional flow targets'%len(result)) if a.tasks else
          [(d['basis'],d['maximum'],d['coefficient']) for d in result])
