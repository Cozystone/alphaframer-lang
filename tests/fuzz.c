/* Strikes the core with lives made by lot.  One life runs in whole pieces, its twin cut into bits, and both may turn back at any moment, many runs deep. */
#include "../core/alphaframer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define NAMED 24
#define CELLS 64
#define CAP 6000
#define ST 1400
static uint64_t x; static uint32_t rnd(uint32_t n){ x^=x<<13; x^=x>>7; x^=x<<17; return (uint32_t)((x>>20)%n); }
static int32_t hear(void*w,int32_t p){ uint32_t*n=w; return (int32_t)((*n)++*2654435761u>>20)^p; }
static int32_t ask(void*w,int32_t d,const int32_t*q,uint32_t nq,int32_t*a,uint32_t na){ uint32_t*n=w; uint32_t h=(uint32_t)d+*n; (*n)++; for(uint32_t z=0;z<nq;z++) h=h*31+(uint32_t)q[z]; for(uint32_t z=0;z<na;z++) a[z]=(int32_t)((h+z)*2654435761u>>9); return (int32_t)(h%12)-1; }
typedef struct { Shelf s; Piece p[CAP]; uint32_t tab[16384]; Run r; Frame st[ST],keep[ST]; int32_t m[CELLS],*trail; uint32_t ears; uint64_t talk; } Life;
static uint64_t *mouth; static void say(void*w,int32_t p,int32_t v){ (void)w; *mouth=*mouth*1099511628211ull+(uint32_t)p*31u+(uint32_t)v+1; }
static int go(Life*l,int64_t t){ mouth=&l->talk; return af_go(&l->r,&l->s,t); }
static Life A,B;
static int same(void){ return !memcmp(A.m,B.m,sizeof A.m)&&A.r.ticks==B.r.ticks&&A.r.tr==B.r.tr&&A.r.owe==B.r.owe&&A.r.top==B.r.top&&A.r.base==B.r.base&&A.r.slips==B.r.slips&&A.talk==B.talk&&A.s.n==B.s.n&&A.r.trial==B.r.trial&&A.r.said==B.r.said; }
int main(int c,char**v){ x=c>1?strtoull(v[1],0,10)*2654435761u+88172645463325252ull:1; int worlds=c>2?atoi(v[2]):100; long runs=0,done=0,backs=0,deep=0,refused=0,bad=0,split=0,tear=0,lie=0,unsound=0,did[NOPS]={0},slips=0;
    for(int w=0;w<worlds;w++){ uint32_t tz=1024u<<rnd(8); A.trail=malloc(tz*4ull); B.trail=malloc(tz*4ull); Shelf*s=&A.s; af_init(s,A.p,CAP,A.tab,16384,NAMED); static uint32_t val[4000],d[4000],ar[300],ag[200],bo[100]; uint32_t nv=0,nd=0,na=0,ng=0,nb=0;
        for(int q=0;q<NAMED;q++) val[nv++]=af_join(s,CELL,0,(uint32_t)q,0,0); for(int q=0;q<8;q++) val[nv++]=af_join(s,LOC,0,(uint32_t)q,0,0); for(int q=-3;q<14;q++) val[nv++]=af_join(s,NUM,0,(uint32_t)q,0,0); val[nv++]=af_join(s,TICKS,0,0,0,0);
        for(int q=0;q<60;q++){ uint32_t a=rnd(NAMED),n=1+rnd(9); int o=rnd(4)?ARR:LARR; n=af_join(s,o,0,o==LARR?a%6:a,0,n); if(n!=NONE) ar[na++]=n; } d[nd++]=af_join(s,NOP,0,0,0,0);
        #define V val[rnd(nv)]
        #define P0 val[rnd(32)]
        #define O d[rnd(nd)]
        for(int q=0;q<3000;q++){ static const int D[]={INC,DEC,MIX,SET,SWAP,THEN,THEN,THEN,THEN,AGAIN,IF,TRY,TRY,HEAR,SAY,FLOW,GROW,LOOK,MAKE,DO,CALL,CALL,ARG,BOUND,RREF,ASK}; static const int E[]={AT,LAT,REF,ADR}; int op=q%3?D[rnd(26)]:(rnd(3)?(int)(ADD+rnd(NE-ADD+1)):E[rnd(4)]); uint32_t a=V,b=V,e=V; int k=(int)rnd(64);
            if(op==AT||op==LAT){ a=op==AT?rnd(NAMED):rnd(8); e=1+rnd(8); } if(op==REF){ if(rnd(2)) a=af_join(s,ADR,0,P0,0,0); e=1+rnd(8); } if(op==ADR) a=P0; if(op==THEN){ a=O; b=O; } if(op==AGAIN) b=O; if(op==IF){ b=O; e=O; } if(op==TRY){ a=O; e=nb&&rnd(2)?bo[rnd(nb)]:NONE; }
            if(op==FLOW||op==GROW){ if(rnd(5)){ uint32_t g=1+rnd(3),h=1+rnd(3),y=af_join(s,ARR,0,rnd(4),0,g),W=af_join(s,ARR,0,7+rnd(3),0,g*h),X=af_join(s,ARR,0,18+rnd(3),0,h); if(!rnd(3)) X=af_join(s,RREF,0,V,0,h); if(!rnd(4)) y=af_join(s,LARR,0,rnd(4),0,g); a=op==FLOW?y:W; b=op==FLOW?W:y; e=X; } else { a=ar[rnd(na)]; b=ar[rnd(na)]; e=ar[rnd(na)]; } }
            if(op==ASK){ a=rnd(3)?ar[rnd(na)]:NONE; e=rnd(3)?ar[rnd(na)]:NONE; } if(op==MAKE) b=ar[rnd(na)]; if((op==DO||op==CALL)&&rnd(5)){ b=O; a=af_join(s,NUM,0,b,0,0); } if(op==CALL){ b=ng&&rnd(3)?ag[rnd(ng)]:NONE; e=rnd(12); } if(op==ARG) b=ng&&rnd(2)?ag[rnd(ng)]:NONE; if(op==BOUND){ b=rnd(2)?ar[rnd(na)]:NONE; k=rnd(2); } if(op==TRY&&e!=NONE&&e<s->n) k=s->p[e].k; if(op==RREF){ e=1+rnd(6); k=rnd(2)&&!(q%2); if(k&&rnd(2)) b=af_join(s,NUM,0,rnd(8),0,0); }
            if((op<=NE&&op!=AT&&op!=LAT&&op!=REF&&op!=ADR&&!rnd(3))||(op>=INC&&op<=SWAP&&rnd(4))) a=P0; if(op==SWAP&&rnd(3)) b=P0; if(op==HEAR||op==LOOK||op==MAKE) a=P0;
            uint32_t n=af_join(s,op,k,a,b,e); if(n==NONE) continue; did[op]++; if(op<ARR){ if(nv<4000) val[nv++]=n; } else if(op==RREF){ if(na<300) ar[na++]=n; } else if(op==ARG){ if(ng<200) ag[ng++]=n; } else if(op==BOUND){ if(nb<100) bo[nb++]=n; } else if(nd<4000) d[nd++]=n; }
        uint32_t n0=s->n; { static Piece Z[CAP]; static uint32_t T[16384]; uint32_t cut=rnd(n0); memcpy(Z,A.p,sizeof Z); ((uint8_t*)&Z[cut])[rnd(20)]^=(uint8_t)(1u<<rnd(8)); Shelf z; af_init(&z,Z,CAP,T,16384,NAMED); uint32_t g=af_load(&z,n0); if(g!=cut||memcmp(Z,A.p,cut*sizeof(Piece))) tear++; }
        memcpy(B.p,A.p,sizeof A.p); af_init(&B.s,B.p,CAP,B.tab,16384,NAMED); af_load(&B.s,n0);
        for(int q=0;q<CELLS;q++) A.m[q]=B.m[q]=(int32_t)rnd(rnd(3)?9:4000000000u)-(rnd(2)?3:0);
        int left=400; again: {} Life*L[2]={&A,&B}; for(int z=0;z<2;z++){ Life*l=L[z]; af_born(&l->r,l->m,CELLS,NAMED,l->st,ST,l->trail,tz); l->r.hear=hear; l->r.say=say; l->r.ask=ask; l->ears=7; l->r.who=&l->ears; l->talk=0; }
        static int32_t was[500][CELLS]; static uint64_t spoke[500]; int h; h=0;      /* how the cells were before each run that stands */
        for(;left>0&&h<499;left--){ memcpy(was[h],A.m,sizeof A.m); spoke[h]=A.talk*31+A.ears; uint32_t n=d[rnd(nd)]; int a=af_start(&A.r,s,n),b=af_start(&B.r,&B.s,n); if(a!=b||!a){ lie++; break; } h++; runs++;
            int e=1; for(int part=0;part<2&&e;part++){ int64_t lim=1+rnd(rnd(2)?60:9000); uint64_t k0=A.r.ticks,w0=A.r.owe; e=go(&A,lim); if(A.r.ticks-k0+w0-A.r.owe>(uint64_t)lim) lie++; /* more was done than it was given ticks for */ int64_t l=lim; while(l>0){ int64_t g=1+rnd(rnd(2)?3:50); if(g>l) g=l; go(&B,g); l-=g; if(!rnd(20)){ memcpy(B.keep,B.st,sizeof B.st); memset(B.st,0xA5,sizeof B.st); memcpy(B.st,B.keep,B.r.top*sizeof(Frame)); if(!af_sound(&B.r,&B.s)) unsound++; } } if(!same()) { split++; break; } }
            if(!e) done++; int must=e||!rnd(3); int level=0;
            while(must||(level&&rnd(3)&&h)){ if(!h) break; must=0; int32_t m0[CELLS]; memcpy(m0,A.m,sizeof m0); uint64_t tr=A.r.tr; int ok=af_undo(&A.r,s); int okb=af_undo(&B.r,&B.s); if(ok!=okb) split++; if(ok&&spoke[h-1]!=A.talk*31+A.ears) lie++;
                if(!ok){ refused++; if(memcmp(m0,A.m,sizeof m0)||tr!=A.r.tr||(spoke[h-1]==A.talk*31+A.ears&&A.r.begun>=A.r.low+3)) lie++; /* cannot go back: a new run begins with the cells as they are */ slips+=A.r.slips; if(lie||split) goto next; goto again; }
                if(!rnd(4)) { if(go(&A,1+rnd(50))) af_undo(&A.r,s); } if(go(&A,1ll<<40)) bad++; while(go(&B,1+rnd(rnd(3)?400:5))) {} h--; backs++; if(level) deep++; level++; if(memcmp(A.m,was[h],NAMED*4)||memcmp(A.m,was[h],sizeof A.m)||A.r.trial||A.r.wlen!=NONE||A.r.size) bad++; if(memcmp(A.m,B.m,sizeof A.m)||A.r.tr!=B.r.tr) split++; B.r.ticks=A.r.ticks; } }
        next: slips+=A.r.slips; free(A.trail); free(B.trail); }
    printf("runs %ld, finished %ld | turned back to the last bit %ld (%ld of them further than one run), refused %ld | WRONG: home %ld, slicing %ld, refusal %ld, torn file %ld of %d, sound life called unsound %ld | let be %ld\nkinds:",runs,done,backs,deep,refused,bad,split,lie,tear,worlds,unsound,slips); for(int q=0;q<NOPS;q++) if(did[q]) printf(" %d:%ld",q,did[q]); puts(""); return bad||split||tear||lie||unsound; }
