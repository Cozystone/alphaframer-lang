/* Many hands for one life.  Part of native.c.
   Nothing here is seen in the life: same cells, same trail, same ticks, whether one hand did it or sixteen.  Two kinds of work are shared out: flow and grow (alphaframer.c), and plain loops over rows, below.
   AF_HANDS=1 in the surroundings, or af_hands(1): one hand only. */
#if !defined(AF_BARE)
#ifdef _WIN32
typedef HANDLE Sem; static void sem_make(Sem*s){ *s=CreateSemaphoreA(0,0,1<<20,0); } static void sem_up(Sem*s,int n){ if(n>0) ReleaseSemaphore(*s,n,0); } static void sem_down(Sem*s){ WaitForSingleObject(*s,INFINITE); }
static u threads_here(void){ SYSTEM_INFO a; GetSystemInfo(&a); return a.dwNumberOfProcessors; }
static void give_way(void){ SwitchToThread(); }
#else
#ifndef AF_PHONE
#include <pthread.h>
#include <semaphore.h>
#include <unistd.h>
#include <sched.h>
#endif
typedef sem_t Sem; static void sem_make(Sem*s){ sem_init(s,0,0); } static void sem_up(Sem*s,int n){ while(n-->0) sem_post(s); } static void sem_down(Sem*s){ while(sem_wait(s)){} }
static u threads_here(void){ long n=sysconf(_SC_NPROCESSORS_ONLN); return n<1?1:(u)n; }
static void give_way(void){ sched_yield(); }
#endif
enum { MOSTHANDS=32 };
static struct { void(*f)(void*,u,u); void*c; u n,cut; u next,left,open,inside,gen,sleepers,busy,hands,made,want; Sem s; } H_;
static void breathe(void){
#if defined(__x86_64__)
    __builtin_ia32_pause();
#elif defined(__aarch64__)
    __asm__ volatile("yield");
#endif
}
#define LOAD(x) __atomic_load_n(&(x),__ATOMIC_SEQ_CST)
#define STORE(x,v) __atomic_store_n(&(x),(v),__ATOMIC_SEQ_CST)
#define ADDTO(x,v) __atomic_fetch_add(&(x),(v),__ATOMIC_SEQ_CST)
static void take(void){ for(;;){ u a=ADDTO(H_.next,1); if((U)a*H_.cut>=H_.n) return; u from=a*H_.cut,to=H_.n-from<H_.cut?H_.n:from+H_.cut; H_.f(H_.c,from,to); ADDTO(H_.left,(u)-1); } }
static void serve(u me){ u seen=0; for(;;){ for(int q=0;q<4000&&LOAD(H_.gen)==seen;q++) breathe();
        if(LOAD(H_.gen)==seen){ ADDTO(H_.sleepers,1); if(LOAD(H_.gen)==seen) sem_down(&H_.s); }
        u g=LOAD(H_.gen); if(g==seen) continue; seen=g; ADDTO(H_.inside,1); if(LOAD(H_.open)&&me<H_.want) take(); ADDTO(H_.inside,(u)-1); } }
#ifdef _WIN32
static DWORD WINAPI hand(void*p){ serve((u)(uintptr_t)p); return 0; }
static int hire(void){ HANDLE t=CreateThread(0,1<<20,hand,(void*)(uintptr_t)(H_.made+1),0,0); if(t) CloseHandle(t); return t!=0; }
#else
static void*hand(void*p){ serve((u)(uintptr_t)p); return 0; }
static int hire(void){ pthread_t t; if(pthread_create(&t,0,hand,(void*)(uintptr_t)(H_.made+1))) return 0; pthread_detach(t); return 1; }
#endif
int af_eager=0; U af_blocks=0;      /* for the tests: 1: be eager, however small the work; 2: and live the blocks from last to first; and how many loops were lived in blocks */
static void shared(void(*f)(void*,u,u),void*c,u n,U work){ u h=H_.hands; if(!af_eager&&work/60000+1<h) h=(u)(work/60000+1); if(h<2||n<2||__atomic_exchange_n(&H_.busy,1,__ATOMIC_SEQ_CST)){ f(c,0,n); return; }
    if(H_.made+1<H_.hands){ if(!H_.made) sem_make(&H_.s); while(H_.made+1<H_.hands&&hire()) H_.made++; H_.hands=H_.made+1; if(!H_.made){ STORE(H_.busy,0); f(c,0,n); return; } }
    H_.f=f; H_.c=c; H_.n=n; H_.cut=n/(h*3)+1; H_.want=h; H_.next=0; STORE(H_.left,(u)(((U)n+H_.cut-1)/H_.cut)); STORE(H_.open,1); ADDTO(H_.gen,1); sem_up(&H_.s,(int)__atomic_exchange_n(&H_.sleepers,0,__ATOMIC_SEQ_CST));
    take(); for(u q=0;LOAD(H_.left);q++) if(q<4000) breathe(); else give_way(); STORE(H_.open,0); for(u q=0;LOAD(H_.inside);q++) if(q<4000) breathe(); else give_way(); STORE(H_.busy,0); }
/* how many hands: 0 leaves it to the machine (half of its threads, sixteen at most). */
int af_hands(int n){ if(n<=0){ const char*e=getenv("AF_HANDS"); n=e?atoi(e):0; } if(n<=0){ n=(int)threads_here()/2; if(n>16) n=16; } if(n<1) n=1; if(n>MOSTHANDS) n=MOSTHANDS; H_.hands=(u)n; af_share=n>1?shared:0; return n; }
static int H_hands(void){ return (int)H_.hands; }
#else
int af_eager=0; U af_blocks=0;
int af_hands(int n){ (void)n; return 1; }
static int H_hands(void){ return 1; }
#endif
/* ---- plain loops over rows.
   `each i below n: y[i] = max(x[i], 0)` and its like, also one such loop inside another.  Where it can be proved, now, with the numbers that stand in the cells at this moment, that no round touches what another round writes,
   the rounds are lived in blocks of 256 and by many hands.  Where it cannot be proved, nothing is done here and the loop is lived round by round. */
enum { BLOCK=256, MAXST=24, MAXLP=6, MAXQ=200, MAXAC=120, DEEP=40 };
typedef struct { u node; int lp; u words; } St;                         /* words: where in its round its notes stand */
typedef struct { u cnt,bound; u n,ticks,words,at,setat,setcnt; } Lp;    /* words: notes of one round; at: where the notes of the whole loop begin in the round around it */
typedef struct { const Piece*P; u c0; u bound0; St st[MAXST]; Lp lp[MAXLP]; int ns,nl,two; u ticks,words,missed; } Nest;
static int stretch(const Piece*P,u n,u*l,int k){ if(k<0||k>=60) return -1; if(P[n].op==THEN) return stretch(P,P[n].b,l,stretch(P,P[n].a,l,k)); l[k]=n; return k+1; }
static int counts(const Piece*P,u cond,u*cnt,u*bound){ const Piece*p=&P[cond]; if(p->op!=LT||(P[p->a].op!=CELL&&P[p->a].op!=LOC)) return 0; *cnt=p->a; *bound=p->b; return 1; }
static int nosy(const Piece*P,u n){ const Piece*p=&P[n]; switch(p->op){ case TICKS: case ADR: return 1; case NUM: case CELL: case LOC: return 0; case AT: case LAT: return nosy(P,p->b); default: return nosy(P,p->a)||nosy(P,p->b); } }
static int deep(const Piece*P,u n){ const Piece*p=&P[n]; if(p->op==NUM||p->op==CELL||p->op==LOC) return 1; int a=p->op==AT||p->op==LAT?0:deep(P,p->a),b=deep(P,p->b); return 1+(a>b?a:b); }
static int plain(const Piece*P,u n){ const Piece*p=&P[n]; return p->op>=INC&&p->op<=SET&&!nosy(P,p->a)&&!nosy(P,p->b)&&deep(P,p->a)<19&&deep(P,p->b)<19; }
static int nest(const Piece*P,u n,Nest*N){ u l[60],q[60]; N->P=P; N->ns=N->nl=N->two=0; if(P[n].op!=AGAIN||!counts(P,P[n].a,&N->c0,&N->bound0)||nosy(P,N->bound0)) return 0; int k=stretch(P,P[n].b,l,0); if(k<2) return 0;
    const Piece*e=&P[l[k-1]]; if(e->op!=INC||e->k||e->a!=N->c0||P[e->b].op!=NUM||P[e->b].a!=1) return 0; N->lp[0].cnt=N->c0; N->missed=0; u t=3*(u)(k-1)+2,w=0;      /* k leaves are held together by k-1 THENs of three ticks */
    for(int j=0;j<k-1;j++){ const Piece*p=&P[l[j]]; if(p->op==AGAIN) return 0; if(j+1<k-1&&P[l[j+1]].op==AGAIN){ u c,b; if(N->nl==MAXLP||p->op!=SET||P[p->b].op!=NUM||P[p->b].a||!counts(P,P[l[j+1]].a,&c,&b)||c!=p->a||c==N->c0||nosy(P,b)) return 0; Lp*L=&N->lp[N->nl]; L->cnt=c; L->bound=b; L->setat=w; w+=2; L->at=w; t+=1;
            int z=stretch(P,P[l[j+1]].b,q,0); if(z<2) return 0; const Piece*x=&P[q[z-1]]; if(x->op!=INC||x->k||x->a!=c||P[x->b].op!=NUM||P[x->b].a!=1) return 0; u y=0; for(int g=0;g<z-1;g++){ if(N->ns==MAXST||!plain(P,q[g])) return 0; N->st[N->ns]=(St){q[g],N->nl,y}; N->ns++; y+=2*(P[q[g]].k&1); } L->ticks=1+(u)(z-1)*3+(u)z; L->words=y; N->nl++; N->two=1; j++; t+=1; w=0x40000000; continue; }
        if(N->ns==MAXST||!plain(P,l[j])) return 0; N->st[N->ns]=(St){l[j],-1,w}; N->ns++; w+=2*(p->k&1); t+=1; }
    N->ticks=t; N->words=w; return N->ns>0; }
typedef struct { uint8_t kind,op; u a,b,node,c; I base; I sj,si; u lo; } Q_;      /* a value, as it is reckoned for a block */
enum { K_NUM,K_J,V_ROW,V_J,RAMP,GATHER,BIN };
typedef struct { I base,sj,si; u n,lo,hi; int lp,wild,write,sum; } Ac;
typedef struct { Run*r; const Nest*N; i*m; int two; I j0,i0; u R; u n[MAXLP]; Q_ q[MAXQ]; int nq; Ac ac[MAXAC]; int na; int bad; struct { int v; Ac w; int lp; u words; int log; u op; } st[MAXST]; u wr,wi; U tr; U keep; u atlp[MAXLP],setlp[MAXLP]; u cad[MAXLP]; i old0[MAXLP]; int prev[MAXLP]; i sums[MAXST]; } Nx;
typedef struct { const Nx*x; I j; int lp; i jv[MAXQ]; uint8_t ok[MAXQ]; i buf[DEEP][BLOCK]; } Hd;
static int same(const Piece*P,u a,u b){ return P[a].op==P[b].op&&P[a].a==P[b].a; }
/* what hangs on which count: 1 on the inner one, 2 on the outer */
static int hangs(const Nx*x,u n,int lp){ const Piece*P=x->N->P,*p=&P[n]; switch(p->op){ case NUM: return 0; case CELL: case LOC: if(same(P,n,x->N->c0)) return x->two?2:1; return lp>=0&&same(P,n,x->N->lp[lp].cnt)?1:0; case AT: case LAT: return hangs(x,p->b,lp); default: return hangs(x,p->a,lp)|hangs(x,p->b,lp); } }
/* one value, the slow way, with the counts put in by hand */
static i slow(const Nx*x,u n,int lp,I j,I e){ const Piece*P=x->N->P,*p=&P[n]; const Run*r=x->r; switch(p->op){ case NUM: return (i)p->a; case CELL: case LOC: if(same(P,n,x->N->c0)) return (i)(x->two?j:e); if(lp>=0&&same(P,n,x->N->lp[lp].cnt)) return (i)e; return p->op==CELL?x->m[p->a]:p->a<r->size?x->m[r->base+p->a]:0;
    case AT: return x->m[p->a+(u)slow(x,p->b,lp,j,e)%p->c]; case LAT: { u o=p->a+(u)slow(x,p->b,lp,j,e)%p->c; return o<r->size?x->m[r->base+o]:0; } case REF: return x->m[((u)slow(x,p->a,lp,j,e)+(u)slow(x,p->b,lp,j,e)%p->c)%r->cells]; }
    i a=slow(x,p->a,lp,j,e),b=slow(x,p->b,lp,j,e); switch(p->op){ case ADD: return (i)((u)a+(u)b); case SUB: return (i)((u)a-(u)b); case MUL: return (i)((u)a*(u)b); case DIV: return af_div(a,b); case MOD: return af_mod(a,b); case SHL: return (i)((u)a<<((u)b&31)); case SHR: return af_shr(a,b); case AND: return a&b; case OR: return a|b; case XOR: return a^b; case MIN: return a<b?a:b; case MAX: return a>b?a:b; case LT: return a<b; case LE: return a<=b; case EQ: return a==b; default: return a!=b; } }
typedef struct { i c,sj,si; int ok,own; } Lin;      /* c + sj*j + si*e, round 2^32.  own: what does not hang on e hangs on j in some other way, and has to be looked up for each j */
static Lin lin(const Nx*x,u n,int lp){ const Piece*P=x->N->P,*p=&P[n]; int h=hangs(x,n,lp); if(!h) return (Lin){slow(x,n,lp,0,0),0,0,1,0}; if(p->op==CELL||p->op==LOC) return h==1?(Lin){0,0,1,1,0}:(Lin){0,1,0,1,0};
    if(p->op==ADD||p->op==SUB||p->op==MUL||p->op==SHL){ Lin a=lin(x,p->a,lp),b=lin(x,p->b,lp); if(a.ok&&b.ok){ if(p->op==ADD) return (Lin){(i)((u)a.c+(u)b.c),(i)((u)a.sj+(u)b.sj),(i)((u)a.si+(u)b.si),1,a.own|b.own}; if(p->op==SUB) return (Lin){(i)((u)a.c-(u)b.c),(i)((u)a.sj-(u)b.sj),(i)((u)a.si-(u)b.si),1,a.own|b.own};
            if(!a.own&&!b.own){ if(p->op==SHL){ if(!b.sj&&!b.si){ u g=(u)b.c&31; return (Lin){(i)((u)a.c<<g),(i)((u)a.sj<<g),(i)((u)a.si<<g),1,0}; } } else if(!b.sj&&!b.si) return (Lin){(i)((u)a.c*(u)b.c),(i)((u)a.sj*(u)b.c),(i)((u)a.si*(u)b.c),1,0}; else if(!a.sj&&!a.si) return (Lin){(i)((u)a.c*(u)b.c),(i)((u)b.sj*(u)a.c),(i)((u)b.si*(u)a.c),1,0}; } } }
    if(h==2) return (Lin){0,0,0,1,1}; return (Lin){0,0,0,0,0}; }
/* where the place n lies, over all rounds */
static Ac spotted(Nx*x,u n,int lp,int write){ const Piece*P=x->N->P,*p=&P[n]; const Run*r=x->r; u N=lp<0?1:x->n[lp]; Ac a={0,0,0,N,0,r->cells,lp,1,write,0}; u lo,c=1,idx=NONE; switch(p->op){ case CELL: lo=p->a; break; case LOC: if(p->a>=r->size){ x->bad=1; return a; } lo=r->base+p->a; break; case AT: lo=p->a; c=p->c; idx=p->b; break; case LAT: if(p->a+p->c>r->size){ x->bad=1; return a; } lo=r->base+p->a; c=p->c; idx=p->b; break;
        default: if(hangs(x,p->a,lp)) return a; lo=(u)slow(x,p->a,lp,0,0); c=p->c; idx=p->b; if(lo>=r->cells||c>r->cells-lo) return a; }
    a.lo=lo; a.hi=lo+c; if(idx==NONE){ a.base=lo; a.hi=lo+1; a.wild=0; return a; } Lin l=lin(x,idx,lp); if(!l.ok||l.own) return a;
    I b=(I)l.c+(I)l.sj*x->j0+(I)l.si*(lp<0?0:x->i0),sj=l.sj,si=l.si,w1=sj*((I)x->R-1),w2=si*((I)N-1),low=b+(w1<0?w1:0)+(w2<0?w2:0),high=b+(w1>0?w1:0)+(w2>0?w2:0); if(low<0||high>=c) return a;
    a.base=(I)lo+b; a.sj=x->R>1?sj:0; a.si=N>1?si:0; a.lo=lo+(u)low; a.hi=lo+(u)high+1; a.wild=0; return a; }
static void saw(Nx*x,Ac a){ if(x->na==MAXAC){ x->bad=1; return; } x->ac[x->na++]=a; }
static void looks(Nx*x,u n,int lp){ const Piece*P=x->N->P,*p=&P[n]; if(x->bad) return; switch(p->op){ case NUM: return; case CELL: case LOC: if(same(P,n,x->N->c0)||(lp>=0&&same(P,n,x->N->lp[lp].cnt))) return; saw(x,spotted(x,n,lp,0)); return; case AT: case LAT: saw(x,spotted(x,n,lp,0)); looks(x,p->b,lp); return; case REF: saw(x,spotted(x,n,lp,0)); break; } looks(x,p->a,lp); looks(x,p->b,lp); }
static int plan(Nx*x,u n,int lp){ const Piece*P=x->N->P,*p=&P[n]; if(x->nq==MAXQ){ x->bad=1; return 0; } int at=x->nq++; Q_ q={0}; q.node=n; q.op=p->op; int h=hangs(x,n,lp); if(!h){ q.kind=K_NUM; q.base=slow(x,n,lp,0,0); } else if(h==2){ q.kind=K_J; }
    else if(p->op==CELL||p->op==LOC){ q.kind=RAMP; q.base=x->i0; q.si=1; }
    else if(p->op==AT||p->op==LAT||p->op==REF){ Ac a=spotted(x,n,lp,0); if(!a.wild){ q.kind=V_ROW; q.base=a.base; q.sj=a.sj; q.si=a.si; } else { int f=p->op==REF; if(f&&!hangs(x,p->a,lp)){ u l0=(u)slow(x,p->a,lp,0,0); f=l0>=x->r->cells||p->c>x->r->cells-l0; } Lin l=lin(x,p->b,lp); q.c=p->c; q.lo=p->op==AT?p->a:p->op==LAT?x->r->base+p->a:f?0:(u)slow(x,p->a,lp,0,0); if(l.ok&&l.own&&!f&&(U)q.lo+q.c<=x->r->cells&&q.lo<x->r->cells){ q.kind=V_J; q.si=l.si; q.a=(u)plan(x,p->b,lp); } else { q.kind=GATHER; q.a=(u)plan(x,p->b,lp); q.b=f?(u)plan(x,p->a,lp):NONE; } } }
    else { Lin l=lin(x,n,lp); if(l.ok&&!l.own){ q.kind=RAMP; q.base=(I)l.c+(I)l.si*(lp<0?0:x->i0)+(I)l.sj*x->j0; q.sj=l.sj; q.si=l.si; } else { q.kind=BIN; q.a=(u)plan(x,p->a,lp); q.b=(u)plan(x,p->b,lp); } }
    x->q[at]=q; return at; }
/* can these two get into one another's way?  a is written */
static int clash(const Nx*x,const Ac*a,const Ac*b){ if(a->hi<=b->lo||b->hi<=a->lo) return 0; if(a->wild||b->wild) return 1; I m=a->base<b->base?a->base:b->base;
    if(x->R>1){ if(a->sj!=b->sj||!a->sj) return 1; I s=a->sj<0?-a->sj:a->sj,ea=a->si*((I)a->n-1),eb=b->si*((I)b->n-1),la=a->base+(ea<0?ea:0),lb=b->base+(eb<0?eb:0),ha=a->base+(ea>0?ea:0),hb=b->base+(eb>0?eb:0); I lo=la<lb?la:lb,hi=ha>hb?ha:hb; if(hi-lo>=s) return 1; if(a->lp!=b->lp||ha<lb||hb<la) return 0; }
    else if(a->lp!=b->lp) return 0;
    if(a->n<2) return 0; if(a->si!=b->si||!a->si) return 1; I d=(a->base>b->base?a->base:b->base)-m,g=a->si<0?-a->si:a->si; return d!=0&&d%g==0; }
static const i*reckon(Hd*h,u at,I e0,u n,int d){ const Nx*x=h->x; const Q_*q=&x->q[at]; i*restrict o=h->buf[d]; const i*m=x->m; switch(q->kind){
    case K_NUM: for(u k=0;k<n;k++) o[k]=(i)q->base; return o; case K_J: if(!h->ok[at]){ h->jv[at]=slow(x,q->node,h->lp,x->j0+h->j,0); h->ok[at]=1; } { i v=h->jv[at]; for(u k=0;k<n;k++) o[k]=v; } return o;
    case RAMP: { u b=(u)(q->base+q->sj*h->j+q->si*e0),s=(u)q->si; for(u k=0;k<n;k++) o[k]=(i)(b+k*s); } return o;
    case V_ROW: { const i*p=m+(q->base+q->sj*h->j+q->si*e0); if(q->si==1) return p; I s=q->si; if(!s){ i v=*p; for(u k=0;k<n;k++) o[k]=v; } else for(u k=0;k<n;k++) o[k]=p[(I)k*s]; } return o;
    case V_J: { if(!h->ok[at]){ h->jv[at]=slow(x,x->N->P[q->node].b,h->lp,x->j0+h->j,x->i0); h->ok[at]=1; } I b=(u)h->jv[at],N=x->n[h->lp<0?0:h->lp],e=b+q->si*(N-1); if(b<q->c&&e>=0&&e<q->c){ const i*p=m+q->lo+b+q->si*e0; if(q->si==1) return p; for(u k=0;k<n;k++) o[k]=p[(I)k*q->si]; return o; } } /* fall through */
    case GATHER: { const i*a=reckon(h,q->a,e0,n,d+1); u c=q->c,lo=q->lo,cells=x->r->cells; if(q->kind==GATHER&&q->b!=NONE){ for(u k=0;k<n;k++) o[k]=(i)((u)a[k]%c); i keep[BLOCK]; for(u k=0;k<n;k++) keep[k]=o[k]; const i*b=reckon(h,q->b,e0,n,d+1); for(u k=0;k<n;k++) o[k]=m[((u)b[k]+(u)keep[k])%cells]; }
        else if(!(c&(c-1))) for(u k=0;k<n;k++) o[k]=m[lo+((u)a[k]&(c-1))]; else for(u k=0;k<n;k++){ u t=(u)a[k]; if(t>=c) t%=c; o[k]=m[lo+t]; } } return o;
    default: { const i*restrict a=reckon(h,q->a,e0,n,d+1),*restrict b; const Q_*y=&x->q[q->b]; int one=y->kind==K_NUM; i v=one?(i)y->base:0; b=one?0:reckon(h,q->b,e0,n,d+2);
        #define DOO(E) do{ if(one){ const i B=v; for(u k=0;k<n;k++){ i A=a[k]; o[k]=(E); } } else for(u k=0;k<n;k++){ i A=a[k],B=b[k]; o[k]=(E); } return o; }while(0)
        #define SHORT(E) do{ double D=v; for(u k=0;k<n;k++){ i A=a[k]; double f=A/D; i z=(i)f; z-=(double)z>f; o[k]=(E); } return o; }while(0)      /* a fraction of two whole numbers of 32 bits is never rounded up to a whole one in 53 bits */
        switch(q->op){ case ADD: DOO((i)((u)A+(u)B)); case SUB: DOO((i)((u)A-(u)B)); case MUL: DOO((i)((u)A*(u)B)); case AND: DOO(A&B); case OR: DOO(A|B); case XOR: DOO(A^B); case MIN: DOO(A<B?A:B); case MAX: DOO(A>B?A:B); case LT: DOO(A<B); case LE: DOO(A<=B); case EQ: DOO(A==B); case NE: DOO(A!=B); case SHL: DOO((i)((u)A<<((u)B&31))); case SHR: DOO(A>>((u)B&31));
            case DIV: if(one&&v&&v!=-1) SHORT(z); DOO(af_div(A,B)); default: if(one&&v&&v!=-1) SHORT((i)((u)A-(u)z*(u)v)); DOO(af_mod(A,B)); } } } }
/* the notes of round e of statement z stand here; what the trail would have forgotten again by the end is not written at all */
static void word(const Nx*x,U at,i v){ if(at>=x->keep) x->r->trail[at&x->r->trmask]=v; }
static void noted(const Nx*x,U at,u step,I e0,u n,I place,I si,const i*old){ i*T=x->r->trail; u K=x->r->trmask; U p=at+(U)e0*step; u k=0; if(p<x->keep){ U miss=step?(x->keep-p)/step:0; k=miss<n?(u)miss:n; for(;k<n&&p+(U)k*step<x->keep;k++) word(x,p+(U)k*step+1,old[k]); }
    for(;k<n;k++){ U q=p+(U)k*step; T[q&K]=(i)(place+si*(I)k); T[(q+1)&K]=old[k]; } }
static void doit(Hd*h,int z,I e0,u n,U at,u step,i*sums){ const Nx*x=h->x; const Ac*w=&x->st[z].w; I place=w->base+w->sj*h->j+w->si*e0; i*t=x->m+place; I s=w->si; u op=x->st[z].op; const i*v=reckon(h,(u)x->st[z].v,e0,n,0); i*o=h->buf[DEEP-1];
    if(w->sum&&n){ u a=0; if(op==MIX) for(u k=0;k<n;k++) a^=(u)v[k]; else for(u k=0;k<n;k++) a+=(u)v[k]; if(op==DEC) a=0-a; if(w->sum==2) sums[z]=(i)(op==MIX?(u)sums[z]^a:(u)sums[z]+a); else *t=(i)(op==MIX?(u)*t^a:(u)*t+a); return; }
    if(x->st[z].log&&at+(U)(e0+n)*step+2>x->keep){ const i*q=t; if(s!=1){ for(u k=0;k<n;k++) o[k]=t[(I)k*s]; q=o; } noted(x,at,step,e0,n,place,s,q); }
    if(s==1) switch(op){ case SET: memmove(t,v,(size_t)n*4); break; case INC: for(u k=0;k<n;k++) t[k]=(i)((u)t[k]+(u)v[k]); break; case DEC: for(u k=0;k<n;k++) t[k]=(i)((u)t[k]-(u)v[k]); break; default: for(u k=0;k<n;k++) t[k]^=v[k]; }
    else for(u k=0;k<n;k++){ i*y=t+(I)k*s; *y=op==SET?v[k]:op==INC?(i)((u)*y+(u)v[k]):op==DEC?(i)((u)*y-(u)v[k]):*y^v[k]; } }
static void joined(Nx*x,const i*sums){ for(int z=0;z<x->N->ns;z++) if(x->st[z].w.sum==2){ i*t=x->sums+z; if(x->st[z].op==MIX) __atomic_fetch_xor(t,sums[z],__ATOMIC_SEQ_CST); else __atomic_fetch_add(t,sums[z],__ATOMIC_SEQ_CST); } }
static void rounds(void*c,u from,u to){ Nx*x=c; const Nest*N=x->N; Hd h; h.x=x; h.j=0; h.lp=-1; i sums[MAXST]={0}; memset(h.ok,0,(size_t)x->nq);
    if(!x->two){ for(u e=from*BLOCK,z1=to*BLOCK<x->n[0]?to*BLOCK:x->n[0];e<z1;e+=BLOCK){ u n=z1-e<BLOCK?z1-e:BLOCK; for(int z=0;z<N->ns;z++) doit(&h,z,e,n,x->tr+x->st[z].words,x->wr,sums); } joined(x,sums); return; }
    for(u j=from;j<to;j++){ h.j=j; U t0=x->tr+(U)j*x->wr; i none[1]; for(int z=0;z<N->ns;){ int lp=N->st[z].lp,y=z; while(y<N->ns&&N->st[y].lp==lp&&(lp>=0||y==z)) y++; h.lp=lp; memset(h.ok,0,(size_t)x->nq); u n=lp<0?1:x->n[lp];
            if(lp>=0){ none[0]=x->prev[lp]<0?(j?(i)x->n[-1-x->prev[lp]]:x->old0[lp]):(i)x->n[x->prev[lp]]; word(x,t0+x->setlp[lp],(i)x->cad[lp]); word(x,t0+x->setlp[lp]+1,none[0]); }
            for(u e=0;e<n;e+=BLOCK){ u k=n-e<BLOCK?n-e:BLOCK; for(int g=z;g<y;g++) doit(&h,g,e,k,t0+(lp<0?0:x->atlp[lp])+x->st[g].words,lp<0?0:N->lp[lp].words,sums); }
            if(lp>=0){ U p=t0+x->atlp[lp]+(U)n*N->lp[lp].words; word(x,p,(i)n); word(x,p+1,0); } z=y; } } joined(x,sums); }
typedef struct { U mark; I left; U tr,lim; } Here;
static int tried(Run*r,const Nest*M,Here*at){
    const Piece*P=M->P; if(at->left<(af_eager?1:4000)||(P[M->c0].op==LOC&&P[M->c0].a>=r->size)) return 1;
    { u c0=P[M->c0].op==CELL?P[M->c0].a:r->base+P[M->c0].a; U k=0; Nx y; y.r=r; y.N=M; y.m=r->m; y.two=M->two; if(M->two){ for(int z=0;z<M->nl;z++) if(hangs(&y,M->lp[z].bound,z)) return 0; else { i b=slow(&y,M->lp[z].bound,z,0,0); if(b<(af_eager?1:16)) return 1; k+=(U)b; } if(hangs(&y,M->bound0,-1)) return 0; if(((I)slow(&y,M->bound0,-1,0,0)-r->m[c0])*(I)k<(af_eager?1:1024)) return 1; } }
    Nx X; Nx*x=&X; x->r=r; x->N=M; x->m=r->m; x->two=M->two; x->j0=x->i0=0; x->R=1; x->nq=x->na=x->bad=0;
    
    if(hangs(x,M->bound0,-1)) return 0; u c0=P[M->c0].op==CELL?P[M->c0].a:r->base+P[M->c0].a; I from=r->m[c0],rem=(I)slow(x,M->bound0,-1,0,0)-from; if(rem<(M->two||af_eager?2:512)) return 1; U ticks=M->ticks; u words=M->words; U each=1;
    if(M->two){ words=0; ticks=0; each=0; int nl=0; for(int j=0;j<M->nl;j++){ u b=M->lp[j].bound; if(hangs(x,b,j)) return 0; i k=slow(x,b,j,0,0); if(k<1||k>1<<24) return 0; x->n[j]=(u)k; } 
        /* the round again, in order: ticks, and where each note stands */
        int last=-1; ticks=M->ticks; for(int z=0;z<M->ns;z++){ int lp=M->st[z].lp; if(lp<0){ x->st[z].words=words; words+=2*(P[M->st[z].node].k&1); each+=8; last=-1; continue; } x->st[z].words=M->st[z].words; if(lp!=last){ U w=(U)x->n[lp]*M->lp[lp].words; if(w>1u<<26) return 0; x->setlp[lp]=words; words+=2; x->atlp[lp]=words; words+=(u)w+2; ticks+=(U)x->n[lp]*M->lp[lp].ticks; last=lp; nl++; } each+=x->n[lp]; if(words>1u<<28) return 0; }
        if(nl!=M->nl) return 0; for(int j=0;j<M->nl;j++){ u c=M->lp[j].cnt; if(P[c].op==LOC&&P[c].a>=r->size) return 0; x->cad[j]=P[c].op==CELL?P[c].a:r->base+P[c].a; x->old0[j]=r->m[x->cad[j]]; x->prev[j]=-1; for(int k=0;k<M->nl;k++) if(k<j&&same(P,M->lp[k].cnt,c)) x->prev[j]=k; if(x->prev[j]<0){ int l=j; for(int k=j;k<M->nl;k++) if(same(P,M->lp[k].cnt,c)) l=k; x->prev[j]=-1-l; } } }
    else { for(int z=0;z<M->ns;z++) x->st[z].words=M->st[z].words; each=(U)M->ns; }
    U can=(U)at->left/ticks; if(at->lim!=~(U)0){ U room=at->lim>at->tr?at->lim-at->tr:0; if(words&&room/words<can) can=room/words; } if((U)rem>can) rem=(I)can; if(rem>1<<26) rem=1<<26; if((U)rem*each<(af_eager?1u:1024u)) return 1;
    if(M->two){ x->R=(u)rem; x->j0=from; if(rem<2) return 1; } else { x->i0=from; x->n[0]=(u)rem; }
    looks(x,M->bound0,M->two?-1:0); for(int j=0;j<M->nl;j++) looks(x,M->lp[j].bound,j);
    U ops=0; for(int z=0;z<M->ns;z++){ const Piece*p=&P[M->st[z].node]; int lp=M->two?M->st[z].lp:0; if(!M->two) lp=-2; int L=M->two?lp:0; x->st[z].lp=L; x->st[z].op=p->op; x->st[z].log=p->k&1; (void)lp;
        int q0=x->nq; Ac w; if(M->two){ w=spotted(x,p->a,lp,1); looks(x,p->b,lp); const Piece*t=&P[p->a]; if(t->op==AT||t->op==LAT) looks(x,t->b,lp); else if(t->op==REF){ looks(x,t->a,lp); looks(x,t->b,lp); } x->st[z].v=plan(x,p->b,lp); } else { w=spotted(x,p->a,0,1); looks(x,p->b,0); const Piece*t=&P[p->a]; if(t->op==AT||t->op==LAT) looks(x,t->b,0); else if(t->op==REF){ looks(x,t->a,0); looks(x,t->b,0); } x->st[z].v=plan(x,p->b,0); }
        if(w.wild||x->bad) return 0; u nn=w.n; if(nn>1&&!w.si){ if(p->op==SET||p->k&1) return 0; w.sum=x->R>1&&w.sj?1:2; } if(x->R>1&&!w.sj){ if(w.si||p->op==SET||p->k&1) return 0; w.sum=2; } saw(x,w); if(x->bad) return 0; x->st[z].w=w; ops+=(U)nn*(u)(x->nq-q0+2); }
    Ac c={0}; c.write=1; c.lo=c0; c.hi=c0+1; c.base=c0; c.n=1; c.lp=-3; for(int z=0;z<x->na;z++){ if(x->ac[z].lo<=c0&&c0<x->ac[z].hi) return 0; for(int j=0;j<M->nl;j++) if(x->ac[z].lo<=x->cad[j]&&x->cad[j]<x->ac[z].hi) return 0; }
    for(int a=0;a<x->na;a++) if(x->ac[a].write) for(int b=0;b<x->na;b++) if(a!=b){ const Ac*A=&x->ac[a],*B=&x->ac[b]; if(B->write&&b<a) continue; if(A->sum||B->sum){ if(!(A->hi<=B->lo||B->hi<=A->lo)) return 0; continue; } if(clash(x,A,B)) return 0; }
    if(x->R>1) for(int a=0;a<x->na;a++){ const Ac*A=&x->ac[a]; if(A->write&&A->sum!=2){ I e=A->si*((I)A->n-1),g=A->sj; if(e<0) e=-e; if(g<0) g=-g; if(e>=g) return 0; } }
    x->tr=at->tr; x->wr=words; U end=at->tr+(U)rem*words,ring=(U)r->trmask+1; x->keep=end>ring?end-ring:0; memset(x->sums,0,sizeof x->sums); u parts=M->two?(u)rem:((u)rem+BLOCK-1)/BLOCK; U work=ops*(M->two?(U)rem:1)*2; if(af_eager>1) for(u q=parts;q--;) rounds(x,q,q+1); else if(af_share&&(work>=150000||af_eager)&&parts>1) af_share(rounds,x,parts,work); else rounds(x,0,parts);
    for(int z=0;z<M->ns;z++) if(x->st[z].w.sum==2){ i*t=r->m+x->st[z].w.base; *t=x->st[z].op==MIX?*t^x->sums[z]:(i)((u)*t+(u)x->sums[z]); }
    for(int j=0;j<M->nl;j++) r->m[x->cad[j]]=(i)x->n[j]; r->m[c0]=(i)((u)r->m[c0]+(u)rem); af_blocks++; at->mark+=(U)rem; at->left-=(I)((U)rem*ticks); at->tr=end; return 1; }
/* a loop that was refused sixteen times running is asked only now and then */
static void rows(Run*r,Nest*M,Here*at){ if(!af_eager&&M->missed>=16&&++M->missed%64) return; if(tried(r,M,at)) M->missed=M->missed<16?0:M->missed; else if(M->missed<16) M->missed++; }
