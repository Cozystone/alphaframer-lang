"""The doors: shut unless opened, files only inside the folder, web only from this machine; a skill goes from life to life."""
import os,sys,tempfile,threading,time,urllib.request,urllib.error; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,'..')); from af import *
bad=0
def check(n,ok,more=''):
    global bad; bad+=not ok; print('ok  ' if ok else 'FAIL',n,more)
D=tempfile.mkdtemp(); os.makedirs(D+'/in'); open(D+'/secret','w').write('s'); open(D+'/in/a.txt','w',encoding='utf8',newline='').write('가나\nb')
def live(t,**kw): L=read(t); L.doors=doors.Doors(**kw); L.mouth=lambda p,v: L.said.append((p,v)); L.do('live'); return L
T='cell t[40]\ncell u[40]\nto live:\n    '
check('a shut door',live(T+'ask READ with "a.txt" into t',root=D+'/in')['t'][0]==-2)
L=live(T+'ask READ with "a.txt" into t',allow=['READ'],root=D+'/in'); check('a file',L['t'][:5]==[4,0xac00,0xb098,10,98]); check('what was asked cannot be undone',not L.undo())
for p in('../secret','/etc/passwd','C:/Windows/win.ini','..'): check('outside the folder: '+p,live(T+f'ask READ with "{p}" into t',allow=['READ'],root=D+'/in')['t'][0]==-1)
check('not written outside',live(T+'ask WRITE with "../x\\nno" into t',allow=['WRITE'],root=D+'/in')['t'][0]==-1 and not os.path.exists(D+'/x'))
live(T+'ask WRITE with "b.txt\\n한글" into t',allow=['WRITE'],root=D+'/in'); check('written',open(D+'/in/b.txt',encoding='utf8').read()=='한글')
check('more than there is room for: the beginning, and it is said',live('cell t[3]\nto live:\n    ask READ with "a.txt" into t\n',allow=['READ'],root=D+'/in')['t']==[-3,0xac00,0xb098])
for u in('file:///etc/passwd','ftp://x','nonsense'): check('no such net: '+u,live(T+f'ask FETCH with "{u}" into t',allow=['FETCH'])['t'][0]==-1)
check('only the hosts that were named',live(T+'ask FETCH with "http://127.0.0.1:1/" into t',allow=['FETCH'],hosts=['example.org'])['t'][0]==-1)
check('inside a try nothing is asked',live('cell x\ncell t[9]\nto live:\n    try:\n        x = 1\n        ask CLOCK into t\n    keep if 1\n')['x']==0)
L=read('cell t[99]\ncell n\nto live:\n    while n < 2:\n        ask SERVE into t\n        if t[0] > 0:\n            n += 1\n            ask REPLY with "text/html\\n<p>hi"\n'); L.doors=doors.Doors(allow=['SERVE','REPLY']); L.start('live'); th=threading.Thread(target=L.go); th.start()
while not L.doors.port: time.sleep(.02)
def get(**h):
    try: return urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{L.doors.port}/x',headers=h),timeout=9).read()
    except urllib.error.HTTPError as e: return e.code
check('a web page',get()==b'<p>hi'); check('not for another site',get(**{'Sec-Fetch-Site':'cross-site'})==403 and get(Host='evil.example')==403); get(); th.join(9)
M=D+'/mail'
def tale(f,**kw): L=read(open(H+'/'+f,encoding='utf8').read(),H); said=[]; L.mouth=lambda p,v: said.append((p,v)); L.doors=doors.Doors(mail=M,**kw); L.start('live'); L.go(10**7); return L,said
A,s=tale('give.af',name='parent',allow=['POST']); B,z=tale('take.af',name='pupi',allow=['MAIL']); check('a skill goes from life to life',B['row']==[-2,0,1,3,5,9] and not [x for x in s+z if x[0]==doors.EXPECT],f"{A['many']} parts"); sys.exit(bad>0)
