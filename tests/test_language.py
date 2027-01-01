import os,sys,time,random; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from af import *
here=os.path.dirname(os.path.abspath(__file__)); src=lambda f: open(os.path.join(here,'..','examples',f),encoding='utf8').read()
def check(name,ok,more=''): print('ok  ' if ok else 'FAIL',name,more); FAILS.append(not ok)
FAILS=[]
# learning
def ask(L):
    out=[]
    for n in range(4): L['n']=n; m=L.r.tr; L.start('guess'); L.go(); out.append(round(L['y'][0]/4096,2)); L.undo('guess',m)
    return out
L=read(src('learn.af'),trail=1<<22); born=list(L.m); before=ask(L); L=read(src('learn.af'),trail=1<<22); t=time.time(); L.start('live'); L.go(); t=time.time()-t; grown=list(L.m); mark=L.r.tr; ticks=L.r.ticks
A=read(src('learn.af'),trail=1<<22); A.start('live'); A.go(); after=ask(A); check('it learns',all(abs(a-b)<.1 for a,b in zip(after,[0,1,1,0])),f'before {before} after {after} in {t:.2f}s, {ticks} ticks')
check('a whole life of learning unlearnt to the last bit',L.undo('live') and list(L.m)==born,f'trail {mark} words')
K=read(src('learn.af'),trail=1<<22); K.start('live'); random.seed(3); cuts=0
while K.go(random.randint(1,200000)): K.save(here+'/tmp.life'); K=Life.wake(here+'/tmp.life'); cuts+=1
check('switched off and woken again and again, same grown mind',list(K.m)==grown,f'{cuts} times')
H=read(src('learn.af'),trail=1<<22); H.start('live'); H.go(123457); check('half-way, turned back',H.turn_back() and list(H.m)==born)
S=read(src('learn.af'),trail=1<<10); S.start('live'); S.go(); check('a short memory of the past says so honestly',list(S.m)==grown and not S.undo('live'))
# itself
L=read(src('self.af')); L.start('live'); L.go(); made=L['new']; check('sees itself, makes a piece, lives by it',L['kind']==OPS['INC'] and L['x']==12,f'x {L["x"]}; what it made reads:\n'+show(L,made)); check('the try that went too far was undone',L['x']==12)
# text -> pieces -> text
ok=True
for f in ('learn.af','self.af'):
    L=read(src(f)); head='\n'.join(l for l in src(f).split('\n') if l.startswith('cell ')); txt=head+'\n'+''.join(f'to {k}:\n{show(L,n)}\n' for k,n in L.names.items()); M=read(txt); ok&=M.names.keys()==L.names.keys() and all(show(M,M.names[k])==show(L,L.names[k]) for k in L.names) and M.shelf.n==L.shelf.n
check('written out and read in again, the same pieces',ok)
# never ending
E_=read('cell a\nto live:\n    while 1:\n        a += 1\n'); E_.start('live'); check('an endless piece hangs nothing',E_.go(10**6) and E_['a']>10**5,f"a {E_['a']}")
sp=read('cell a\ncell b = 1\nto live:\n    while a < 20000000:\n        a += 1\n        b = b * 3 + a\n'); t=time.time(); sp.start('live'); sp.go(); t=time.time()-t; print(f'speed {sp.r.ticks/t/1e6:.0f} million ticks a second | core', os.path.getsize(os.path.join(here,'..','core','alphaframer.c')),'bytes of source')
fl=read('cell W[262144]\ncell x[512] = 5\ncell y[512]\ncell n\nto live:\n    while n < 2000:\n        flow y += W * x >> 8\n        n += 1\n'); t=time.time(); fl.start('live'); fl.go(); t=time.time()-t; print(f'flow {262144*2000/t/1e9:.1f} billion links a second on one thread')
if os.path.exists(here+'/tmp.life'): os.remove(here+'/tmp.life')
sys.exit(any(FAILS))
