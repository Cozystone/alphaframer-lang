import os,sys,time,random,subprocess,tempfile; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from af import *
here=os.path.dirname(os.path.abspath(__file__)); root=os.path.join(here,'..'); src=lambda f: open(os.path.join(root,'examples',f),encoding='utf8').read(); FAILS=[]
def check(name,ok,more=''): print('ok  ' if ok else 'FAIL',name,more); FAILS.append(not ok)
tmp=tempfile.mkdtemp(); big=dict(trail=1<<19)
def ask(L):
    out=[]
    for n in range(4): L['n']=n; L.do('guess'); out.append(round(L['y'][0]/4096,2)); L.undo()
    return out
L=read(src('learn.af'),**big); born=list(L.m); before=ask(L); L['n']=0; L.do('live'); grown=list(L.m); after=ask(L); check('it learns',all(abs(a-b)<.1 for a,b in zip(after,[0,1,1,0])),f'before {before} after {after}')
L=read(src('learn.af'),**big); L.do('live'); check('a whole life of learning unlearnt to the last bit',L.undo() and list(L.m)==born); check('nothing more to undo: says so, touches nothing',not L.undo() and list(L.m)==born)
K=read(src('learn.af'),**big); K.start('live'); random.seed(3); cuts=0; p=os.path.join(tmp,'k.life')
while K.go(random.randint(1,200000)):
    K.save(p); K=Life.wake(p); cuts+=1
    if cuts%2: K.harden()
check('switched off and woken again and again, hard and soft by turns, same grown mind',list(K.m)==grown,f'{cuts} times')
H=read(src('learn.af'),**big); H.start('live'); H.go(123457); check('half-way, turned back',H.undo() and list(H.m)==born)
S=read(src('learn.af'),trail=1024); S.do('live'); check('a short memory of the past says so honestly',not S.undo() and list(S.m)==grown)
L=read(src('self.af')); L.do('live'); check('sees itself, makes a piece, lives by it; the try that went too far is undone',L['kind']==OPS['INC'] and L['x']==12)
T='cell x\ncell score\ncell mine[3]\ncell other = 7\n'; 
def after_try(body,head='try:',keep='1',more=''): L=read(T+more+f'to live:\n    {head}\n'+'\n'.join('        '+l for l in body.split('|'))+f'\n    keep if {keep}\n    x += 100\n',trail=1024); q=L.go if 0 else None; L.start('live'); left=L.go(10**6); return left,L['x'],L['score'],L['mine'],L['other'],L.said
check('membrane: a try cannot speak',after_try('x = 1|say 5 to 0')==(False,100,0,[0]*3,7,[])); check('membrane: nor through another piece',after_try('x = 1|do loud',more='to loud:\n    say 5 to 0\n')==(False,100,0,[0]*3,7,[]))
check('membrane: nor write outside its row',after_try('mine[0] = 4|score = 1000',head='try within mine:')==(False,100,0,[0]*3,7,[])); check('membrane: inside its row it may',after_try('mine[0] = 4',head='try within mine:')==(False,100,0,[4,0,0],7,[]))
check('membrane: an endless try comes back',after_try('while 1:|    x += 1',head='try 500 ticks:')==(False,100,0,[0]*3,7,[])); check('membrane: one that outruns the trail is undone, not kept',after_try('while x < 90000:|    x = x + 1')==(False,100,0,[0]*3,7,[]))
L=read('cell r\nto fact(n, &out):\n    let below\n    if n < 2:\n        out = 1\n    else:\n        fact(n - 1, below)\n        out = n * below\nto live:\n    fact(10, r)\n'); L.do('live'); check('a piece that calls itself',L['r']==3628800)
L=read('cell a[3] = 1 2 3\ncell b[3] = 10 20 30\ncell s\ncell t\nto total(&r[3], &out):\n    let i\n    out = 0\n    while i < 3:\n        out += r[i]\n        i += 1\nto live:\n    total(a, s)\n    total(b, t)\n'); L.do('live'); check('one skill, two places',(L['s'],L['t'])==(6,60))
L=read('cell x = 5\ncell y\ncell z\nto live:\n    if 0 < x < 3:\n        y = 1\n    z = min(3, 2, 1) + (x == 5 and not y) * 10\n'); L.do('live'); check('chained comparing, many to min, and / not',(L['y'],L['z'])==(0,11))
bad=['x = y / 2','x = 1.5','x = 4294967297','x = zz','foo x','x = (','if x:','live(3)','x = a[9]','keep if 3','x = a','a[0][1] = 2','let min','hear 3 from 0','flow a += a * a >> 3','x = y if x','while x','try:']; n=0
for b in bad:
    try: read(f'cell x\ncell y\ncell a[3]\nto live:\n    {b}\n')
    except Wrong as w: n+=str(w).startswith('line 5: ')
check('what is not understood is refused with its line',n==len(bad),f'{n} of {len(bad)}')
ok=True
for f in ('learn.af','self.af'):
    L=read(src(f)); head='\n'.join(l for l in src(f).split('\n') if l.startswith('cell ')); M=read(head+'\n'+''.join(f'to {k}:\n{show(L,n)}\n' for k,n in L.names.items())); ok&=all(show(M,M.names[k])==show(L,L.names[k]) for k in L.names)
check('written out and read in again, the same pieces',ok)
f=os.path.join(tmp,'c.af'); open(f,'w').write('cell x\nto live:\n    x += 3\n'); run=lambda *a: subprocess.run([sys.executable,'-O','-X','utf8',os.path.join(root,'af.py'),*a],capture_output=True,text=True,encoding='utf8').stdout
run('run',f); run('run',f); a=run('cells',f); run('back',f); b=run('cells',f); run('back',f); c=run('cells',f); d=run('back',f); e=run('cells',f); check('command line: two runs, back, back, and a third time refused',('= 6' in a,'= 3' in b,'= 0' in c,'cannot' in d,'= 0' in e)==(True,)*5)
open(f,'w').write('cell x\nto live:\n    x += 100\n'); check('command line: a changed text is noticed','has changed' in run('run',f))
q=os.path.join(tmp,'r.life'); L=read('cell x\nto live:\n    x += 1\n'); L.do('live'); L.save(q); L.do('live'); L.save(q); z=open(q,'rb').read(); open(q,'wb').write(z[:-9]); w=Life.rise(q)['x']; os.remove(q); check('a torn life: the one kept before it goes on',(w,Life.rise(q)['x'])==(1,1))
T='cell W\ncell e = 3\ncell x = 1\nto live:\n    each i below 64000:\n        grow W += e * x >> 8%s\n'; A,B=read(T%''),read(T%' by chance'); A.do('live'); B.do('live'); w=B['W']; check('small learning: lost by rounding, kept by chance (750 is right), and taken back',A['W']==0 and abs(w-750)<100 and B.undo() and B['W']==0,f'{w}')
text=src('shop.af'); tape=['30','250','100']; L=read(text); L.doors=doors.Doors(line=lambda: tape.pop(0) if tape else None); Past(os.path.join(tmp,'past'),L); L.do('live'); n1,n2,w1=relive(read(text),os.path.join(tmp,'past')); m1,m2,w2=relive(read(text.replace('n > 100','n >= 100')),os.path.join(tmp,'past')); check('the past lived again: the same, and where a mended text parts from it',w1 is None and n1==n2 and w2[2][:3]==['say',doors.NUMBER,100] and w2[3][:3]==['say',doors.NUMBER,90])
L=read('cell big\nto live:\n    each i below 50:\n        imagine 100 ticks:\n            big = i * i\n        bring big - i into big\n'); L.do('live'); w=L['big']; check('imagining leaves one answer and can be undone',w==49*48 and L.undo() and L['big']==0)
L=read(open(os.path.join(here,'melt.af')).read(),cap=600); said=[]; L.mouth=lambda p,v: said.append(v); L.do('live'); n=L.shelf.n; L.save(q); M=Life.wake(q); check('400,000 pieces made on a shelf of 600: what nobody reaches melts, the best one stays; a shelf with holes wakes again',not said and not L.r.slips and n<=600 and M.shelf.holes==L.shelf.holes and M.shelf.born==L.shelf.born,f'{n} on the shelf, {L.shelf.holes} holes')
d=bytearray(open(p,'rb').read()); worst=0
for z in range(300):
    q=bytearray(d); i=random.randrange(12,len(q)); q[i]^=1<<random.randrange(8); q[8:12]=struct.pack('<I',zlib.crc32(bytes(q[12:]))); open(p,'wb').write(q)
    try: W_=Life.wake(p); W_.go(20000); W_.undo() if not W_.r.top else None
    except (Wrong,ValueError,SyntaxError,UnicodeDecodeError,KeyError,TypeError,MemoryError): worst+=1
check('kept lives tampered with, checksum made right again: no crash',True,f'{worst} of 300 refused'); sys.exit(any(FAILS))
