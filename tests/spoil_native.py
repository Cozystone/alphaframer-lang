"""Tries the trier of the machine code: native.c is spoilt on purpose in one place at a time; fuzz.c with -DFAST or test_hard.py has to notice."""
import subprocess,os,sys,tempfile,shutil
from concurrent.futures import ThreadPoolExecutor
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); src=open(R+'/core/native.c',encoding='utf8').read()
M=[('ticks counted one short','spend(w,t); return; }\n    if(p->op==THEN)','spend(w,t-1); return; }\n    if(p->op==THEN)'),('the room in the trail not looked at','s->at[1]=need_trail(w,words); s->n=2;','s->n=1;'),('which side was taken, noted wrongly','keepi(w,q,0);','keepi(w,q,1);'),('a round not counted','one_more(w,k); u j','u j'),
('a loop goes on from its beginning','if(lp) fromslot(w,slot(w));','if(lp) zero(w,slot(w));'),('frames laid in the wrong order','lays(w,x->up); argrun(w);','argrun(w);'),('a frame laid as if it had not run','above(w,up,n,-1,0,0x101)','above(w,up,n,-1,0,1)'),('division rounds towards nothing','ri(w,0,5,AX,1); land(w,e','land(w,e'),('remainder below nothing','rr(w,0,0x03,DX,CX); land(w,e','land(w,e'),
('by 0','ri(w,0,0,AX,1); ri(w,0,7,AX,1); a=jcc(w,HI_);','ri(w,0,7,AX,0); a=jcc(w,NE_);'),('index not wrapped','value(w,p->b,d); wrap(w,d,p->c); if(p->a)','value(w,p->b,d); if(p->a)'),('an address beyond the cells','alu(w,ADD,d,d+1); wrapcells(w,d);','alu(w,ADD,d,d+1);'),('the cells of a call not looked at','if(n>w->top) w->top=n;',''),('sides of a minus changed','else if(back&&p->op!=SUB&&','else if(back&&'),
('less, or as much','op==LT?LT_','op==LT?LE_'),('old value not noted','else note(w,at); note(w,old); }','else note(w,at); note(w,x); }'),('swap writes one side only','stx(w,3,0); stx(w,2,1);','stx(w,3,0);'),('how far back it can go','if(tr-r->low>(U)r->trmask+1) r->low=tr-r->trmask-1;',''),('a fine row learns roughly','else if(A->b) af_grow_fine(r->m,A->a,A->a+A->b,B->a,X->a,B->c,X->c,p->k&31u,0);',''),('code of what has melted stays','if(s->melts!=N->melts)','if(0)')]
def one(m):
    n,a,b=m; D=tempfile.mkdtemp()
    if src.count(a)<1: return n,'not placed'
    for f in('alphaframer.c','alphaframer.h','native.h'): os.makedirs(D+'/core',exist_ok=True); shutil.copy(R+'/core/'+f,D+'/core')
    os.makedirs(D+'/tests'); shutil.copy(R+'/tests/fuzz.c',D+'/tests'); shutil.copy(R+'/tests/test_hard.py',D+'/tests'); shutil.copy(R+'/tests/test_native.py',D+'/tests'); shutil.copytree(R+'/lib',D+'/lib')
    for f in('af.py','doors.py','hard.py'): shutil.copy(R+'/'+f,D)
    shutil.copy(R+'/core/page.html',D+'/core'); open(D+'/core/native.c','w',encoding='utf8').write(src.replace(a,b,1)); q=subprocess.run(['clang','-O1','-w','-DFAST',D+'/core/alphaframer.c',D+'/core/native.c',D+'/tests/fuzz.c','-o',D+'/f.exe'],capture_output=True)
    if q.returncode: return n,'does not build'
    for c in ([sys.executable,D+'/tests/test_native.py'],[D+'/f.exe','5','200'],[sys.executable,D+'/tests/test_hard.py','120','--no-cc']):
        try:
            if subprocess.run(c,capture_output=True,timeout=150).returncode: return n,'noticed'
        except subprocess.TimeoutExpired: return n,'noticed'
    return n,'MISSED'
with ThreadPoolExecutor(8) as e: o=list(e.map(one,M))
for n,w in o: print(f'{w:8}',n)
sys.exit(any(w!='noticed' for _,w in o))
