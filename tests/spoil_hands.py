"""Tries the trier of the many hands: hands.c is spoilt on purpose in one place at a time; test_hands.py has to notice."""
import os,sys,shutil,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); src=open(R+'/core/hands.c',encoding='utf8').read()
T=[('rows that touch one another are let through','if(clash(x,A,B)) return 0;',''),('a residue apart is not apart','return d!=0&&d%g==0;','return 0;'),('a window too narrow','if(hi-lo>=s) return 1;',''),('steps that differ','if(a->si!=b->si||!a->si) return 1;',''),('rounds that write on one another','if(e>=g) return 0;',''),
('a sum that is read','if(!(A->hi<=B->lo||B->hi<=A->lo)) return 0; continue;','continue;'),('an inner count that is looked at','if(x->ac[z].lo<=x->cad[j]&&x->cad[j]<x->ac[z].hi) return 0;',''),('beyond the row','if(low<0||high>=c) return a;',''),('the same cell set again and again','if(nn>1&&!w.si){ if(p->op==SET||p->k&1) return 0;','if(nn>1&&!w.si){'),
('ticks of a round','u t=3*(u)(k-1)+2','u t=3*(u)(k-1)+1'),('ticks of an inner round','L->ticks=1+(u)(z-1)*3+(u)z','L->ticks=(u)(z-1)*3+(u)z'),('inner count as it was before','(j?(i)x->n[-1-x->prev[lp]]:x->old0[lp])','x->old0[lp]'),('notes one place off','x->tr+(U)j*x->wr','x->tr+(U)j*x->wr+(j>0)'),('forgets a note too many','x->keep=end>ring?end-ring:0','x->keep=end>ring?end-ring+3:0'),
('the count does not go on','at->mark+=(U)rem;',''),('the inner count is left','for(int j=0;j<M->nl;j++) r->m[x->cad[j]]=(i)x->n[j];',''),('a short division','z-=(double)z>f;',''),('sums of one hand only','__atomic_fetch_add(t,sums[z],__ATOMIC_SEQ_CST)','*t=sums[z]'),
('a piece of work left out','if((U)a*H_.cut>=H_.n) return;','if((U)a*H_.cut>=H_.n||(a==7&&H_.n>20)) return;'),('ran on past the trial','if(words&&room/words<can) can=room/words;',''),('shift by more than 31','(i)((u)A<<((u)B&31))','(i)((u)A<<((u)B&15))'),('steps backwards','place+si*(I)k','place+(I)k'),('looked up once for all rounds','h->lp,x->j0+h->j,x->i0)','h->lp,x->j0,x->i0)')]
def one(z):
    n,a,b=T[z]
    if src.count(a)<1: return n,'NOT FOUND'
    D=tempfile.mkdtemp(); shutil.copytree(R,D+'/a',ignore=shutil.ignore_patterns('.git','*.dll','*.so','*.exe','__pycache__')); open(D+'/a/core/hands.c','w',encoding='utf8').write(src.replace(a,b))
    try: q=subprocess.run([sys.executable,D+'/a/tests/test_hands.py','700','5'],capture_output=True,text=True,timeout=400); r='noticed' if q.returncode else 'MISSED'
    except subprocess.TimeoutExpired: r='noticed (hangs)'
    shutil.rmtree(D,ignore_errors=True); return n,r
with ThreadPoolExecutor(8) as p: A=list(p.map(one,range(len(T))))
for n,r in A:
    if not r.startswith('noticed'): print(r,n)
print(f"{sum(r.startswith('noticed') for _,r in A)} of {len(T)} noticed"); sys.exit(any(not r.startswith('noticed') for _,r in A))
