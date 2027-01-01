"""The doors of a life to the world.  A question goes out as a row of numbers, an answer comes back as one: first how many, then they.
A text is such a row too: how many letters, then the letters.  Answers below 0: -1 it did not work, -2 the door is shut, -3 there was more than the row can hold (the row is full of the beginning).
Only TALK, CLOCK and CHANCE stand open by themselves.  The rest is opened by whoever runs the life, never by the life."""
import json,os,secrets,sys,threading,time,urllib.request
from collections import deque
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
EXPECT,NUMBER,LETTER,SIDE=-1,-2,-3,-4; WHOLE={'TALK','READ','LIST','FETCH','SERVE','MAIL'}
DOORS=dict(TALK=1,READ=2,WRITE=3,LIST=4,CLOCK=5,CHANCE=6,FETCH=7,SERVE=8,REPLY=9,SCREEN=10,TOUCH=11,POST=12,MAIL=13,BODY=14); WHICH={v:k for k,v in DOORS.items()}
OPEN={'TALK','CLOCK','CHANCE'}; BIG=1<<24
def letters(q): n=q[0] if q else 0; return ''.join(chr(c) if 0<=c<0x110000 and not 0xd800<=c<0xe000 else '\ufffd' for c in q[1:1+max(0,n)])
def numbers(t): return [ord(c) for c in t]
class Doors:
    def __init__(s,allow=(),root='.',out=None,line=None,port=0,hosts=(),mail=None,name=None,body=None):
        s.allow=OPEN|set(allow); s.root=os.path.realpath(root); s.out=out; s.line=line or (lambda: None); s.hosts=set(hosts); s.port=port; s.mail,s.name,s.body=mail,name,body
        s.told=set(); s.heard=''; s.web=None; s.asked=deque(); s.now=None; s.drawn=(0,'[]'); s.touched=deque(maxlen=256); s.lock=threading.Condition()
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
        p,_,t=letters(q).partition('\n'); f=s.path(p)
        if f==s.root: return None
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
                body=h.rfile.read(n).decode('utf8','replace')
                if 'SCREEN' in D.allow:
                    if h.path=='/': return h.give(200,'text/html',PAGE)
                    if h.path.startswith('/drawn?'):
                        since=h.path[7:]; end=time.time()+10
                        with D.lock:
                            while str(D.drawn[0])==since and time.time()<end: D.lock.wait(1)
                            return h.give(200,'application/json','{"n":%d,"d":%s}'%D.drawn)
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
PAGE='''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Alphaframer</title><style>html,body{margin:0;height:100%;background:#000;overflow:hidden}canvas{display:block;margin:auto;max-width:100vw;max-height:100vh;touch-action:none}</style><canvas id=c width=320 height=240></canvas><script>
/* marks: 1 w h colour: a new empty picture | 2 x y w h colour: a box | 3 x y r colour: a disc | 4 x1 y1 x2 y2 width colour: a line | 5 x y size colour n letters: a text | 6 x y w h size colours: small squares */
const c=document.getElementById('c'),g=c.getContext('2d'),C=v=>'#'+(v&0xffffff).toString(16).padStart(6,'0');let n=0,down=0
function draw(d){for(let i=0;i<d.length;){const k=d[i++],t=m=>d.slice(i,i+=m);if(k==1){const[w,h,q]=t(3);if(w<1||h<1||w>4096||h>4096)return;if(c.width!=w)c.width=w;if(c.height!=h)c.height=h;g.fillStyle=C(q);g.fillRect(0,0,w,h)}
else if(k==2){const[x,y,w,h,q]=t(5);g.fillStyle=C(q);g.fillRect(x,y,w,h)}else if(k==3){const[x,y,r,q]=t(4);g.fillStyle=C(q);g.beginPath();g.arc(x,y,Math.max(0,r),0,7);g.fill()}
else if(k==4){const[a,b,e,f,w,q]=t(6);g.strokeStyle=C(q);g.lineWidth=w;g.lineCap='round';g.beginPath();g.moveTo(a,b);g.lineTo(e,f);g.stroke()}
else if(k==5){const[x,y,s,q,m]=t(5);g.fillStyle=C(q);g.font=s+'px system-ui';g.textBaseline='top';g.fillText(t(Math.max(0,m)).map(z=>{try{return String.fromCodePoint(z)}catch{return'?'}}).join(''),x,y)}
else if(k==6){const[x,y,w,h,s]=t(5);if(w*h>1e6)return;const p=t(w*h);for(let j=0;j<p.length;j++){g.fillStyle=C(p[j]);g.fillRect(x+j%w*s,y+(j/w|0)*s,s,s)}}else return}}
(async()=>{for(;;)try{const r=await(await fetch('/drawn?'+n)).json();if(r.n!=n){n=r.n;draw(r.d)}}catch{await new Promise(r=>setTimeout(r,500))}})()
const send=(k,x,y)=>fetch('/touch',{method:'POST',body:JSON.stringify([k,x,y])}),at=e=>{const b=c.getBoundingClientRect();return[(e.clientX-b.left)*c.width/b.width|0,(e.clientY-b.top)*c.height/b.height|0]}
c.onpointerdown=e=>{down=1;send(1,...at(e))};c.onpointerup=e=>{down=0;send(2,...at(e))};c.onpointermove=e=>{if(down)send(3,...at(e))};onkeydown=e=>{if(e.key.length==1||e.keyCode)send(4,e.key.length==1?e.key.codePointAt(0):1000+e.keyCode,0)}
</script>'''
