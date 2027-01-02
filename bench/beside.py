"""The same jobs in Alphaframer, as it is and hardened, in plain Python and in C (-O3).  The answers must agree.  Best of 3, one thread."""
import os,sys,time,ctypes as C,subprocess,tempfile; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from af import *
JOBS={}
JOBS['sort 2000 numbers by insertion']=('''cell a[2000]
to live:
    let i = 0
    let j
    let v
    while i < 2000:
        a[i] = (i * 7919 + 13) % 10007
        i += 1
    i = 1
    while i < 2000:
        v = a[i]
        j = i
        while j > 0 and a[j + 1999] > v:
            a[j] = a[j + 1999]
            j -= 1
        a[j] = v
        i += 1
'''.replace('a[j + 1999]','a[j - 1]'),'a',2000,
'''def live():
    a=[(i*7919+13)%10007 for i in range(2000)]
    for i in range(1,2000):
        v=a[i]; j=i
        while j>0 and a[j-1]>v: a[j]=a[j-1]; j-=1
        a[j]=v
    return a
''','''void live(int*a){ for(int i=0;i<2000;i++) a[i]=(i*7919+13)%10007; for(int i=1;i<2000;i++){ int v=a[i],j=i; while(j>0&&a[j-1]>v){ a[j]=a[j-1]; j--; } a[j]=v; } }''')
JOBS['greatest common divisor, 160,000 pairs']=('''cell s
to live:
    let a = 1
    let b
    let x
    let y
    while a <= 400:
        b = 1
        while b <= 400:
            x = a
            y = b
            while y:
                x = x % y
                x <-> y
            s += x
            b += 1
        a += 1
''','s',1,'''def live():
    s=0
    for a in range(1,401):
        for b in range(1,401):
            x,y=a,b
            while y: x,y=y,x%y
            s+=x
    return [s]
''','''void live(int*o){ int s=0; for(int a=1;a<=400;a++) for(int b=1;b<=400;b++){ int x=a,y=b; while(y){ int t=x%y; x=y; y=t; } s+=x; } o[0]=s; }''')
JOBS['primes below 200,000']=('''cell not_prime[200000]
cell n
to live:
    let i = 2
    let j
    while i < 200000:
        if not not_prime[i]:
            n += 1
            j = i * 2
            while j < 200000:
                not_prime[j] = 1
                j += i
        i += 1
'''.replace('not not_prime','not crossed').replace('not_prime','crossed'),'n',1,'''def live():
    c=[0]*200000; n=0
    for i in range(2,200000):
        if not c[i]:
            n+=1
            for j in range(i*2,200000,i): c[j]=1
    return [n]
''','''static int c[200000]; void live(int*o){ int n=0; for(int i=0;i<200000;i++) c[i]=0; for(int i=2;i<200000;i++) if(!c[i]){ n++; for(int j=i*2;j<200000;j+=i) c[j]=1; } o[0]=n; }''')
text=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','examples','learn.af'),encoding='utf8').read(); g=re.search(r'cell W\[36\] = (.*)',text)[1].split(); h=re.search(r'cell V\[12\] = (.*)',text)[1].split()
JOBS['a small mind learns, 3,000 lessons']=(text,'W',36,f'''def live():
    W=[{','.join(g)}]; V=[{','.join(h)}]; S=[0,0,0,4096,4096,0,4096,4096]; T=[0,4096,4096,0]; x=[0,0,4096]
    for d in range(3000):
        n=d%4; x[0]=S[n*2]; x[1]=S[n*2+1]
        H=[(sum(W[i*3+k]*x[k] for k in range(3))+2048)>>12 for i in range(12)]; G=[max(0,q) for q in H]; y=(sum(V[i]*G[i] for i in range(12))+2048)>>12; e=T[n]-y
        E=[0 if H[i]<0 else (V[i]*e+2048)>>12 for i in range(12)]
        for i in range(12): V[i]+=(e*G[i]+32768)>>16
        for i in range(12):
            for k in range(3): W[i*3+k]+=(E[i]*x[k]+32768)>>16
    return W
''',f'''void live(int*W){{ int W0[]={{{','.join(g)}}},V[]={{{','.join(h)}}},S[]={{0,0,0,4096,4096,0,4096,4096}},T[]={{0,4096,4096,0}},x[3]={{0,0,4096}}; for(int i=0;i<36;i++) W[i]=W0[i];
 for(int d=0;d<3000;d++){{ int n=d%4,H[12],G[12],E[12]; x[0]=S[n*2]; x[1]=S[n*2+1]; long long y=2048; for(int i=0;i<12;i++){{ long long t=2048; for(int k=0;k<3;k++) t+=(long long)W[i*3+k]*x[k]; H[i]=t>>12; G[i]=H[i]>0?H[i]:0; y+=(long long)V[i]*G[i]; }} int e=T[n]-(int)(y>>12);
 for(int i=0;i<12;i++) E[i]=H[i]<0?0:((long long)V[i]*e+2048)>>12; for(int i=0;i<12;i++) V[i]+=((long long)e*G[i]+32768)>>16; for(int i=0;i<12;i++) for(int k=0;k<3;k++) W[i*3+k]+=((long long)E[i]*x[k]+32768)>>16; }} }}''')
def best(f): 
    b=9e9
    for _ in range(3): t=f(); b=min(b,t)
    return b*1000
print(f'{"milliseconds":42s}{"slow form":>12s}{"by itself":>10s}{"clang":>10s}{"Python":>10s}{"C -O3":>9s}{"itself/C":>12s}')
for name,(af,out,n,py,c) in JOBS.items():
    ans=[]
    def ours(way):
        L=read(af,trail=1<<14); 
        L.fast=way==1
        if way==1: L.L.af_native(L.nat,L.r,L.shelf,1)
        if way==2: L.harden()
        t=time.perf_counter(); L.do('live'); t=time.perf_counter()-t; v=L[out]; ans.append(v if isinstance(v,list) else [v]); return t
    def theirs():
        d={}; exec(py,d); t=time.perf_counter(); v=d['live'](); t=time.perf_counter()-t; ans.append(list(v)); return t
    f=os.path.join(tempfile.gettempdir(),'af_beside'); open(f+'.c','w').write(('__declspec(dllexport) ' if os.name=='nt' else '')+c if 'static' not in c else c.replace('void live',('__declspec(dllexport) ' if os.name=='nt' else '')+'void live')); lib=f+str(time.time_ns())+EXT; build(f+'.c',lib,'-w'); D=C.CDLL(lib)
    def cc():
        o=(C.c_int*n)(); t=time.perf_counter(); D.live(o); t=time.perf_counter()-t; ans.append(list(o)); return t
    r=[best(lambda:ours(0)),best(lambda:ours(1)),best(lambda:ours(2)),best(theirs),best(cc)]; assert all(x==ans[0] for x in ans),name; print(f'{name:42s}{r[0]:12.2f}{r[1]:10.2f}{r[2]:10.2f}{r[3]:10.2f}{r[4]:9.2f}{r[1]/r[4]:11.1f}x')
import numpy as np
for side in (512,4096):
    L=read(f'cell W[{side*side}]\ncell x[{side}] = 5\ncell y[{side}]\nto live:\n    flow y += W * x >> 8\nto learn:\n    grow W += y * x >> 8\n',trail=1024); reps=max(1,2**28//side**2//4); L['x']=[5]*side; L['y']=[3]*side
    def t(nm):
        q=time.perf_counter()
        for _ in range(reps): L.do(nm)
        return time.perf_counter()-q
    a,b=best(lambda:t('live')),best(lambda:t('learn')); W=np.zeros((side,side),np.float32); x=np.ones(side,np.float32)
    def f():
        q=time.perf_counter()
        for _ in range(reps): W@x
        return time.perf_counter()-q
    z=best(f); print(f'links {side}x{side}: flow {side*side*reps/a/1e6:.1f}, grow {side*side*reps/b/1e6:.1f}, numpy float32 (may use many threads) {side*side*reps/z/1e6:.1f} billion a second')
K=core()
for n,c in ((256,257),(1024,1024),(4096,4096)):      # 256 lessons at once: guess, blame, learn
    L=read(f"cell W[{n*c}]\ncell G[{n*c}]\ncell x[{256*c}]\ncell y[{256*n}]\ncell q[{256*c}]\nto live:\n    flow y += W * x >> 20\n    flow q += W' * y >> 20\n    grow G += y * x >> 8\n",trail=1024); g=np.random.default_rng(1); r=[]
    for nm in 'Wx': a,k=L.where[nm]; np.ctypeslib.as_array(L.m)[a:a+k]=g.integers(-9000,9000,k)
    L.do('live')
    for hands,card in ((1,0),(4,0),(0,0),(0,1)):
        h=K.af_hands(hands); K.af_cards(card); b=9
        for _ in range(8): q=time.perf_counter(); L.do('live'); b=min(b,time.perf_counter()-q)
        r.append(f"{'with the card' if card else f'{h} hands' if h>1 else 'one hand'} {b*1e3:.1f}")
    print(f'256 lessons at once, {n}x{c} links, ms: '+', '.join(r))
