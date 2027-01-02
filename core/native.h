#pragma once
#include "alphaframer.h"
#include <stddef.h>
typedef struct { uint8_t*code; size_t cap,at,keep; Hard*hard; uint8_t*state,*want; uint32_t*t,*w; uint32_t fresh,melts,waits,made,off; } Native;      /* begin with all nothing */
int af_native(Native*,Run*,Shelf*,int all);      /* before af_go: makes fast what has become ready, and tells how many pieces are fast.  all: now, without waiting for more */
