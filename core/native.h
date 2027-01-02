#pragma once
#include "alphaframer.h"
#include <stddef.h>
typedef struct { uint8_t*code; size_t cap,at,keep; Hard*hard; uint8_t*state,*want; uint32_t*t,*w; uint32_t fresh,melts,waits,made,off; void**nests; } Native;      /* begin with all nothing */
int af_native(Native*,Run*,Shelf*,int all);      /* before af_go: makes fast what has become ready, and tells how many pieces are fast.  all: now, without waiting for more */
int af_hands(int n);      /* how many hands may share the work; 0: as the machine has them.  Changes nothing but the time */
void af_native_end(Native*,uint32_t cap);      /* gives back what af_native took; cap as of the shelf */
int af_cards(int on);      /* may a graphics card be asked for the big sums?  Changes nothing but the time */
