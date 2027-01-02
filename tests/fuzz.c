/* Strikes the core with lives made by lot.  One life runs in whole pieces, its twin cut into bits, and both may turn back at any moment, many runs deep. */
#include "../core/alphaframer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define NAMED 36
#define CELLS 76
#define CAP 6000
#define ST 1400
static uint64_t x; static uint32_t rnd(uint32_t n){ x^=x<<13; x^=x>>7; x^=x<<17; return (uint32_t)((x>>20)%n); }
static int32_t hear(void*w,int32_t p){ uint32_t*n=w; return (int32_t)((*n)++*2654435761u>>20)^p; }
static int32_t ask(void*w,int32_t d,const int32_t*q,uint32_t nq,int32_t*a,uint32_t na){ uint32_t*n=w; uint32_t h=(uint32_t)d+*n; (*n)++; for(uint32_t z=0;z<nq;z++) h=h*31+(uint32_t)q[z]; for(uint32_t z=0;z<na;z++) a[z]=(int32_t)((h+z)*2654435761u>>9); return (int32_t)(h%12)-1; }
typedef struct { Shelf s; Piece p[CAP]; uint32_t tab[16384]; Run r; Frame st[ST],keep[ST]; int32_t m[CELLS],*trail; uint32_t ears; uint64_t talk; } Life;
static uint64_t *mouth; static void say(void*w,int32_t p,int32_t v){ (void)w; *mouth=*mouth*1099511628211ull+(uint32_t)p*31u+(uint32_t)v+1; }
#ifdef FAST
#include "../core/native.h"
#include <string.h>
static Native N; static long fast=0; static Life*quick;      /* life B goes as machine code it writes itself, life A never */
static void anew(Life*l){ uint32_t c=l->s.cap; if(N.hard){ memset(N.hard,0,CAP*sizeof*N.hard); memset(N.state,0,CAP); N.at=N.keep=0; fast+=N.made; N.made=0; N.melts=l->s.melts; } l->s.cap=CAP; l->r.hard=0; N.fresh=l->s.fresh+1; af_native(&N,&l->r,&l->s,1); l->s.cap=c; }
#endif
static int go(Life*l,int64_t t){
#ifdef FAST
    if(l==quick) af_native(&N,&l->r,&l->s,!rnd(3));
#endif
 mouth=&l->talk; return af_go(&l->r,&l->s,t); }
static Life A,B;
static int same(void){ return !memcmp(A.m,B.m,sizeof A.m)&&A.r.ticks==B.r.ticks&&A.r.tr==B.r.tr&&A.r.owe==B.r.owe&&A.r.top==B.r.top&&A.r.base==B.r.base&&A.r.slips==B.r.slips&&A.talk==B.talk&&A.s.n==B.s.n&&A.s.holes==B.s.holes&&A.r.trial==B.r.trial&&A.r.said==B.r.said; }
/* Melts at any moment, and reckons by itself, from the outside in, what had to stay. */
static long melts=0,hot=0,intry=0,took=0,wrongly=0; static int r_try(Life*l){ return l->r.trial!=0; }
static int melt_right(Life*l){ static Piece was[CAP]; static uint8_t keep[CAP]; static uint32_t todo[CAP*4+CELLS+4096*4]; uint32_t n=l->s.n,k=0; Run*r=&l->r; memcpy(was,l->p,n*sizeof(Piece)); memset(keep,0,n);
    for(uint32_t j=0;j<l->s.born;j++) todo[k++]=j; for(int j=0;j<CELLS;j++) todo[k++]=(uint32_t)l->m[j]; for(uint32_t j=0;j<r->top;j++){ todo[k++]=l->st[j].node; todo[k++]=(uint32_t)l->st[j].k; } todo[k++]=r->last;
    uint64_t lo=r->tr; for(uint32_t j=r->top;j--;) if(l->p[l->st[j].node].op==TRY&&!l->st[j].back&&(l->st[j].ph||l->st[j].run)) lo=l->st[j].mark-5; int big=r->tr-lo>4000; if(big) return 1; for(uint64_t t=lo;t<r->tr;t++) todo[k++]=(uint32_t)l->trail[t&r->trmask];
    while(k){ uint32_t q=todo[--k]; if(q>=n||keep[q]) continue; keep[q]=1; if(was[q].op==GONE) continue; todo[k++]=was[q].a; todo[k++]=was[q].b; todo[k++]=was[q].c; }
    if(r->top) hot++; melts++; af_melt(r,&l->s); if(r->low<lo) return 0; for(uint32_t j=0;j<n;j++) if(keep[j]?memcmp(&was[j],&l->p[j],sizeof(Piece))!=0:l->p[j].op!=GONE) return 0;
    for(uint32_t j=0;j<n;j++) if(l->p[j].op!=GONE){ const Piece*q=&l->p[j]; if(af_join(&l->s,q->op,q->k,q->a,q->b,q->c)!=j) return 0; } return l->s.n==n; }
/* A life put together by hand, half way through anything, on a shelf full of holes, where parts often lie above what they are part of. */
static Life H; static int32_t htrail[1024];
static int melt_staged(const Life*from){ H=*from; H.s.p=H.p; H.s.tab=H.tab; H.s.cap=CAP; H.s.born=40; Run*r=&H.r; H.trail=htrail; if(!af_born(r,H.m,CELLS,NAMED,H.st,ST,H.trail,1024)) return 0; for(int q=0;q<CELLS;q++) H.m[q]=-1;
    for(int round=0;round<6;round++){ uint32_t n=H.s.n; for(int q=0;q<CELLS;q++) H.m[q]=rnd(4)?-1:(int32_t)rnd(n); r->top=0; r->tr=r->low=0; r->trial=0; for(int q=0;q<40;q++) r->trail[r->tr++]=rnd(2)?-1:(int32_t)rnd(n);
        uint32_t tries[64],nt=0; for(uint32_t j=0;j<n&&nt<64;j++) if(H.p[j].op==TRY&&!rnd(3)) tries[nt++]=j;
        for(int q=(int)rnd(6);q--;){ Frame f={0}; f.node=rnd(n); while(H.p[f.node].op==GONE||H.p[f.node].op==TRY) f.node=rnd(n); f.k=rnd(2)?NONE:rnd(n); r->st[r->top++]=f; } if(nt&&rnd(2)){ Frame f={0}; f.node=tries[rnd(nt)]; f.k=NONE; f.ph=1; f.run=rnd(2); f.mark=5+rnd(30); r->st[r->top++]=f; } r->last=rnd(2)?NONE:rnd(n); r->going=r->top!=0;
        if(!melt_right(&H)) return 0;
        for(int q=0;q<400;q++){ uint32_t a=rnd(H.s.n),b=rnd(H.s.n); if(q%4) a=H.s.n-1-rnd(H.s.n/4+1); for(int w=0;w<200&&H.p[a].op==GONE;w++) a=rnd(H.s.n); for(int w=0;w<200&&H.p[b].op==GONE;w++) b=rnd(H.s.n); af_join(&H.s,THEN,0,a,b,0); af_join(&H.s,ADD,0,a,b,0); } } return 1; }
int main(int c,char**v){ x=c>1?strtoull(v[1],0,10)*2654435761u+88172645463325252ull:1; int worlds=c>2?atoi(v[2]):100; long runs=0,done=0,backs=0,deep=0,refused=0,bad=0,split=0,tear=0,lie=0,unsound=0,did[NOPS]={0},slips=0,melted=0;
    for(int w=0;w<worlds;w++){ uint32_t tz=1024u<<rnd(8); A.trail=malloc(tz*4ull); B.trail=malloc(tz*4ull); Shelf*s=&A.s; af_init(s,A.p,CAP,A.tab,16384,NAMED); static uint32_t val[4000],d[4000],ar[300],ag[200],bo[100]; uint32_t nv=0,nd=0,na=0,ng=0,nb=0;
        for(int q=0;q<NAMED;q++) val[nv++]=af_join(s,CELL,0,(uint32_t)q,0,0); for(int q=0;q<8;q++) val[nv++]=af_join(s,LOC,0,(uint32_t)q,0,0); for(int q=-3;q<14;q++) val[nv++]=af_join(s,NUM,0,(uint32_t)q,0,0); val[nv++]=af_join(s,TICKS,0,0,0,0);
        for(int q=0;q<60;q++){ uint32_t a=rnd(NAMED),n=1+rnd(9); int o=rnd(4)?ARR:LARR; n=af_join(s,o,0,o==LARR?a%6:a,0,n); if(n!=NONE) ar[na++]=n; } d[nd++]=af_join(s,NOP,0,0,0,0);
        #define V val[rnd(nv)]
        #define P0 val[rnd(32)]
        #define O d[rnd(nd)]
        for(int q=0;q<3000;q++){ static const int D[]={INC,DEC,MIX,SET,SWAP,THEN,THEN,THEN,THEN,AGAIN,IF,TRY,TRY,HEAR,SAY,FLOW,GROW,LOOK,MAKE,DO,CALL,CALL,ARG,BOUND,RREF,ASK}; static const int E[]={AT,LAT,REF,ADR}; int op=q%3?D[rnd(26)]:(rnd(3)?(int)(ADD+rnd(NE-ADD+1)):E[rnd(4)]); uint32_t a=V,b=V,e=V; int k=(int)rnd(64);
            if(op==AT||op==LAT){ a=op==AT?rnd(NAMED):rnd(8); e=1+rnd(8); } if(op==REF){ if(rnd(2)) a=af_join(s,ADR,0,P0,0,0); e=1+rnd(8); } if(op==ADR) a=P0; if(op==THEN){ a=O; b=O; } if(op==AGAIN) b=O; if(op==IF){ b=O; e=O; } if(op==TRY){ a=O; e=nb&&rnd(2)?bo[rnd(nb)]:NONE; }
            if(op==FLOW||op==GROW){ if(rnd(5)){ uint32_t g=1+rnd(3),h=1+rnd(3),y=af_join(s,ARR,0,rnd(4),0,g),wa=7+rnd(3),fn=op==GROW&&rnd(2)?24+rnd(3)-wa:0,W=rnd(4)?af_join(s,ARR,0,wa,fn,g*h):af_join(s,RREF,0,af_join(s,NUM,0,wa,0,0),fn,g*h),X=af_join(s,ARR,0,18+rnd(3),0,h); if(!rnd(3)) X=af_join(s,RREF,0,V,0,h); if(!rnd(4)) y=af_join(s,LARR,0,rnd(4),0,g); a=op==FLOW?y:W; b=op==FLOW?W:y; e=X; } else { a=ar[rnd(na)]; b=ar[rnd(na)]; e=ar[rnd(na)]; } }
            if(op==ASK){ a=rnd(3)?ar[rnd(na)]:NONE; e=rnd(3)?ar[rnd(na)]:NONE; } if(op==MAKE) b=ar[rnd(na)]; if((op==DO||op==CALL)&&rnd(5)){ b=O; a=af_join(s,NUM,0,b,0,0); } if(op==CALL){ b=ng&&rnd(3)?ag[rnd(ng)]:NONE; e=rnd(12); } if(op==ARG) b=ng&&rnd(2)?ag[rnd(ng)]:NONE; if(op==BOUND){ b=rnd(2)?ar[rnd(na)]:NONE; k=rnd(2); } if(op==TRY&&e!=NONE&&e<s->n) k=s->p[e].k; if(op==RREF){ e=1+rnd(6); k=rnd(2)&&!(q%2); if(k&&rnd(2)) b=af_join(s,NUM,0,rnd(8),0,0); }
            if((op<=NE&&op!=AT&&op!=LAT&&op!=REF&&op!=ADR&&!rnd(3))||(op>=INC&&op<=SWAP&&rnd(4))) a=P0; if(op==SWAP&&rnd(3)) b=P0; if(op==HEAR||op==LOOK||op==MAKE) a=P0;
            uint32_t n=af_join(s,op,k,a,b,e); if(n==NONE) continue; did[op]++; if(op<ARR){ if(nv<4000) val[nv++]=n; } else if(op==RREF){ if(na<300) ar[na++]=n; } else if(op==ARG){ if(ng<200) ag[ng++]=n; } else if(op==BOUND){ if(nb<100) bo[nb++]=n; } else if(nd<4000) d[nd++]=n; }
        uint32_t n0=s->n; { static Piece Z[CAP]; static uint32_t T[16384]; uint32_t cut=rnd(n0); memcpy(Z,A.p,sizeof Z); ((uint8_t*)&Z[cut])[rnd(20)]^=(uint8_t)(1u<<rnd(8)); Shelf z; af_init(&z,Z,CAP,T,16384,NAMED); uint32_t g=af_load(&z,n0); if(g!=cut||memcmp(Z,A.p,cut*sizeof(Piece))) tear++; }
        if(!melt_staged(&A)) wrongly++;
        memcpy(B.p,A.p,sizeof A.p); af_init(&B.s,B.p,CAP,B.tab,16384,NAMED); af_load(&B.s,n0); { uint32_t room=rnd(3)?rnd(12):0; if(rnd(4)){ A.s.cap=B.s.cap=n0+room; } A.s.born=B.s.born=n0-rnd(2)*rnd(n0/8); }
#ifdef FAST
        quick=&B; anew(&B);
#endif
        for(int q=0;q<CELLS;q++) A.m[q]=B.m[q]=(int32_t)rnd(rnd(3)?9:4000000000u)-(rnd(2)?3:0);
        int left=400; again: {} Life*L[2]={&A,&B}; for(int z=0;z<2;z++){ Life*l=L[z]; af_born(&l->r,l->m,CELLS,NAMED,l->st,ST,l->trail,tz); l->r.hear=hear; l->r.say=say; l->r.ask=ask; l->ears=7; l->r.who=&l->ears; l->talk=0; }
        static int32_t was[500][CELLS]; static uint64_t spoke[500]; int h; h=0;      /* how the cells were before each run that stands */
        for(;left>0&&h<499;left--){ memcpy(was[h],A.m,sizeof A.m); spoke[h]=A.talk*31+A.ears; h++; uint32_t n=d[rnd(nd)]; int a=af_start(&A.r,s,n),b=af_start(&B.r,&B.s,n); if(a==b&&!a&&A.s.born<n0){ h--; continue; } if(a!=b||!a){ lie++; break; } runs++;
            int e=1; for(int part=0;part<2&&e;part++){ int64_t lim=1+rnd(rnd(2)?60:9000); uint64_t k0=A.r.ticks,w0=A.r.owe; e=go(&A,lim); if(A.r.ticks-k0+w0-A.r.owe>(uint64_t)lim) lie++; /* more was done than it was given ticks for */ int64_t l=lim; while(l>0){ int64_t g=1+rnd(rnd(2)?3:50); if(g>l) g=l; go(&B,g); l-=g; if(!rnd(20)){ memcpy(B.keep,B.st,sizeof B.st); memset(B.st,0xA5,sizeof B.st); memcpy(B.st,B.keep,B.r.top*sizeof(Frame)); if(!af_sound(&B.r,&B.s)) unsound++; } } if(!same()) { split++; break; } if(!rnd(5)){ uint32_t g0=A.s.holes; if(r_try(&A)) intry++; if(!melt_right(&A)||!melt_right(&B)) wrongly++; took+=A.s.holes-g0; if(!same()){ split++; break; } } }
            if(!e) done++; int must=e||!rnd(3); int level=0;
            while(must||(level&&rnd(3)&&h)){ if(!h) break; must=0; int32_t m0[CELLS]; memcpy(m0,A.m,sizeof m0); uint64_t tr=A.r.tr; int ok=af_undo(&A.r,s); int okb=af_undo(&B.r,&B.s); if(ok!=okb) split++; if(ok&&spoke[h-1]!=A.talk*31+A.ears) lie++;
                if(!ok){ refused++; if(memcmp(m0,A.m,sizeof m0)||tr!=A.r.tr||(spoke[h-1]==A.talk*31+A.ears&&A.r.begun>=A.r.low+3)) lie++; /* cannot go back: a new run begins with the cells as they are */ slips+=A.r.slips; if(lie||split) goto next; goto again; }
                if(!rnd(4)) { if(go(&A,1+rnd(50))) af_undo(&A.r,s); } if(go(&A,1ll<<40)) bad++; while(go(&B,1+rnd(rnd(3)?400:5))) {} h--; backs++; if(level) deep++; level++; if(memcmp(A.m,was[h],NAMED*4)||memcmp(A.m,was[h],sizeof A.m)||A.r.trial||A.r.wlen!=NONE||A.r.size) bad++; if(memcmp(A.m,B.m,sizeof A.m)||A.r.tr!=B.r.tr) split++; B.r.ticks=A.r.ticks; } }
        next: { static Piece Z[CAP]; static uint32_t T[16384]; memcpy(Z,A.p,A.s.n*sizeof(Piece)); Shelf z; af_init(&z,Z,CAP,T,16384,NAMED); uint32_t g=af_load(&z,A.s.n); if(g!=A.s.n||z.holes!=A.s.holes||memcmp(Z,A.p,g*sizeof(Piece))||memcmp(A.p,B.p,g*sizeof(Piece))) tear++; melted+=A.s.holes; }
        slips+=A.r.slips; free(A.trail); free(B.trail); }
#ifdef FAST
    printf("%ld pieces as machine code\n",fast+N.made);
#endif
    printf("runs %ld, finished %ld | turned back to the last bit %ld (%ld of them further than one run), refused %ld | WRONG: home %ld, slicing %ld, refusal %ld, torn file %ld of %d, sound life called unsound %ld | let be %ld, holes at the end %ld\nkinds:",runs,done,backs,deep,refused,bad,split,lie,tear,worlds,unsound,slips,melted); for(int q=0;q<NOPS;q++) if(did[q]) printf(" %d:%ld",q,did[q]); puts(""); printf("melted on purpose %ld times (%ld while something was going on, %ld inside a try), %ld pieces let go, WRONGLY %ld\n",melts,hot,intry,took,wrongly); return bad||split||tear||lie||unsound||wrongly; }
