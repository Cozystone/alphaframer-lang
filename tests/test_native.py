"""The corners of the machine code a life writes itself: every reckoning with the numbers at the edge, deep values, and pieces that are made, lived, melted and made anew.  python tests/test_native.py"""
import os,sys,random,zlib; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from af import *
bad=0; lot=random.Random(9)
def check(n,ok,more=''): global bad; bad+=not ok; print('ok  ' if ok else 'FAIL',n,more)
def two(text=None,make=None,**kw):
    o=[]
    for fast in(0,1): L=read(text,**kw) if text else make(); L.fast=bool(fast); o.append(L)
    return o
E=[0,1,-1,2,-2,3,-3,7,-7,31,32,33,64,100,-100,4095,4096,4097,65535,65536,-65536,2**31-1,-2**31,-2**31+1,1<<30]
E_=0
def table():
    L=Life(4000,cap=1<<18); J=L.join; n=None; at=0; ops='ADD SUB MUL DIV MOD SHL SHR AND OR XOR MIN MAX LT LE EQ NE'.split(); L['x'] if 0 else None
    for i,v in enumerate(E): L.m[3900+i]=v
    i,j=J('CELL',0),J('CELL',1); x,y=J('AT',3900,i,len(E)),J('AT',3900,j,len(E)); h=J('CELL',2); w=[]
    for o in ops: w.append(J('SET',h,J('ADD',J('MUL',h,J('NUM',16777619)),J(o,x,y))))
    for o in ops:
        for v in E: w.append(J('SET',h,J('ADD',J('MUL',h,J('NUM',31)),J(o,x,J('NUM',v)))))
    one=J('NUM',1); t=w[0]
    for q in w[1:]: t=J('THEN',t,q)
    N=J('NUM',len(E)); t=J('AGAIN',J('LT',j,N),J('THEN',t,J('INC',j,one))); t=J('THEN',t,J('SET',j,J('NUM',0))); L.names={'live':J('AGAIN',J('LT',i,N),J('THEN',t,J('INC',i,one)))}; L.shelf.born=L.shelf.n; return L
A,B=two(make=table)
for L in(A,B): L.start('live'); L.go()
check('every reckoning with every number at the edge',list(A.m)==list(B.m) and B.nat.made>0 and A.r.ticks==B.r.ticks,f'{B.nat.made} pieces, {B.nat.at} bytes')
def deep(seed):
    def f():
        r=random.Random(seed); L=Life(64,spare=300,cap=1<<16); J=L.join
        def v(w):
            if w<3: return r.choice((J('CELL',r.randrange(16)),J('LOC',r.randrange(4)),J('NUM',r.choice(E))))
            k=r.random()
            if k<.12: return J('AT',r.randrange(16),v(w-1),r.randint(1,16))
            if k<.18: return J('LAT',r.randrange(3),v(w-1),r.randint(1,5))
            if k<.25: a=r.randint(1,w-2); return J('REF',v(a),v(w-1-a),r.randint(1,40))
            if k<.28: return J('ADR',J('AT',r.randrange(16),v(w-2),r.randint(1,16)))
            a=(w-1)//2 if r.random()<.6 else r.randint(1,w-2); return J(r.choice('ADD SUB MUL DIV MOD SHL SHR AND OR XOR MIN MAX LT LE EQ NE'.split()),v(a),v(w-1-a))
        t=J('NOP')
        for _ in range(12):
            p=r.choice((lambda:J('CELL',r.randrange(16)),lambda:J('LOC',r.randrange(4)),lambda:J('AT',0,v(r.randrange(3,60)),16),lambda:J('LAT',0,v(r.randrange(3,60)),4),lambda:J('REF',v(r.randrange(3,90)),v(r.randrange(3,90)),30)))
            t=J('THEN',t,J(r.choice(('SET','INC','DEC','MIX')),p(),v(r.choice((7,31,63,127,249)))))
        c=J('CELL',20); t=J('AGAIN',J('LT',c,J('NUM',9)),J('THEN',t,J('INC',c,J('NUM',1)))); L.names={'live':J('CALL',J('NUM',t),NONE,8)}; L.shelf.born=L.shelf.n
        for z in range(40): L.m[z]=r.choice(E)
        L.m[20]=0; return L
    return f
wrong=left=0
for s in range(400):
    A,B=two(make=deep(s)); born=list(A.m)
    for L in(A,B): L.start('live'); L.go(4000)
    left+=not B.nat.made; wrong+=list(A.m)!=list(B.m) or A.r.tr!=B.r.tr or A.r.ticks!=B.r.ticks; wrong+=not(B.undo() and list(B.m)==born)
check('the deepest values there can be',not wrong,f'{wrong} wrong of 400; {left} too deep to be made fast')
# a life that makes a loop, lives it, forgets it and makes another, on a shelf so small that numbers are given out again and again
T='''cell form[5]
cell last
cell sum
cell n
cell seed = 5
cell i
to make2(kind, a, b, &out):
    form[0] = kind
    form[1] = 0
    form[2] = a
    form[3] = b
    form[4] = 0
    make out of form
to chance(&out):
    seed = seed * 1103515245 + 12345
    out = (seed >> 16) & 32767
to grown(&out):
    let a, b, c, one, body, k
    make2(CELL, at(sum), 0, a)
    make2(CELL, at(i), 0, b)
    chance(k)
    make2(NUM, k, 0, c)
    make2(NUM, 1, 0, one)
    chance(k)
    make2(MUL if k % 3 == 0 else XOR if k % 3 == 1 else ADD, a, c, c)
    make2(ADD, c, b, c)
    make2(SET, a, c, body)
    chance(k)
    if k % 2:
        make2(MIX, a, b, c)
        make2(THEN, body, c, body)
    make2(DEC, b, one, c)
    make2(THEN, body, c, body)
    make2(AGAIN, b, body, out)
to live:
    while n < 400:
        grown(last)
        i = 3000
        do last
        last = 0
        n += 1
'''
A,B=two(T,cap=800)
for L in(A,B): L.start('live'); L.go()
check('made, lived, melted, made anew',list(A.m)==list(B.m) and A.r.ticks==B.r.ticks and B.shelf.melts>3 and B.nat.made>50,f'{B.shelf.melts} times melted, {B.nat.made} made fast, sum {A["sum"]} {B["sum"]}')
sys.exit(bad>0)
