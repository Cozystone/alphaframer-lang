"""The doors of a life to the world.  A question goes out as a row of numbers, an answer comes back as one: first how many, then they.
A text is such a row too: how many letters, then the letters.  Answers below 0: -1 it did not work, -2 the door is shut, -3 there was more than the row can hold (the row is full of the beginning).
Only TALK, CLOCK and CHANCE stand open by themselves.  The rest is opened by whoever runs the life, never by the life."""
import json,os,secrets,sys,threading,time,urllib.request
from collections import deque
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
EXPECT,NUMBER,LETTER,SIDE=-1,-2,-3,-4; WHOLE={'TALK','READ','LIST','FETCH','SERVE','MAIL','EYE'}
DOORS=dict(TALK=1,READ=2,WRITE=3,LIST=4,CLOCK=5,CHANCE=6,FETCH=7,SERVE=8,REPLY=9,SCREEN=10,TOUCH=11,POST=12,MAIL=13,BODY=14,SOUND=15,EAR=16,EYE=17); WHICH={v:k for k,v in DOORS.items()}
OPEN={'TALK','CLOCK','CHANCE'}; BIG=1<<24
def letters(q): n=q[0] if q else 0; return ''.join(chr(c) if 0<=c<0x110000 and not 0xd800<=c<0xe000 else '\ufffd' for c in q[1:1+max(0,n)])
def numbers(t): return [ord(c) for c in t]
class Doors:
    def __init__(s,allow=(),root='.',out=None,line=None,port=0,hosts=(),mail=None,name=None,body=None):
        s.allow=OPEN|set(allow); s.root=os.path.realpath(root); s.out=out; s.line=line or (lambda: None); s.hosts=set(hosts); s.port=port; s.mail,s.name,s.body=mail,name,body
        s.told=set(); s.heard=''; s.web=None; s.asked=deque(); s.now=None; s.drawn=(0,'[]'); s.sounds=[]; s.heard2={'/ear':[],'/eye':[]}; s.touched=deque(maxlen=256); s.lock=threading.Condition()
        bad=s.allow-set(DOORS)
        if bad: raise ValueError(f'there is no door {", ".join(sorted(bad))}; there are {", ".join(DOORS)}')
    def write(s,t):
        if s.out: s.out(t)
        else: s.heard=(s.heard+t)[-BIG:]
    def ask(s,door,q,a,na):
        k=WHICH.get(door)
        if k not in s.allow:
            if k not in s.told: s.told.add(k); print(f'(the door {k or door} is shut; whoever runs this life can open it with --allow {k})' if k else f'(there is no door {door})',file=sys.stderr)
            return -2
        try: v=getattr(s,'_'+k)(q,na)
        except (OSError,ValueError,UnicodeError): return -1
        if v is None: return -1
        n=min(len(v),na)
        for i in range(n): a[i]=((int(v[i])+2**31)&0xffffffff)-2**31
        return -3 if k in WHOLE and len(v)>na>0 else n
    # ---- people
    def _TALK(s,q,na):
        if q: s.write(letters(q)); return []
        l=s.line(); return None if l is None else numbers(l)
    def _CLOCK(s,q,na):      # a question of one number: first wait so many thousandths of a second, at most one second
        time.sleep(min(max(q[0] if q else 0,0),1000)/1000); t=time.time(); l=time.localtime(t); return [int(t),int(t*1000)%1000,l.tm_year,l.tm_mon,l.tm_mday,l.tm_hour,l.tm_min,l.tm_sec]
    def _CHANCE(s,q,na): return [secrets.randbits(32) for _ in range(min(na,4096))]
    # ---- files, only inside the one folder that was given
    def path(s,t):
        p=os.path.realpath(os.path.join(s.root,t)); 
        if os.path.commonpath([p,s.root])!=s.root: raise ValueError('outside')
        return p
    def _READ(s,q,na):      # PATH, or PATH newline FROM
        p,_,at=letters(q).partition('\n'); f=s.path(p)
        if os.path.getsize(f)>BIG: return None
        return numbers(open(f,encoding='utf8',errors='replace',newline='').read()[int(at or 0):][:na+1])
    def _WRITE(s,q,na):     # PATH newline WHAT; written whole or not at all
        p,nl,t=letters(q).partition('\n'); f=s.path(p)
        if f==s.root or not nl: return None
        with open(f+'.new','w',encoding='utf8',newline='') as o: o.write(t)
        os.replace(f+'.new',f); return [1]
    def _LIST(s,q,na): return numbers('\n'.join(sorted(os.listdir(s.path(letters(q)))))[:na+1])
    # ---- the net
    def _FETCH(s,q,na):
        u=letters(q); p=urlsplit(u)
        if p.scheme not in('http','https') or (s.hosts and p.hostname not in s.hosts): return None
        keep=s.hosts
        class Stay(urllib.request.HTTPRedirectHandler):
            def redirect_request(r,req,fp,code,msg,h,new):
                if keep and urlsplit(new).hostname not in keep: return None
                return super().redirect_request(req,fp,code,msg,h,new)
        with urllib.request.build_opener(Stay).open(urllib.request.Request(u,headers={'User-Agent':'alphaframer'}),timeout=20) as r: return numbers(r.read(BIG).decode('utf8','replace')[:na+1])
    def open_web(s):
        if s.web: return
        D=s
        class H(BaseHTTPRequestHandler):
            def log_message(h,*a): pass
            def give(h,code,kind,t):
                b=t.encode('utf8','replace'); h.send_response(code); h.send_header('Content-Type',kind+'; charset=utf-8'); h.send_header('Content-Length',str(len(b))); h.send_header('X-Content-Type-Options','nosniff'); h.end_headers(); h.wfile.write(b)
            def both(h):
                if (h.headers.get('Host') or '').rsplit(':',1)[0] not in('localhost','127.0.0.1') or h.headers.get('Sec-Fetch-Site','same-origin') not in('same-origin','none'): return h.give(403,'text/plain','only from this machine')
                n=int(h.headers.get('Content-Length') or 0)
                if not 0<=n<=1<<20: return h.give(413,'text/plain','too much')
                body=h.rfile.read(n)
                if h.command=='POST' and h.path in D.heard2 and 'SCREEN' in D.allow:
                    if h.path[1:].upper() in D.allow:
                        v=list(memoryview(body[:n&~3]).cast('i'))
                        with D.lock: D.heard2[h.path]=v if h.path=='/eye' else (D.heard2['/ear']+v)[-(1<<20):]
                    return h.give(200,'text/plain','')
                body=body.decode('utf8','replace')
                if 'SCREEN' in D.allow:
                    if h.path=='/': return h.give(200,'text/html',PAGE)
                    if h.path.startswith('/drawn?'):
                        since=h.path[7:]; end=time.time()+10
                        with D.lock:
                            while str(D.drawn[0])==since and time.time()<end: D.lock.wait(1)
                            sounds,D.sounds=D.sounds,[]; return h.give(200,'application/json','{"n":%d,"d":%s,"s":%s,"w":%d}'%(*D.drawn,json.dumps(sounds),('EAR' in D.allow)+2*('EYE' in D.allow)))
                    if h.path=='/touch' and h.command=='POST':
                        try: v=[int(x) for x in json.loads(body)][:3]
                        except (ValueError,TypeError): return h.give(400,'text/plain','')
                        if len(v)==3: D.touched.append(v)
                        return h.give(200,'text/plain','')
                if 'SERVE' not in D.allow: return h.give(404,'text/plain','nothing here')
                box={'t':f'{h.command} {h.path}\n{body}','e':threading.Event(),'a':None}; D.asked.append(box)
                if not box['e'].wait(20) or box['a'] is None: return h.give(503,'text/plain','no answer')
                k,_,t=box['a'].partition('\n')
                if k.startswith('go /') and k[4:5] not in('/','\\') and k.isprintable(): h.send_response(303); h.send_header('Location',k[3:].encode('ascii','ignore').decode()); h.send_header('Content-Length','0'); h.end_headers(); return
                h.give(200,k if k in('text/html','text/plain','application/json','text/css') else 'text/plain',t)
            do_GET=do_POST=both
        s.web=ThreadingHTTPServer(('127.0.0.1',s.port),H); s.web.daemon_threads=True; s.port=s.web.server_port; threading.Thread(target=s.web.serve_forever,daemon=True).start(); print(f'(open at http://localhost:{s.port}/)',file=sys.stderr,flush=True)
    def _SERVE(s,q,na):     # the next request: GET /PATH newline WHAT WAS SENT; nothing came within a fifth of a second: -1
        s.open_web(); end=time.time()+.2
        while not s.asked:
            if time.time()>end: return None
            time.sleep(.005)
        if s.now: s.now['e'].set()
        s.now=s.asked.popleft(); return numbers(s.now['t'])
    def _REPLY(s,q,na):     # text/html newline THE PAGE, or: go /PATH
        if not s.now: return None
        s.now['a']=letters(q); s.now['e'].set(); s.now=None; return [1]
    # ---- a screen: a web page on this machine.  The row: how many numbers, then marks one after another (see PAGE)
    def _SCREEN(s,q,na):
        s.open_web()
        with s.lock: s.drawn=(s.drawn[0]+1,json.dumps(q[1:1+max(0,q[0])] if q else [])); s.lock.notify_all()
        return [1]
    def _SOUND(s,q,na):     # how many numbers; then how many samples to the second, and the samples, -32768 to 32767.  It plays on the page of SCREEN, after what is still playing
        s.open_web()
        with s.lock: s.sounds=(s.sounds+[q[1:1+max(0,q[0])] if q else []])[-64:]; s.drawn=(s.drawn[0]+1,s.drawn[1]); s.lock.notify_all()
        return [1]
    def _EAR(s,q,na):       # what was heard since last time, 16,000 to the second; what does not fit waits
        s.open_web()
        with s.lock: v=s.heard2['/ear'][:na]; s.heard2['/ear']=s.heard2['/ear'][na:]
        return v or None
    def _EYE(s,q,na):       # the newest picture, once: how wide, how high, then the colours
        s.open_web()
        with s.lock: v,s.heard2['/eye']=s.heard2['/eye'],[]
        return v or None
    def _TOUCH(s,q,na): s.open_web(); return s.touched.popleft() if s.touched else None      # kind x y: 1 pressed, 2 let go, 3 moved while pressed; 4 key (x is its number)
    # ---- other lives, through a folder both may use: NAME newline WHAT, or numbers after the newline
    def box(s,n):
        if not s.mail or not n or not all(c.isalnum() or c in '-_' for c in n): raise ValueError('no such name')
        d=os.path.join(s.mail,n); os.makedirs(d,exist_ok=True); return d
    def _POST(s,q,na):
        q=q[1:1+max(0,q[0])]; k=q.index(10); d=s.box(''.join(map(chr,q[:k]))); f=os.path.join(d,f'{time.time_ns():020d}-{secrets.token_hex(4)}')
        with open(f+'.new','w') as o: json.dump([s.name or '',q[k+1:]],o)
        os.replace(f+'.new',f+'.mail'); return [1]
    def _MAIL(s,q,na):      # FROM newline WHAT
        d=s.box(s.name); l=sorted(f for f in os.listdir(d) if f.endswith('.mail'))
        if not l: return None
        who,v=json.load(open(os.path.join(d,l[0]))); os.remove(os.path.join(d,l[0])); return numbers(str(who))+[10]+[int(x) for x in v]
    def _BODY(s,q,na): return s.body(q,na) if s.body else None
PAGE=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'core','page.html'),encoding='utf8').read()
