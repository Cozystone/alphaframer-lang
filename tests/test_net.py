"""The net, the letters and the window, without Python: the runner beside the doors in Python.  Nothing leaves this machine.  python tests/test_net.py"""
import os,sys,subprocess,tempfile,threading,json,time,ctypes; from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
here=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(here); sys.path.insert(0,ROOT); from af import *
D=tempfile.mkdtemp(); bad=0; R=D+'/afrun'+('.exe' if os.name=='nt' else '')
def check(n,ok,more=''): global bad; bad+=not ok; print('ok  ' if ok else 'FAIL',n,more)
r=subprocess.run(CC+['-O2','-w',*(ROOT+'/core/'+x+'.c' for x in('alphaframer','native','run')),'-o',R]+(WINLIBS if os.name=='nt' else ['-ldl','-pthread']),capture_output=True,text=True); check('it builds',not r.returncode,r.stderr[:300])
BIG='가나다 é🍎\n'*300; seen=[]
class H(BaseHTTPRequestHandler):
    def log_message(h,*a): pass
    def do_GET(h):
        seen.append(h.path); c,b,x=200,b'',{}
        if h.path.startswith('/hello'): b='안녕, '.encode()+h.path.encode()
        elif h.path=='/big': b=BIG.encode()
        elif h.path=='/go': c,x=302,{'Location':'/hello'}
        elif h.path=='/away': c,x=302,{'Location':f'http://localhost:{P}/hello'}
        elif h.path=='/round': c,x=302,{'Location':'/round'}
        elif h.path=='/none': c,b=404,b'no'
        h.send_response(c); [h.send_header(*z) for z in x.items()]; h.send_header('Content-Length',str(len(b))); h.end_headers(); h.wfile.write(b)
S=ThreadingHTTPServer(('127.0.0.1',0),H); P=S.server_port; threading.Thread(target=S.serve_forever,daemon=True).start()
HEAD='use "text"\ncell t[3000]\n'; n=[0]
def two(text,args):
    n[0]+=1; o=[]
    for k in(0,1):
        f=f'{D}/p{n[0]}_{k}.af'; open(f,'w',encoding='utf8').write(text)
        if k: read(text).save(f+'.life'); c=[R,f+'.life']
        else: c=[sys.executable,ROOT+'/af.py','run',f]
        r=subprocess.run(c+args,capture_output=True,env=dict(os.environ,PYTHONUTF8='1'),timeout=90,stdin=subprocess.DEVNULL); o.append(r.stdout.decode().replace('\r\n','\n'))
    return o
def fetch(u,args=()): return two(HEAD+f'to live:\n    ask FETCH with "{u}" into t\n    say t[0]\n    if t[0] > 0:\n        say t\n',['--allow','FETCH',*args])
for name,u,a in(('a page','/hello',()),('words after ?','/hello?a=1&b=%20x#part',()),('more than the row can hold','/big',()),('sent on','/go',()),('sent on, round and round','/round',()),('not there','/none',())):
    x,y=fetch(f'http://127.0.0.1:{P}{u}',a); check(name,x==y and len(x)>1,repr(y[:60]) if x==y else repr((x[:80],y[:80])))
for name,u in(('a host not allowed',f'http://localhost:{P}/hello'),('sent on to a host not allowed',f'http://127.0.0.1:{P}/away'),('a name before the host',f'http://127.0.0.1@localhost:{P}/hello'),('another kind of address','file:///etc/hosts'),('nobody there','http://127.0.0.1:9/')):
    k=len([z for z in seen if z=='/hello']); x,y=fetch(u,('--hosts','127.0.0.1')); check(name,x==y=='-1\n' and len([z for z in seen if z=='/hello'])==k,repr((x[:40],y[:40])))
x,y=two(HEAD+f'to live:\n    ask FETCH with "http://127.0.0.1:{P}/hello" into t\n    say t[0]\n',[]); check('the door shut',x==y,repr(y))
# letters between four lives, two in each runner
M=D+'/mail'; send='cell t[40]\ncell out[9]\nto live:\n    ask POST with "{to}\\nhi {me}" into out\n    say out[0]\n'; take='use "text"\ncell t[60]\nto live:\n    ask MAIL into t\n    while t[0] >= 0:\n        say t\n        ask MAIL into t\n'
def one(k,text,name):
    n[0]+=1; f=f'{D}/m{n[0]}.af'; open(f,'w',encoding='utf8').write(text)
    if k: read(text).save(f+'.life')
    return subprocess.run(([R,f+'.life'] if k else [sys.executable,ROOT+'/af.py','run',f])+['--allow','POST,MAIL','--mail',M,'--name',name],capture_output=True,env=dict(os.environ,PYTHONUTF8='1'),timeout=60,stdin=subprocess.DEVNULL).stdout.decode().replace('\r\n','\n')
for a in(0,1):
    for b in(0,1):
        s=[one(a,send.format(to='bo',me='1'),'al'),one(1-a,send.format(to='bo',me='2'),'cy')]; g=one(b,take,'bo'); check(f'letters from {"PC"[a]} and {"PC"[1-a]} to {"PC"[b]}',s==['1\n','1\n'] and g=='al\nhi 1\ncy\nhi 2\n',repr((s,g))); 
x=[one(k,send.format(to='../x',me='1'),'al') for k in(0,1)]; check('a name that leads elsewhere',x[0]==x[1]!='1\n' and not os.path.exists(D+'/x'),repr(x))
if os.name=='nt':      # the window: looked at, pressed, typed into and closed from outside; the picture is asked of the window itself, so nothing else on the screen is seen
    V=ctypes.c_void_p; u=ctypes.WinDLL('user32'); g=ctypes.WinDLL('gdi32'); u.SetProcessDPIAware(); u.FindWindowExW.restype=u.GetDC.restype=V; u.FindWindowExW.argtypes=[V,V,ctypes.c_wchar_p,ctypes.c_wchar_p]; u.GetDC.argtypes=[V]; u.PostMessageW.argtypes=[V,ctypes.c_uint,ctypes.c_size_t,ctypes.c_ssize_t]; g.GetPixel.argtypes=[V,ctypes.c_int,ctypes.c_int]; g.GetPixel.restype=ctypes.c_uint32; u.PrintWindow.argtypes=[V,V,ctypes.c_uint]; g.CreateCompatibleDC.argtypes=[V]; g.CreateCompatibleDC.restype=V; g.CreateCompatibleBitmap.argtypes=[V,ctypes.c_int,ctypes.c_int]; g.CreateCompatibleBitmap.restype=V; g.SelectObject.argtypes=[V,V]; u.GetWindowThreadProcessId.argtypes=[V,V]; u.ClientToScreen.argtypes=[V,V]; u.GetClientRect.argtypes=[V,V]
    f=D+'/win.life'; read("""cell t[9]
cell a[9]
to live:
    let m[23] = 22 1 320 240 1056816 2 10 20 100 50 16744448 3 200 120 40 65280 4 0 230 319 230 5 16777215
    ask SCREEN with m into a
    say "drawn ", a[0]
    while 1:
        ask TOUCH into t
        if t[0] > 0:
            say t[1], " ", t[2], " ", t[3]
            if t[1] == 4 and t[2] == 113:
                leave
        ask CLOCK into a
""").save(f); p=subprocess.Popen([R,f,'--window','--allow','SCREEN,TOUCH'],stdout=subprocess.PIPE,stderr=subprocess.PIPE); h=None
    for _ in range(80):
        time.sleep(.1); z=None
        while 1:
            z=u.FindWindowExW(None,z,'Alphaframer',None); q=ctypes.c_uint32()
            if not z: break
            u.GetWindowThreadProcessId(z,ctypes.byref(q))
            if q.value==p.pid: h=z
            if h: break
        if h: break
    time.sleep(.5); r4=(ctypes.c_long*4)(); u.GetClientRect(h,r4); w_,h_=r4[2],r4[3]; dc=u.GetDC(h); md=g.CreateCompatibleDC(dc); bm=g.CreateCompatibleBitmap(dc,w_,h_); g.SelectObject(md,bm); u.PrintWindow(h,md,3); z=min(w_/320,h_/240); ox,oy=(w_-320*z)/2,(h_-240*z)/2
    at=lambda x,y: (lambda v:(v&255)<<16|v&0xff00|v>>16)(g.GetPixel(md,int(ox+(x+.5)*z),int(oy+(y+.5)*z))); got=[at(*q) for q in((300,10),(50,40),(200,120),(165,120),(200,175),(150,230))]; check('a true window, and what is in it',got==[1056816,16744448,65280,65280,1056816,16777215],str([hex(v) for v in got])+f' {w_}x{h_}')
    pos=lambda x,y: int(oy+(y+.5)*z)<<16|int(ox+(x+.5)*z); u.PostMessageW(h,0x201,1,pos(50,40)); u.PostMessageW(h,0x200,1,pos(60,45)); u.PostMessageW(h,0x202,0,pos(60,45)); u.PostMessageW(h,0x200,0,pos(99,99)); u.PostMessageW(h,0x102,ord('q'),0); o=p.communicate(timeout=20)[0].decode().replace('\r\n','\n'); check('pressed, moved, let go, a key',o=='drawn 1\n1 50 40\n3 60 45\n2 60 45\n4 113 0\n' and p.returncode==0,repr(o))
    p=subprocess.Popen([R,f,'--window','--allow','SCREEN,TOUCH'],stdout=subprocess.PIPE,stderr=subprocess.PIPE); time.sleep(1.5); z=None
    while 1:
        z=u.FindWindowExW(None,z,'Alphaframer',None); q=ctypes.c_uint32()
        if not z: break
        u.GetWindowThreadProcessId(z,ctypes.byref(q))
        if q.value==p.pid: u.PostMessageW(z,0x10,0,0); break
    try: p.communicate(timeout=10); ok=Life.wake(f) is not None
    except subprocess.TimeoutExpired: p.kill(); ok=False
    check('closed: the life is kept and wakes again',ok)
sys.exit(bad>0)
