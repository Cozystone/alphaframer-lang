"""Tries the trier: the core is spoilt on purpose in one place at a time, and the fuzzer has to notice."""
import subprocess,os,sys,tempfile,shutil
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); src=open(R+'/core/alphaframer.c',encoding='utf8').read(); D=tempfile.mkdtemp(); os.makedirs(D+'/core'); os.makedirs(D+'/tests'); shutil.copy(R+'/core/alphaframer.h',D+'/core'); shutil.copy(R+'/tests/fuzz.c',D+'/tests')
M=[('add undone by adding','((p->op==INC)!=b)','(p->op==INC)'),('value that reads its own place','op==SET||reads(s,b,&t)||','op==SET||0||'),('place that moves while written','||where_moves(s,a,&t)),1,a,b,0)','),1,a,b,0)'),('swap that moves its own place','(u)(where_moves(s,a,&x)||where_moves(s,a,&y)||where_moves(s,b,&x)||where_moves(s,b,&y))','0u'),
('then undone in the same order','(f->ph==0)!=b','(f->ph==0)'),('last round not counted when turning','if(p->op==AGAIN) f.mark++; else f.ph++;','if(p->op==AGAIN) ; else f.ph++;'),('a try whose body had just ended','if(whole) push','if(0) push'),('kept and undone mixed up','else { r->tr-=5; note(r,0); POP; } }','else { r->tr-=5; note(r,1); POP; } }'),
('wrong branch undone','f->k=b?back(r):(u)(af','f->k=b?!back(r):(u)(af'),('the cells of a call not put back','m[nb+z]=(i)back(r);','(void)back(r);'),('learning undone the wrong way','q[z]=(i)(neg?(u)q[z]-d','q[z]=(i)(neg?(u)q[z]+d'),('flow rounded differently on the way back','Y[a+j]=(i)(neg?(u)Y[a+j]-d','Y[a+j]=(i)(neg?(u)Y[a+j]-d-1'),
('spoke, not remembered','r->said=r->tr; if(r->say)','if(r->say)'),('heard, not remembered','m[t]=v; r->said=r->tr;','m[t]=v;'),('forgotten trail called good','if(r->tr-r->low>(U)r->trmask+1)','if(0)'),('debt of ticks dropped','r->owe=cost;',''),('record not checked','q.sum==(mix(','1||q.sum==(mix('),('place beyond the cells','%p->c)%r->cells','%p->c)'),('asked, not remembered','note(r,0); r->said=r->tr;','note(r,0);'),('the chance of learning not noted','if(b&&p->op==GROW&&p->k&32) seed=back(r);','if(b&&p->op==GROW&&p->k&32) seed=back(r)+1;'),('an imagining leaves its traces','fail(r,s); r->st[t].k=v; }','f->ph=2; f->k=v; }'),('the answer of an imagining not taken back','if(p->k){ unwrite(r); POP; }','if(p->k){ back(r); back(r); POP; }'),('a base not put back','r->base=(u)(f->mark>>32);','')]
miss=0
for n,a,b in M:
    if src.count(a)<1: print('not placed',n); miss+=1; continue
    open(D+'/core/alphaframer.c','w',encoding='utf8').write(src.replace(a,b,1)); exe=D+'/f.exe'
    if subprocess.run(['clang','-O1','-w','-fsanitize=undefined','-fsanitize-trap=undefined',D+'/core/alphaframer.c',D+'/tests/fuzz.c','-o',exe],capture_output=True).returncode: print('does not build',n); miss+=1; continue
    try: c=subprocess.run([exe,'5','60'],capture_output=True,timeout=25).returncode
    except subprocess.TimeoutExpired: c='never ends'
    miss+=not c; print('noticed' if c else 'MISSED ',n)
sys.exit(miss>0)
