/* ALPHAFRAMER, the language ATANOR is made of.  Core v0.2, 2027-01-02.  No allocation, no library, no floating point.
   A life is: cells (32-bit whole numbers that wrap round), a shelf of pieces, and a run.  Promises:
   1 every joining the core accepts runs: no bad address, no division by nothing, no crash   2 a piece never changes its meaning; the same joining is the same piece
   3 a run stops after the ticks it was given and goes on later, in this body or another; how it was sliced changes nothing
   4 what was done can be undone as far back as the trail remembers and as nothing was said or heard since; when it cannot, it says so and touches nothing
   5 the same life gives the same bits on every machine
   6 it can see itself: LOOK reads a piece, MAKE joins a new one, DO and CALL run it, all from inside a running life
   7 a TRY is a membrane: what fails leaves nothing behind.  It fails if it is not worth keeping, takes too long, writes outside the row it was given, speaks or listens, or outruns the trail.
     To IMAGINE (TRY with k 1) leaves nothing behind but one number: everything done in it is undone, and the answer is put where it was wanted; the lowest number there is if it came to nothing */
#pragma once
#include <stdint.h>
enum { NUM,CELL,AT,LOC,LAT,REF,ADR,TICKS, ADD,SUB,MUL,DIV,MOD,SHL,SHR,AND,OR,XOR,MIN,MAX,LT,LE,EQ,NE,    /* values */
       ARR,LARR,RREF, ARG,BOUND, GONE=31,                                                                          /* rows of cells; what a CALL hands over; the limits of a TRY */
       INC=32,DEC,MIX,SET,SWAP,THEN,AGAIN,IF,TRY,HEAR,SAY,FLOW,GROW,NOP,LOOK,MAKE,DO,CALL,ASK, NOPS };
#define NONE 0xffffffffu
typedef struct { uint8_t op,k; uint16_t w; uint32_t a,b,c,sum; } Piece;                   /* w: size of a value, depth of a doing */
typedef struct { Piece *p; uint32_t n,cap,*tab,mask,cells,born,holes,hole,probe,shy,fresh,melts; } Shelf;                       /* cells: how many can be named for good; those of the run above them are for calls */
typedef struct { uint64_t mark; uint32_t node,k; uint8_t back,ph,run,pad; uint32_t pad2; } Frame;
typedef struct Run Run;
typedef int (*Hard)(Run*,int64_t*left,uint64_t tlim);
struct Run { int32_t *m; Frame *st; int32_t *trail; Hard *hard; int32_t (*hear)(void*,int32_t); void (*say)(void*,int32_t,int32_t); void *who;
    int32_t (*ask)(void*,int32_t door,const int32_t*question,uint32_t nq,int32_t*answer,uint32_t na);      /* how many cells of the answer were filled, or less than 0 */
    uint64_t tr,low,said,begun,floor,dead,ticks,owe; uint32_t cells,stcap,trmask,top,last,base,size,trial,wlo,wlen,slips,going; uint64_t from; };     /* from: which round a fast loop is to go on with */
int  af_init(Shelf*,Piece*,uint32_t cap,uint32_t*tab,uint32_t tabsize,uint32_t cells);    /* tabsize: a power of two, more than cap */
uint32_t af_join(Shelf*,int op,int k,uint32_t a,uint32_t b,uint32_t c);                   /* NONE if it cannot be */
uint32_t af_load(Shelf*,uint32_t n);                                                      /* how many records on p[] were sound */
int  af_born(Run*,int32_t*m,uint32_t cells,uint32_t named,Frame*,uint32_t stcap,int32_t*trail,uint32_t trsize);     /* trsize: a power of two, 1024 or more */
int  af_sound(const Run*,const Shelf*);                                                   /* after waking: can this run be trusted not to go astray? */
int  af_start(Run*,const Shelf*,uint32_t node);                                           /* 1 if begun; only when nothing is going */
int  af_undo(Run*,const Shelf*);                                                          /* begin to undo: what is half done, or else the last thing done; again for the one before.  0: cannot, and nothing was touched */
uint32_t af_melt(Run*,Shelf*);                                                            /* lets go of every piece above the first `born` that no cell, no piece and nothing going on can still reach; what went before can then no longer be undone.  MAKE does it when the shelf is full */
int  af_go(Run*,Shelf*,int64_t ticks);                                                    /* 1 still going, 0 done */
int32_t af_value(const Run*,const Shelf*,uint32_t node);
#define AF_MARGIN 300     /* no single step notes more words than this */
static inline int32_t af_div(int32_t x,int32_t y){ return y==0?0:y==-1?(int32_t)(0u-(uint32_t)x):x/y-((x%y!=0)&&((x<0)!=(y<0))); }
static inline int32_t af_mod(int32_t x,int32_t y){ if(y==0||y==-1) return 0; int32_t z=x%y; return z&&((z<0)!=(y<0))?z+y:z; }
static inline int32_t af_shr(int32_t x,int32_t y){ uint32_t g=(uint32_t)y&31; return x<0?(int32_t)~(~(uint32_t)x>>g):(int32_t)((uint32_t)x>>g); }
void af_flow(int32_t*m,uint32_t y,uint32_t W,uint32_t x,uint32_t n,uint32_t c,uint32_t k,int neg);
void af_grow(int32_t*m,uint32_t W,uint32_t e,uint32_t x,uint32_t n,uint32_t c,uint32_t k,int neg);
void af_grow_fine(int32_t*m,uint32_t W,uint32_t R,uint32_t e,uint32_t x,uint32_t n,uint32_t c,uint32_t k,int neg);
void af_grow_chance(int32_t*m,uint32_t W,uint32_t e,uint32_t x,uint32_t n,uint32_t c,uint32_t k,int neg,uint32_t seed);
/* B lessons at once, where the lengths say so; the same as one after another */
void af_flows(int32_t*m,uint32_t y,uint32_t W,uint32_t x,uint32_t yn,uint32_t Wn,uint32_t xn,uint32_t k,int neg);
void af_grows(int32_t*m,uint32_t W,uint32_t R,uint32_t e,uint32_t x,uint32_t Wn,uint32_t en,uint32_t xn,uint32_t k,int neg,int how,uint32_t seed);      /* how: 0 rounded, 1 by chance, 2 fine */
uint64_t af_cost(uint32_t yn,uint32_t Wn,uint32_t xn);      /* ticks, beside the one for the doing itself */
extern void (*af_share)(void(*f)(void*,uint32_t,uint32_t),void*c,uint32_t n,uint64_t work);      /* many hands, if there are any (hands.c) */
extern int (*af_card)(int32_t*m,uint32_t y,uint32_t W,uint32_t x,uint32_t n,uint32_t c,uint32_t B,uint32_t k,int neg,int grow);
