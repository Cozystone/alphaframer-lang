"""Loops lived in blocks and by many hands (core/hands.c), against the slow core: loops made by lot, whose rows may or may not get into one another's way; cells, trail, ticks and undoing have to be the same to the last bit.  python tests/test_hands.py [HOW MANY] [SEED]"""
import os,sys,random,ctypes as C; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from af import *
n=int(sys.argv[1]) if len(sys.argv)>1 else 600; seed=int(sys.argv[2]) if len(sys.argv)>2 else 1; r=random.Random(seed); K=core(); eager=C.c_int.in_dll(K,'af_eager'); blocks=C.c_uint64.in_dll(K,'af_blocks'); eager.value=1; K.af_hands(4)
ROW={'a':97,'b':64,'c':700,'t':40,'u':300}; C_=['n','v','w']
def idx(ks,row,big):
    k=r.choice(ks); o=r.random(); off=r.choice([0,0,0,1,2,5,16,31])
    if o<.35: return k if not off else f'{k} + {off}'
    if o<.6 and len(ks)>1: return f'{ks[0]} * {r.choice([1,8,9,16,20,32])} + {ks[1]}'+(f' + {off}' if off else '')
    if o<.7: return f'{r.choice([3,40,63])} - {k}'
    if o<.78: return f'{k} * {r.choice([2,3])} + {off}'
    if o<.84: return f'n + {k}'
    if o<.9: return r.choice([f'b[{r.choice(ks)}] & 15',f'b[{ks[0]}] + {k}',f'(b[{ks[0]}] & 15) + {k}'])
    return r.choice([str(off),f'{k} ^ 1',f'{k} // 2','n',f'({k} << 1) + v'])
def val(ks,d=0):
    o=r.random()
    if d>3 or o<.22: return r.choice([str(r.randrange(-9,40)),r.choice(ks),r.choice(C_),str(r.randrange(-2**31,2**31))])
    if o<.5: q=r.choice(list(ROW)); return f'{q}[{idx(ks,q,0)}]'
    if o<.56: return f'({val(ks,d+1)} if {val(ks,d+1)} else {val(ks,d+1)})'
    return f'({val(ks,d+1)} {r.choice("+ - * + - * // % & | ^ << >> < <= == !=".split())} {val(ks,d+1)})' if r.random()<.85 else f'{r.choice(["min","max"])}({val(ks,d+1)}, {val(ks,d+1)})'
def doing(ks,s):
    if r.random()<.12: return f'{s}{r.choice(C_)} {r.choice(["=","+=","-=","^="])} {val(ks)}'
    q=r.choice(['c','c','c','u','a','t']); return f'{s}{q}[{idx(ks,q,1)}] {r.choice(["=","=","+=","-=","^="])} {val(ks)}'
def loop():
    if r.random()<.45: k=r.choice([7,16,20,64,300,600,'n']); return [f'    each i below {k}:']+[doing(['i'],'        ') for _ in range(r.choice([1,1,2,3]))]
    o=[f'    each j below {r.choice([3,9,20,"n"])}:']
    for _ in range(r.choice([1,1,2])):
        if r.random()<.3: o.append(doing(['j'],'        '))
        k=r.choice(['i','i','k']); o.append(f'        each {k} below {r.choice([1,8,16,20,300,"v"])}:'); o+=[doing(['j',k],'            ') for _ in range(r.choice([1,1,2]))]
    return o
bad=done=und=0; MOST=1000000
for z in range(n):
    eager.value=1+z%2      # by many hands; or from last to first, which is the harder trial: nothing is left to luck
    own=r.random()<.3; rows=dict(ROW); head=''.join(f'cell {q}[{k}]\n' for q,k in rows.items() if not(own and q in 'at'))+'cell n\ncell v\ncell w\n'; text=head+'to live:\n'+('    let a[97], t[40]\n    each e below 97:\n        a[e] = b[e % 64] * e\n' if own else '')
    for _ in range(r.choice([1,2,3])): text+='\n'.join(loop())+'\n'
    if r.random()<.15: text=text.replace('to live:\n','to live:\n    try %d ticks:\n'%r.choice([500,20000,10**6]),1); h,b=text.split('ticks:\n',1); text=h+'ticks:\n'+''.join('    '+l+'\n' for l in b.splitlines())+'    keep if v > 20\n'
    fill={q:[r.choice([r.randrange(-50,90),r.randrange(-2**31,2**31),r.randrange(0,16)]) for _ in range(k)] for q,k in rows.items()}|{'n':[r.randrange(0,24)],'v':[r.randrange(1,40)],'w':[r.randrange(-9,9)]}; tr=r.choice([1024,1<<12,1<<18]); cut=r.choice([0,0,r.randrange(1,9000)]); L=[]
    for fast in(0,1):
        try: X=read(text,trail=tr)
        except Wrong as w: print(text,w); raise
        X.fast=bool(fast)
        for q,f in fill.items():
            if q in X.where: a,_k=X.where[q]; X.m[a:a+len(f)]=f
        before=bytes(X.m); X.start('live'); k0=blocks.value
        if fast:
            K.af_native(X.nat,X.r,X.shelf,1)
            T=MOST
            while T and K.af_go(X.r,X.shelf,min(T,cut or T)): T-=min(T,cut or T)
        else: K.af_go(X.r,X.shelf,MOST)
        if fast: done+=blocks.value-k0
        st=[bytes(X.m),X.r.tr,X.r.low,X.r.ticks,X.r.slips,bytes(X.trail)[:4*min(X.r.tr,tr)]]; und_=X.L.af_undo(X.r,X.shelf); K.af_go(X.r,X.shelf,4*MOST); st+=[und_,bytes(X.m)]; L.append(st)
        if und_: und+=1; bad+=bytes(X.m)!=before
    if L[0]!=L[1]:
        bad+=1
        if bad<3: print('DIFFERENT',[a==b for a,b in zip(*L)],'cut',cut,'trail',tr); print(text); m,q=(C.cast(x[0],C.POINTER(i32)) for x in L); print([(k,m[k],q[k]) for k in range(len(L[0][0])//4) if m[k]!=q[k]][:8])
print(f'{n} programs, {done} loops lived in blocks, {und} undone, wrong {bad}'); sys.exit(bad>0 or done<n//4)
