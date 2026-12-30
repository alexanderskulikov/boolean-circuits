#!/usr/bin/env python3
"""Uniform EXACT3/THR4 constructions inspired by PR #19 (B2).

No synthesis, no dependencies. Generates BENCH and proves equivalence
by reduced ordered BDD for the practical test range.
"""
from functools import lru_cache
from pathlib import Path
import argparse, re

class Circuit:
    def __init__(self,n):
        self.n=n
        self.gates={}
        self.cache={}
        self.inputs=[2*i for i in range(1,n+1)]
    def gate(self,op,a,b):
        if a>b:a,b=b,a
        if op=='XOR':
            if a==0:return b
            if a==1:return b^1
            if a==b:return 0
            if a==(b^1):return 1
            neg=(a^b)&1
            a,b=a&~1,b&~1
        else:
            if a==0 or a==(b^1):return 0
            if a==1 or a==b:return b
            neg=0
        key=(op,a,b)
        if key not in self.cache:
            k=2*(self.n+1+len(self.gates))
            self.cache[key]=k
            self.gates[k]=key
        return self.cache[key]^neg
    def X(self,a,b):return self.gate('XOR',a,b)
    def A(self,a,b):return self.gate('AND',a,b)
    def O(self,a,b):return self.A(a^1,b^1)^1
    def fold(self,op,ls,identity):
        if not ls:return identity
        while len(ls)>1:
            ls=[op(*ls[i:i+2]) if i+1<len(ls) else ls[i] for i in range(0,len(ls),2)]
        return ls[0]
    def live(self,y):
        live=set()
        def visit(g):
            g&=~1
            if g in self.gates and g not in live:
                live.add(g)
                _,a,b=self.gates[g]
                visit(a);visit(b)
        visit(y)
        return sorted(live)
    def size(self,y):return len(self.live(y))
    def bench(self,y):
        ls=[f'INPUT(x{i})' for i in range(1,self.n+1)]+['OUTPUT(y)']
        names={2*i:f'x{i}' for i in range(1,self.n+1)}
        def name(x):
            if x<2:return str(x)
            if x not in names:
                names[x]=name(x^1)+'_n'
                ls.append(f'{names[x]} = NOT({names[x^1]})')
            return names[x]
        for j,k in enumerate(self.live(y),1):
            op,a,b=self.gates[k]
            a,b=name(a),name(b)
            names[k]=f'g{j}'
            ls.append(f'g{j} = {op}({a}, {b})')
        ls.append(f'y = BUFF({name(y)})')
        return '\n'.join(ls)+'\n'

def mdfa(c,z,A,B):
    p,x=A;q,y=B
    r=c.X(z,p)
    a=c.O(p,c.X(x,z))
    u=c.X(a,r)
    f=c.A(c.X(y,r),q^1)
    return c.X(r,q),(c.X(a,f),u)

def stock(c,z,A):
    p,x=A
    return c.X(z,p),c.O(c.A(x,p^1),c.A(z,p))

def first(c,exact):
    """Run on one raw bit plus raw pairs; a final even-n bit is special."""
    x=c.inputs
    z=x[0]
    pairs=[(c.X(x[i],x[i+1]),x[i]) for i in range(1,len(x)-1,2)]
    out=[]
    while len(pairs)>=2:
        z,t=mdfa(c,z,pairs.pop(0),pairs.pop(0))
        out.append(t)
    ordinary=[]
    if pairs:
        z,h=stock(c,z,pairs[0]);ordinary.append(h)
    if len(x)%2==0:
        if exact:z=c.X(z,x[-1])
        else:ordinary.append(c.A(z,x[-1]))
    if len(ordinary)==2:
        u,v=ordinary
        out.append((c.X(u,v),u));ordinary=[]
    return z,out,ordinary[0] if ordinary else 0

def bad(c,A):
    p,x=A
    return c.O(p,x) # OR of the underlying two carry bits

def exact1_four_tokens(c,T):
    # A 15-gate terminal extracted from exact3_b2_n18_size57.bench.
    (a,u),(b,v),(d,w),(e,t)=T
    # In the original gate numbering all eight token wires are complemented.
    a,u,b,v,d,w,e,t=[x^1 for x in (a,u,b,v,d,w,e,t)]
    g28=c.X(b,u);g29=c.A(a,g28^1);g30=c.A(d,g29)
    g41=c.A(e,t);g42=c.X(g30,g41);g44=c.A(d,w^1)
    g48=c.A(b,v^1);g49=c.A(a,g28);g50=c.O(g48,g49)^1
    g51=c.X(b,g50);g55=c.X(d,g29);g56=c.A(e,g55^1)
    return c.A(c.A(c.A(g42,g44^1),g51^1),g56^1)

def terminal(c,z,T,exact):
    """Return EXACT1 or THR2 of real value z+sum(token values)."""
    P=len(T)
    if P==0:return z if exact else 0
    if P==1:
        p,x=T[0]
        if exact:return c.A(c.X(z,p),c.A(x,p^1)^1)
        return stock(c,z,T[0])[1]
    if P==2:
        (p,x),(q,y)=T
        if z==0:
            if exact:
                return c.A(c.A(c.X(p,q),c.A(x,p^1)^1),c.A(y,q^1)^1)
            return c.O(c.O(c.A(x,p^1),c.A(y,q^1)),c.A(p,q))
        if exact:
            t=c.X(c.X(z,p),q)
            return c.A(c.A(c.A(t,c.A(x,p^1)^1),c.A(y,q^1)^1),c.A(p,q)^1)
        r,h=stock(c,z,T[0]);return c.O(h,stock(c,r,T[1])[1])
    if P==4 and z==0 and exact:
        return exact1_four_tokens(c,T)
    raise ValueError('not a terminal')

@lru_cache(None)
def plan(P,b,exact):
    # b=0 iff running bit is constant zero. Cost upper bound.
    opts=[]
    if P==0:return 0,'terminal'
    if P==1:return (3 if exact else 3) if b else 1,'terminal'
    if P==2:opts.append((8 if b else 5,'terminal'))
    if P==4 and b==0 and exact:opts.append((15,'terminal'))
    # Stockmeyer opening/step: 1 or 4 gates, plus merge.
    opts.append(((4 if b else 1)+1+plan(P-1,1,exact)[0],'stock'))
    if P>=2:
        opts.append(((8 if b else 6)+2+plan(P-2,1,exact)[0],'mdfa'))
    return min(opts)

def stream(c,z,T,exact):
    P=len(T)
    step=plan(P,int(z!=0),exact)[1]
    if step=='terminal':return terminal(c,z,T,exact)
    if step=='stock':
        r,h=stock(c,z,T[0]); tail=stream(c,r,T[1:],exact)
    else:
        r,A=mdfa(c,z,T[0],T[1]);h=bad(c,A);tail=stream(c,r,T[2:],exact)
    return c.A(h^1,tail) if exact else c.O(h,tail)

def build(n,exact):
    c=Circuit(n)
    z,T,s=first(c,exact)
    y=stream(c,s,T,exact)
    if exact:y=c.A(z,y)
    return c,y

def maj_bound(n):
    m=n.bit_length();p=n.bit_count();v=(n & -n).bit_length()-1
    e=int(n>=2 and n<3*(1<<(m-2)))
    return 4*n+n//2-2*m-3*p-v+1+int(p==1)-2*e-int(v>0 and p>1)

def majority(c):
    n=c.n
    if n==1:return c.inputs[0]
    if n==2:return c.A(*c.inputs)
    T=[(c.X(c.inputs[i],c.inputs[i+1]),c.inputs[i]) for i in range(0,n-1,2)]
    z=c.inputs[-1] if n%2 else None
    m=n.bit_length();D=(1<<m)-(n//2+1)
    def plus(z,A):
        p,x=A
        return c.O(p,c.X(x,z)),x
    for j in range(m):
        d=(D>>j)&1
        if len(T)==2 and D>>j==5:
            (p,x),(q,y)=T
            if z is None:
                t=c.X(p,y);u=c.A(q^1,t^1)
                return c.A(c.X(p,u)^1,c.O(x,u))
            t=c.X(p,z)
            return c.X(t,c.A(c.O(p,c.X(x,z)),c.O(q,c.X(y,t))))
        has=z is not None
        r=z if has else d
        nextT=[];nextZ=None
        if not has and len(T)>=3 and len(T)%2==1:
            # New: open an odd number of tokens with one Stockmeyer gate.
            r,nextZ=stock(c,r,T.pop(0))
            while T:
                r,A=mdfa(c,r,T.pop(0),T.pop(0));nextT.append(A)
        elif has and d and len(T)>=2 and len(T)%2==0:
            while len(T)>2:
                r,A=mdfa(c,r,T.pop(0),T.pop(0));nextT.append(A)
            r,nextZ=stock(c,r,T.pop(0));nextT.append(plus(r,T.pop(0)))
        else:
            while len(T)>=2:
                r,A=mdfa(c,r,T.pop(0),T.pop(0));nextT.append(A)
            if has and d:
                if T:nextT.append(plus(r,T[0]))
                else:nextZ=r
            elif T:
                _,nextZ=stock(c,r,T[0])
        T,z=nextT,nextZ
    assert not T and z is not None
    return z

class BDD:
    def __init__(self,n):
        self.n=n;self.nodes=[(n,0,0)];self.memo={};self.unique={}
    def mk(self,v,l,h):
        if l==h:return l
        neg=l&1
        l^=neg;h^=neg
        key=(v,l,h)
        k=self.unique.get(key)
        if k is None:
            k=2*len(self.nodes)
            if k>4000000:raise MemoryError('BDD limit')
            self.nodes.append(key);self.unique[key]=k
        return k^neg
    def X(self,a,b):return self.apply(1,a,b)
    def A(self,a,b):return self.apply(0,a,b)
    def O(self,a,b):return self.A(a^1,b^1)^1
    def apply(self,op,a,b):
        if a>b:a,b=b,a
        if a==0:return b if op else 0
        if a==1:return b^1 if op else b
        if a==b:return 0 if op else a
        if a==(b^1):return op
        key=(op,a,b)
        if key in self.memo:return self.memo[key]
        va,la,ha=self.nodes[a>>1];vb,lb,hb=self.nodes[b>>1]
        v=min(va,vb)
        if va==v:la^=a&1;ha^=a&1
        else:la=ha=a
        if vb==v:lb^=b&1;hb^=b&1
        else:lb=hb=b
        l=self.apply(op,la,lb);h=self.apply(op,ha,hb)
        r=self.mk(v,l,h)
        self.memo[key]=r
        return r
    def spec(self,f):
        @lru_cache(None)
        def rec(i,w):
            if i==self.n:return int(f(w))
            return self.mk(i,rec(i+1,w),rec(i+1,w+1))
        return rec(0,0)
    def evaluate(self,c,y):
        vals={0:0}
        for i,k in enumerate(c.inputs):vals[k]=self.mk(i,0,1)
        def get(a):return vals[a&~1]^(a&1)
        for k in c.live(y):
            op,a,b=c.gates[k];vals[k]=(self.X if op=='XOR' else self.A)(get(a),get(b))
        return get(y)
    def check_bench(self,s,f):
        vals={'0':0,'1':1}
        for i in range(self.n):vals[f'x{i+1}']=self.mk(i,0,1)
        for k,op,ar in re.findall(r'^(\w+) = (\w+)\(([^)]+)\)',s,re.M):
            v=[vals[a.strip()] for a in ar.split(',')]
            if op=='NOT':r=v[0]^1
            elif op=='BUFF':r=v[0]
            elif op=='AND':r=self.A(*v)
            elif op=='NOR':r=self.O(*v)^1
            elif op=='XOR':r=self.X(*v)
            else:raise ValueError(op)
            vals[k]=r
        return vals['y']==self.spec(f)

def verify_pr(directory):
    for p in sorted(Path(directory).rglob('*.bench')):
        n=int(re.search(r'_n(\d+)_',p.name)[1])
        name=p.name.split('_')[0]
        fn=(lambda w:w==3) if name=='exact3' else (lambda w:w>=4) if name=='threshold4' else (lambda w:w>n//2)
        b=BDD(n)
        assert b.check_bench(p.read_text(),fn),p.name
        print(p.name,'verified',len(b.nodes),flush=True)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify-pr',type=Path)
    parser.add_argument('--n-max',type=int,default=80)
    parser.add_argument('--write',type=Path)
    parser.add_argument('--majority',action='store_true')
    args=parser.parse_args()
    if args.verify_pr:verify_pr(args.verify_pr)
    for n in range(4,args.n_max+1):
        if args.majority:
            c=Circuit(n);y=majority(c);b=BDD(n)
            assert b.evaluate(c,y)==b.spec(lambda w:w>n//2),(n,'majority')
            assert c.size(y)<=maj_bound(n),(n,c.size(y),maj_bound(n))
            print('majority',n,c.size(y),flush=True)
        for exact in (True,False):
            c,y=build(n,exact)
            b=BDD(n)
            spec=b.spec((lambda w:w==3) if exact else (lambda w:w>=4))
            assert b.evaluate(c,y)==spec,(n,exact)
            size=c.size(y)
            print('exact3' if exact else 'threshold4',n,size,flush=True)
            if args.write:
                args.write.mkdir(parents=True,exist_ok=True)
                name='exact3' if exact else 'threshold4'
                (args.write/f'{name}_b2_n{n}_size{size}.bench').write_text(c.bench(y))
if __name__=='__main__':main()
