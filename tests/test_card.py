"""The graphics card (core/card.c) against the hands: small sums of all shapes, with big and small numbers, each also taken back.  Where there is no card it says so.  python tests/test_card.py [HOW MANY]"""
import os,sys,random,ctypes as C; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from af import *
many=int(sys.argv[1]) if len(sys.argv)>1 else 60; K=core(); lent=C.c_uint64.in_dll(K,'af_lent'); C.c_uint32.in_dll(K,'af_least_card').value=1; r=random.Random(5); bad=0
for z in range(many):
    n,c,B,k=r.randrange(1,70),r.randrange(1,70),r.randrange(8,60),r.randrange(0,32); big=(3000,2**31-1)[z%2]; fill={a:[r.randrange(-big-1,big+1) for _ in range(s)] for a,s in(('W',n*c),('x',B*c),('y',B*n))}; res=[]
    for card in(1,0):
        L=read(f"cell W[{n*c}]\ncell x[{B*c}]\ncell y[{B*n}]\ncell q[{B*c}]\ncell G[{n*c}]\nto live:\n    flow y += W * x >> {k}\n    flow q += W' * y >> {k}\n    grow G += y * x >> {k}\n")
        for a,v in fill.items(): L[a]=v
        o=bytes(L.m); L.L.af_native(L.nat,L.r,L.shelf,1); K.af_cards(card)
        for _ in range(3): L.do('live')
        res.append((bytes(L.m),L.r.ticks)); bad+=not all(L.undo() for _ in range(3)) or bytes(L.m)!=o
    bad+=res[0]!=res[1]
print(f'{many} shapes, {lent.value} sums lent to the card'+('' if lent.value else ' (there is none here)')+f', wrong {bad}'); sys.exit(bad>0)
