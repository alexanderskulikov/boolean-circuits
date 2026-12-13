#!/usr/bin/env python3
"""Exact check that a bench circuit computes SUM_n, via a compact BDD (order x1..xn).
Usage: python bdd_check_large.py sum_b2_n127_size543.bench ...
Works for n > 63 where verify.check_bdd (dd) runs out of memory, provided the circuit
keeps the inputs local (e.g. per-column adder chains).
Own minimal BDD: nodes stored in arrays, unique table dict, ITE-free apply with memo."""
import argparse
import sys
sys.setrecursionlimit(100000)
from xaig import read_bench, AND
class B:
    def __init__(s,n):
        s.n=n; s.var=[n+1,n+1]; s.lo=[0,1]; s.hi=[0,1]; s.u={}
    def mk(s,v,l,h):
        if l==h: return l
        k=(v,l,h); r=s.u.get(k)
        if r is None:
            r=len(s.var); s.var.append(v); s.lo.append(l); s.hi.append(h); s.u[k]=r
        return r
    def ap(s,op,a,b,memo):
        if op=='and':
            if a==0 or b==0: return 0
            if a==1: return b
            if b==1 or a==b: return a
        else:
            if a==0: return b
            if b==0: return a
            if a==b: return 0
        if a>b: a,b=b,a
        k=(a,b); r=memo.get(k)
        if r is not None: return r
        va,vb=s.var[a],s.var[b]; v=min(va,vb)
        al,ah=(s.lo[a],s.hi[a]) if va==v else (a,a)
        bl,bh=(s.lo[b],s.hi[b]) if vb==v else (b,b)
        r=s.mk(v,s.ap(op,al,bl,memo),s.ap(op,ah,bh,memo)); memo[k]=r; return r
    def neg(s,a,memo):
        if a<2: return 1-a
        r=memo.get(a)
        if r is None:
            r=s.mk(s.var[a],s.neg(s.lo[a],memo),s.neg(s.hi[a],memo)); memo[a]=r
        return r
def check(path):
    c=read_bench(path); n=c.n; bd=B(n)
    negm={}; 
    val={0:0}
    for i in range(1,n+1): val[i]=bd.mk(i,0,1)
    def get(l):
        x=val[l>>1]; return bd.neg(x,negm) if l&1 else x
    live=c.reachable(); am={}; xm={}
    for v in range(n+1,len(c.nodes)):
        if v not in live: continue
        k,a,b=c.nodes[v]
        val[v]=bd.ap("and" if k==AND else "xor",get(a),get(b),{})
    m=n.bit_length()
    if len(c.outputs)!=m: return False,'outputs'
    for j,l in enumerate(c.outputs):
        row=[ (cnt>>j)&1 for cnt in range(n+1)]
        for i in range(n,0,-1):
            row=[bd.mk(i,row[cnt],row[cnt+1]) for cnt in range(i)]
        if get(l)!=row[0]: return False,'output %d differs'%j
    return True,'ok (%d BDD nodes)'%len(bd.var)
def main():
    parser = argparse.ArgumentParser(description='Verify SUM_n BENCH circuits exactly.')
    parser.add_argument('paths', nargs='+', help='BENCH files to check')
    args = parser.parse_args()
    failed = False
    for path in args.paths:
        result = check(path)
        print(path, result, flush=True)
        failed |= not result[0]
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
