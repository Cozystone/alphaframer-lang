/* ALPHAFRAMER, the language ATANOR is made of.  Core v0.1, 2027-01-02.  No allocation, no library, no floating point.
   A life is: cells (32-bit whole numbers that wrap round), a shelf of pieces, and a run.  Promises:
   1 every joining the core accepts runs: no bad address, no division by nothing, no crash   2 a piece never changes its meaning; the same joining is the same piece
   3 a run stops after the ticks it was given and goes on later, in this body or another      4 what was done can be undone as far back as the trail remembers, except what was said to the world
   5 the same life gives the same bits on every machine
   6 it can see itself: LOOK reads a piece, MAKE joins a new one, DO runs it, all from inside a running life */
#include <stdint.h>
enum { NUM,CELL,AT,ADD,SUB,MUL,DIV,MOD,SHR,AND,XOR,MIN,MAX,LT,LE,EQ,NE, ARR,             /* values; ARR: cells a..a+c-1 */
       INC=32,DEC,MIX,SET,SWAP,THEN,AGAIN,IF,TRY,HEAR,SAY,FLOW,GROW,NOP,LOOK,MAKE,DO, NOPS };
#define NONE 0xffffffffu
typedef struct { uint8_t op,k; uint16_t w; uint32_t a,b,c,sum; } Piece;                   /* w: size of a value, depth of a doing */
typedef struct { Piece *p; uint32_t n,cap,*tab,mask,cells; } Shelf;
typedef struct { uint64_t mark; uint32_t node,k; uint8_t back,ph,run,pad; uint32_t pad2; } Frame;
typedef struct Run { int32_t *m; Frame *st; uint32_t top,stcap; int32_t *trail; uint32_t trmask,slips; uint64_t tr,said,ticks;
    int32_t (*hear)(void*,int32_t); void (*say)(void*,int32_t,int32_t); void *who; } Run;
void af_init(Shelf*,Piece*,uint32_t cap,uint32_t*tab,uint32_t tabsize,uint32_t cells);
uint32_t af_join(Shelf*,int op,int k,uint32_t a,uint32_t b,uint32_t c);                  /* NONE if it cannot be */
uint32_t af_load(Shelf*,uint32_t n);                                                     /* how many records on p[] were sound */
int af_start(Run*,const Shelf*,uint32_t node);                                           /* 1 if begun */
int af_undo(Run*,const Shelf*,uint32_t node,uint64_t mark);                              /* mark: r->tr before it was started; 0: too far back, or something was said */
int af_turn_back(Run*,const Shelf*,uint64_t mark);                                       /* the same for what is half done */
int af_go(Run*,Shelf*,int64_t ticks);                                              /* 1 still going, 0 done */
int32_t af_value(const Run*,const Shelf*,uint32_t node);
