/* Strikes the core with lives made by lot: any joining that is accepted must run, be undoable, be cut anywhere, and be the same each time. */
#include "../core/alphaframer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CELLS 24
#define CAP 6000
#define TR (1<<18)
static uint64_t x; static uint32_t rnd(uint32_t n){ x^=x<<13; x^=x>>7; x^=x<<17; return (uint32_t)((x>>20)%n); }
static Piece P[CAP],Q[CAP],Z[CAP]; static uint32_t T[16384],T2[16384]; static Frame F[3000],G[3000],H[3000]; static int32_t A[TR],B[TR];
static int32_t hear(void*w,int32_t p){ uint32_t*n=w; return (int32_t)((*n)++*2654435761u>>20)^p; }
static uint64_t talk; static void say(void*w,int32_t p,int32_t v){ (void)w; talk=talk*1099511628211ull+(uint32_t)p*31u+(uint32_t)v+1; }
int main(int c,char**v){ x=c>1?strtoull(v[1],0,10)*2654435761u+88172645463325252ull:1; int worlds=c>2?atoi(v[2]):300; long done=0,cutoff=0,undone=0,notback=0,bad=0,split=0,tear=0,made=0,tries=0,did[NOPS]={0},slips=0;
    for(int w=0;w<worlds;w++){ Shelf s; af_init(&s,P,CAP,T,16384,CELLS); uint32_t val[3000],nv=0,d[3000],nd=0,ar[200],na=0;
        for(int q=0;q<CELLS;q++) val[nv++]=af_join(&s,CELL,0,(uint32_t)q,0,0); for(int q=-3;q<12;q++) val[nv++]=af_join(&s,NUM,0,(uint32_t)q,0,0);
        for(int q=0;q<60;q++){ uint32_t n=af_join(&s,ARR,0,rnd(CELLS),0,1+rnd(9)); if(n!=NONE) ar[na++]=n; } d[nd++]=af_join(&s,NOP,0,0,0,0);
        for(int q=0;q<2500;q++){ static const int D[]={INC,DEC,MIX,SET,SWAP,THEN,THEN,THEN,AGAIN,IF,TRY,HEAR,SAY,FLOW,GROW,LOOK,MAKE,DO}; int op=q%3?D[rnd(18)]:(rnd(4)?(int)(ADD+rnd(NE-ADD+1)):AT); uint32_t a,b,e; tries++;
            #define V val[rnd(nv)]
            #define O d[rnd(nd)]
            a=V;b=V;e=V; if(op==AT){ a=rnd(CELLS); e=1+rnd(8);} if(op==THEN){a=O;b=O;} if(op==AGAIN) b=O; if(op==IF){b=O;e=O;} if(op==TRY) a=O; if(op==FLOW||op==GROW){a=ar[rnd(na)];b=ar[rnd(na)];e=ar[rnd(na)];} if(op==MAKE) b=ar[rnd(na)];
            if(op!=AT&&op<32&&!rnd(3)) a=val[rnd(24)]; if(op>=INC&&op<=SWAP&&rnd(4)) a=val[rnd(24)];
            uint32_t n=af_join(&s,op,(int)rnd(64),a,b,e); if(n==NONE) continue; made++; did[op]++; if(op<32){ if(nv<3000) val[nv++]=n; } else if(nd<3000) d[nd++]=n; }
        uint32_t n0=s.n; memcpy(Q,P,sizeof P);
        /* a torn file */ { uint32_t cut=rnd(n0); memcpy(Z,P,sizeof P); ((uint8_t*)&Z[cut])[rnd(20)]^=(uint8_t)(1u<<rnd(8)); Shelf z; af_init(&z,Z,CAP,T2,16384,CELLS); uint32_t g=af_load(&z,n0); if(g!=cut||memcmp(Z,P,cut*sizeof(Piece))) tear++; }
        for(int t=0;t<300;t++){ uint32_t n=d[rnd(nd)]; int32_t m0[CELLS],m1[CELLS],m2[CELLS]; for(int q=0;q<CELLS;q++) m0[q]=(int32_t)rnd(rnd(3)?9:4000000000u)-(rnd(2)?3:0);
            memcpy(m1,m0,sizeof m0); memcpy(m2,m0,sizeof m0); uint32_t w1=7,w2=7; int64_t lim=1+rnd(rnd(2)?60:20000);
            Run r={m1,F,0,3000,A,TR-1,0,0,0,0,hear,say,&w1}; memcpy(P,Q,sizeof P); af_init(&s,P,CAP,T,16384,CELLS); af_load(&s,n0); talk=0; af_start(&r,&s,n); int e=af_go(&r,&s,lim); uint64_t t1=talk; uint32_t n1=s.n; slips+=r.slips;
            /* the same again, in bits, everything carried out and in between, until the same tick */
            Run k={m2,G,0,3000,B,TR-1,0,0,0,0,hear,say,&w2}; af_init(&s,P,CAP,T,16384,CELLS); memcpy(P,Q,sizeof P); af_load(&s,n0); talk=0; af_start(&k,&s,n); while(k.top&&k.ticks<r.ticks){ int64_t g=1; af_go(&k,&s,g); memcpy(H,G,k.top*sizeof(Frame)); memset(G,0xA5,sizeof G); memcpy(G,H,k.top*sizeof(Frame)); }
            if(memcmp(m1,m2,sizeof m1)||k.ticks!=r.ticks||k.tr!=r.tr||t1!=talk||s.n!=n1||k.top!=r.top||k.slips!=r.slips) split++;
            if(e==0){ done++; if(!af_undo(&r,&s,n,0)){ notback++; continue; } } else { cutoff++; if(!af_turn_back(&r,&s,0)){ notback++; continue; } }
            if(r.tr>TR) { bad++; continue; } if(af_go(&r,&s,1ll<<40)||memcmp(m1,m0,sizeof m0)||r.tr) bad++; else undone++; } }
    printf("joinings tried %ld, made %ld\nlives: finished %ld, cut off %ld | came home exactly %ld, could not go back (had spoken, or too long ago) %ld, WRONG %ld\ncut into single ticks and carried over: WRONG %ld | torn files: WRONG %ld of %d | do/try let be %ld\nkinds used:",tries,made,done,cutoff,undone,notback,bad,split,tear,worlds,slips); for(int q=0;q<NOPS;q++) if(did[q]) printf(" %d:%ld",q,did[q]); puts(""); return bad||split||tear; }
