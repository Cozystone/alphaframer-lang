"""The runner without Python beside the one in Python: the same lives, the same words, the same cells.  python tests/test_run.py [RUNNER]"""
import os,sys,subprocess,tempfile,shutil,random,struct,zlib,time,urllib.request,urllib.error,re
here=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(here); sys.path.insert(0,ROOT); from af import *
D=tempfile.mkdtemp(); os.makedirs(D+'/in/sub'); bad=0; X='.exe' if os.name=='nt' else ''; R=D+'/afrun'+X
def check(n,ok,more=''): global bad; bad+=not ok; print('ok  ' if ok else 'FAIL',n,more)
r=subprocess.run(CC+['-O2','-w',ROOT+'/core/alphaframer.c',ROOT+'/core/native.c',ROOT+'/core/run.c','-o',R]+(WINLIBS if os.name=='nt' else ['-ldl','-pthread']),capture_output=True,text=True); check('it builds',not r.returncode,r.stderr[:300])
open(D+'/in/a.txt','w',encoding='utf8',newline='').write('가나 é🍎\nb\r\nend'); shutil.copy(ROOT+'/bench/short/mazes.txt',D+'/in'); open(D+'/secret','w').write('s'); open(D+'/in/bad.txt','wb').write(b'a\xff\xc3(\xed\xa0\x80\xf0\x9fz')
def both(name,text,put='',args=(),cells=True):
    f=f'{D}/{name}.af'; open(f,'w',encoding='utf8').write(text); L=read(text); L.save(f'{D}/{name}.c.life'); e=dict(os.environ,PYTHONUTF8='1')
    a=subprocess.run([sys.executable,ROOT+'/af.py','run',f,'--in',D+'/in',*args],input=put.encode(),capture_output=True,env=e); b=subprocess.run([R,f'{D}/{name}.c.life','--in',D+'/in',*args],input=put.encode(),capture_output=True)
    u,v=Life.wake(f+'.life'),Life.wake(f'{D}/{name}.c.life'); same=(a.stdout.replace(b'\r\n',b'\n') if os.name=='nt' else a.stdout)==b.stdout and a.returncode==b.returncode and (not cells or (list(u.m)==list(v.m) and u.r.ticks==v.r.ticks and u.r.tr==v.r.tr))
    hid=[(z,p,q) for z,(p,q) in enumerate(zip(u.m,v.m)) if p!=q][:6]; where=[hid]+[(k,u[k] if x[1] is None else [(z,p,q) for z,(p,q) in enumerate(zip(u[k],v[k])) if p!=q][:6]) for k,x in u.where.items() if u[k]!=v[k]][:5]; check(name,same,'' if same else f'{where}{u.r.ticks} {v.r.ticks} {u.r.tr} {v.r.tr}\n  Python {a.returncode} {a.stdout[:300]} {a.stderr[:300]}\n  runner {b.returncode} {b.stdout[:300]} {b.stderr[:300]}'); return v
T='use "text"\nuse "num"\ncell t[3000]\ncell out[3000]\n'
both('talk',T+'to live:\n    hear t\n    while t[0] >= 0:\n        say t, " has ", t[0], " letters, 첫 글자 ", t[1]\n        hear t\n',"안녕\n\nabc 🍎\r\nlast")
both('files',T+'to one(&p[]):\n    ask READ with p into t\n    say t[0]\n    if t[0] > 0:\n        say t\nto live:\n    one("a.txt")\n    one("a.txt\\n3")\n    one("bad.txt")\n    one("none")\n    one("../secret")\n    one("sub/../../secret")\n    one("/etc/passwd")\n    one("C:/Windows/win.ini")\n    one("sub")\n    one("")\n    ask WRITE with "sub/new.txt\\n가 b\\nc" into out\n    say out[0]\n    one("sub/new.txt")\n    ask LIST with "" into t\n    say t\n    ask LIST with "sub" into t\n    say t\n    ask WRITE with "../x\\ny" into out\n    say out[0]\n    ask WRITE with "nowhere" into out\n    say out[0]\n    let few[3]\n    ask READ with "a.txt" into few\n    say few[0], few[1], few[2]\n',args=('--allow','READ,WRITE,LIST'))
both('shut',T+'to live:\n    ask READ with "a.txt" into t\n    say t[0]\n    ask 99 with t into t\n    say t[0]\n    expect t[0] == 5\n')
both('deep',T+'to down(n):\n    down(n + 1)\nto live:\n    down(0)\n')
both('reckon',open(ROOT+'/bench/short/expr.af').read(),open(ROOT+'/bench/short/exprs.txt').read()); both('paths',open(ROOT+'/bench/short/path.af').read(),args=('--allow','READ')); both('melting',open(here+'/melt.af').read())
# one life, handed from one runner to the other in the middle of anything
t='cell x = 7\ncell n\ncell a[64]\nto live:\n    while n < 60000:\n        x = (x * 1103 + 12345) % 1000003\n        a[x % 64] += x\n        try:\n            a[n % 64] = 0\n        keep if x % 3\n        n += 1\n'; L=read(t); L.save(D+'/w.life'); L.do('live'); lot=random.Random(3); k=0
while True:
    M=Life.wake(D+'/w.life')
    if k and not M.r.top and not M.r.owe: break
    if k%2:
        if not k: M.start('live')
        M.go(lot.randrange(1,90000)); M.save(D+'/w.life')
    else: subprocess.run([R,D+'/w.life','--ticks',str(lot.randrange(1,90000))],capture_output=True)
    k+=1
check('one life, handed to and fro between the two runners',list(M.m)==list(L.m) and M.r.ticks==L.r.ticks and list(M.trail)==list(L.trail),f'{k} times')
# spoilt lives
d=open(D+'/w.life','rb').read(); crash=refused=0
for z in range(250):
    b=bytearray(d); 
    for _ in range(lot.choice((1,1,3,20))): b[lot.randrange(12,len(b) if z%2 else 700)]=lot.randrange(256)
    if z%5==4: b=b[:lot.randrange(len(b))]
    if len(b)>12: struct.pack_into('<I',b,8,zlib.crc32(bytes(b[12:])))
    open(D+'/s.life','wb').write(b); 
    if os.path.exists(D+'/s.life.before'): os.remove(D+'/s.life.before')
    c=subprocess.run([R,D+'/s.life','--ticks','200000'],capture_output=True,timeout=60,stdin=subprocess.DEVNULL); crash+=c.returncode not in(0,1,3); refused+=c.returncode==1 and b'woken' in c.stderr
check('spoilt lives: no crash',not crash,f'{crash} crashed, {refused} of 250 refused')
open(D+'/w.life','wb').write(d[:5000]); open(D+'/w.life.before','wb').write(d); c=subprocess.run([R,D+'/w.life','--ticks','1'],capture_output=True); check('a torn life: the one before it goes on',b'goes on' in c.stderr and c.returncode==0)
# a web page
W=T+'cell last[2]\nto live:\n    while 1:\n        ask SERVE into t\n        if t[0] > 0:\n            if text_begins(t, "GET /end"):\n                ask REPLY with "text/plain\\nbye" into last\n                give\n            if text_begins(t, "POST /go"):\n                ask REPLY with "go /a" into last\n            else:\n                out = "text/html\\n<p>가 ", t\n                ask REPLY with out into last\n'
def web(run):
    p=subprocess.Popen(run,stderr=subprocess.PIPE,cwd=D); port=int(re.search(rb':(\d+)/',p.stderr.readline())[1]); o=[]
    def get(path,data=None,**h):
        try: 
            with urllib.request.urlopen(urllib.request.Request(f'http://localhost:{port}{path}',data,headers=h),timeout=15) as r: return r.status,r.headers['Content-Type'],r.read().decode()
        except urllib.error.HTTPError as e: return e.code,'',e.read().decode()
    o+=[get('/x?y=1'),get('/p','가=나'.encode()),get('/go',b''),get('/x',**{'Sec-Fetch-Site':'cross-site'}),get('/x',Host='evil.example'),get('/end')]; p.wait(20); return [(a,b.replace(' ',''),c) for a,b,c in o],p.returncode
open(D+'/web.af','w',encoding='utf8').write(W); read(W).save(D+'/web.c.life'); os.environ['PYTHONUTF8']='1'; a=web([sys.executable,ROOT+'/af.py','run',D+'/web.af','--allow','SERVE,REPLY']); b=web([R,D+'/web.c.life','--allow','SERVE,REPLY']); check('a web page, strangers refused',a==b and b[0][3][0]==403 and b[0][4][0]==403,'' if a==b else f'{a}\n{b}')
# screen, sound, ear and eye by the same page
S='cell t[20000]\ncell got\nto live:\n    let mark[6] = 5 1 9 9 255 0\n    ask SCREEN with mark into t\n    let tone[4] = 3 8000 5 -5\n    ask SOUND with tone into t\n    while got < 3:\n        ask EAR into t\n        if t[0] > 0:\n            got = got | (t[0] == 3 and t[3] == -7)\n        ask EYE into t\n        if t[0] > 0:\n            got = got | 2 * (t[0] == 4 and t[1] == 2 and t[4] == 0xffffff)\n        ask CLOCK with t[0:1] into t\n    say "heard and seen"\n'
S=S.replace('ask CLOCK with t[0:1] into t','ask TOUCH into t')
def page(run):
    p=subprocess.Popen(run,stderr=subprocess.PIPE,stdout=subprocess.PIPE,cwd=D); port=int(re.search(rb':(\d+)/',p.stderr.readline())[1]); g=lambda path,data=None: urllib.request.urlopen(f'http://localhost:{port}{path}',data,timeout=15).read(); time.sleep(.3)
    o=[zlib.crc32(g('/')),g('/drawn?0').replace(b' ',b''),g('/ear',struct.pack('<3i',1,2,-7)),g('/eye',struct.pack('<4i',2,1,5,0xffffff))]; return o,p.communicate(timeout=30)[0].replace(b'\r\n',b'\n'),p.returncode
open(D+'/scr.af','w').write(S); read(S).save(D+'/scr.c.life'); al='SCREEN,SOUND,EAR,EYE,TOUCH'; a=page([sys.executable,ROOT+'/af.py','run',D+'/scr.af','--allow',al]); b=page([R,D+'/scr.c.life','--allow',al]); check('screen, sound, ear, eye',a==b and b[1]==b'heard and seen\n',f'{b[0][1]}' if a==b else f'{a}\n{b}')
# one program
p=D+'/made'+X; open(D+'/mk.af','w').write(t+'    say n, " ", x\n'); m=subprocess.run([sys.executable,ROOT+'/af.py','make',D+'/mk.af','-o',p],capture_output=True,text=True); c=subprocess.run([p],cwd=D,capture_output=True); M=Life.wake(D+'/mk.life') if os.path.exists(D+'/mk.life') else None; N=read(t+'    say n, " ", x\n'); N.do('live'); check('made into one program: the same life',M is not None and c.returncode==0 and list(M.m)==list(N.m) and M.r.ticks==N.r.ticks,m.stdout.split('bytes')[0][-12:]+'bytes '+m.stderr[-300:]+c.stderr.decode()[-200:])
shutil.rmtree(D,ignore_errors=True); sys.exit(bad>0)
