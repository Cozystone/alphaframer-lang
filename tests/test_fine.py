"""Nothing small is lost: a fine row beside true whole numbers of any length, and learning in tiny steps beside floating point.  python tests/test_fine.py"""
import os,sys,random; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from af import *
bad=0
def check(n,ok,more=''): global bad; bad+=not ok; print('ok  ' if ok else 'FAIL',n,more)
lot=random.Random(5)
for hard in (0,1):
    T='cell W[12] fine = 5 -7 0 1 2 3 4 5 6 7 8 9\ncell e[3]\ncell x[4]\nto live:\n    grow W += e * x >> %d\nto part:\n    grow W[4:4] += e[1:1] * x >> %d\nto handed(&R[12] fine):\n    grow R += e * x >> %d\nto other:\n    handed(W)\n'
    wrong=0
    for g in (0,1,7,16,31):
        L=read(T%(g,g,g)); hard and L.harden(); true=[v<<32 for v in L['W']]; born=list(L.m)
        for t in range(300):
            big=lot.choice((3,1000,2**31)); E=[lot.randrange(-big,big) for _ in range(3)]; X=[lot.randrange(-big,big) for _ in range(4)]; L['e'],L['x']=E,X; who=lot.choice(('live','part','other')); was=list(L.m); L.do(who)
            if lot.random()<.3: L.undo(); wrong+=list(L.m)!=was; L.do(who)
            for j in range(3):
                for z in range(4):
                    if who=='part' and j!=1: continue
                    k=j*4+z; true[k]+=E[j]*X[z]<<(32-g)
            a,n=L.where['W']; wrong+=any((((L.m[a+k]&0xffffffff)<<32)|(L.m[a+12+k]&0xffffffff))!=true[k]&(2**64-1) for k in range(12))
    check('beside true numbers'+(', as machine code' if hard else ''),not wrong,f'{wrong} wrong of 1500')
for t,w in (('grow W += e * x >> 8 by chance','no chance'),('grow W[i:n] += e * x >> 8','fixed number'),('wants(P)','fine row')):
    try: read(f'cell W[4] fine\ncell P[4]\ncell e\ncell x[4]\ncell i\ncell n\nto wants(&r[4] fine):\n    grow r += e * x >> 3\nto live:\n    {t}\n'); check(t,False)
    except Wrong as q: check('refused: '+t,w in str(q),str(q))
for inside,left in (('W',[1]*4),('P',[0]*4)):
    L=read(f'cell W[4] fine\ncell P[4]\ncell e = 256\ncell x[4] = 1 1 1 1\nto live:\n    try within {inside}:\n        grow W += e * x >> 8\n    keep if 1\n'); L.do('live'); check(f'a try within {inside}',L['W']==left and L.undo() and L['W']==[0]*4)
L=read('cell W[4] fine\ncell e = 1\ncell x[4] = 1 1 1 1\nto live:\n    try within W:\n        grow W += e * x >> 8\n    keep if 0\n'); L.do('live'); check('a try that failed leaves no dust either',list(L.m)[:8]==[0]*8)
# the same small mind and the same lesson, in steps ever smaller: how near does it come?
S='''cell W[8]%s
cell x[8]
cell y
cell e
cell t
cell seed = 7
name RATE = %d
to live(&err):
    let i, aim
    each n below %d:
        aim = 0
        i = 0
        while i < 8:
            seed = seed * 1103515245 + 12345
            x[i] = (seed >> 16) %% 4097
            aim += x[i] * (i * 700 - 2000)
            i += 1
        y = 0
        flow y += W * x >> 12
        e = (aim >> 12) - y
        grow W += e * x >> RATE%s
'''
def learn(kind,rate,n):
    s=S%(' fine' if kind=='fine' else '',rate,n,' by chance' if kind=='chance' else ''); s=s.replace('to live(&err):','to live:')
    L=read(s,trail=1024); L.harden(); L.do('live'); return max(abs(a-b) for a,b in zip(L['W'],[i*700-2000 for i in range(8)]))
print('the farthest any link still is from the truth (links go from -2000 to 2900), by how small the steps are')
for rate,n in ((16,20000),(20,100000),(23,800000)): print(f'  step 1/2^{rate}, {n:,} lessons:  rounded {learn("plain",rate,n)}   by chance {learn("chance",rate,n)}   fine {learn("fine",rate,n)}')
check('fine learns where rounding stands still',learn('fine',23,800000)<=2<50<learn('plain',23,800000)); sys.exit(bad>0)
