#include "alphaframer.h"
typedef uint32_t u; typedef int32_t i; typedef int64_t I; typedef uint64_t U;
_Static_assert(sizeof(Piece)==20&&sizeof(Frame)==24,"records have one size everywhere");
static u mix(u op,u k,u a,u b,u c){ u x=(op|k<<8)*0x9E3779B1u^a*0x85EBCA77u; x^=x>>13; x=x*0xC2B2AE3Du^b; x^=x>>15; x=x*0x27D4EB2Fu^c; x^=x>>12; x*=0x297A2D39u; return x^(x>>15); }
static int over(u a,u n,u b,u m){ return a<b+m&&b<a+n; }
/* ---- joining */
/* how many lessons stand in the rows of a flow or a grow: B with y = B x n, x = B x c, W = n x c; 0 if they do not fit */
static u lots(u y,u x,u W){ U q=(U)y*x; if(q==W) return W?1:0; if(!W||q%W) return 0; q/=W; u b=0; for(u h=1u<<31;h;h>>=1) if((U)(b|h)*(b|h)<=q) b|=h; return b&&(U)b*b==q&&y%b==0&&x%b==0&&(U)(y/b)*(x/b)==W?b:0; }
U af_cost(u y,u W,u x){ return ((U)lots(y,x,W)*W+15)/16; }
static int value(const Shelf*s,u n){ return n<s->n&&s->p[n].op<ARR; }
static int doing(const Shelf*s,u n){ return n<s->n&&s->p[n].op>=INC; }
static int place(const Shelf*s,u n){ return n<s->n&&s->p[n].op>=CELL&&s->p[n].op<=REF; }
static int row(const Shelf*s,u n){ return n<s->n&&s->p[n].op>=ARR&&s->p[n].op<=RREF; }
/* may the value n change when the place t is written?  Named cells, a call's own cells, and cells reached through an address, which may be anything */
static int reads(const Shelf*s,u n,const Piece*t){ if(s->shy) return 0; const Piece*p=&s->p[n]; int glob=t->op==CELL||t->op==AT; u tl=t->op==CELL||t->op==LOC?1:t->c; switch(p->op){ case NUM: return 0; case TICKS: case REF: return 1;
    case CELL: return t->op==REF||(glob&&over(p->a,1,t->a,tl)); case AT: return t->op==REF||(glob&&over(p->a,p->c,t->a,tl))||reads(s,p->b,t);
    case LOC: return t->op==REF||(!glob&&over(p->a,1,t->a,tl)); case LAT: return t->op==REF||(!glob&&over(p->a,p->c,t->a,tl))||reads(s,p->b,t);
    case ADR: { const Piece*q=&s->p[p->a]; return q->op==REF?reads(s,q->a,t)||reads(s,q->b,t):q->op==AT||q->op==LAT?reads(s,q->b,t):0; }
    default: return reads(s,p->a,t)||reads(s,p->b,t); } }
static int where_moves(const Shelf*s,u n,const Piece*t){ const Piece*p=&s->p[n]; return p->op==REF?reads(s,p->a,t)||reads(s,p->b,t):p->op==AT||p->op==LAT?reads(s,p->b,t):0; }
static u put(Shelf*s,u op,u k,u w,u a,u b,u c){ if(s->probe){ const Piece*q=&s->p[s->probe-1]; return q->op==op&&(q->k==k||s->shy)&&q->w==w&&q->a==a&&q->b==b&&q->c==c?s->probe-1:NONE; }
    u h=mix(op,k,a,b,c),j=h&s->mask; for(;s->tab[j]!=NONE;j=(j+1)&s->mask){ Piece*q=&s->p[s->tab[j]]; if(q->op==op&&q->k==k&&q->a==a&&q->b==b&&q->c==c) return s->tab[j]; }
    u at=s->n; if(s->holes){ at=s->hole; while(s->p[at].op!=GONE) at++; s->hole=at+1; }
    if(at>=s->cap) return NONE; if(at<s->n){ s->holes--; } else s->n++;
    Piece*q=&s->p[at]; q->op=(uint8_t)op; q->k=(uint8_t)k; q->w=(uint16_t)w; q->a=a; q->b=b; q->c=c; q->sum=h^w*0x9E3779B1u; s->tab[j]=at; s->fresh++; return at; }
int af_init(Shelf*s,Piece*p,u cap,u*t,u ts,u cells){ if(!ts||ts&(ts-1)||ts<=cap||!cells) return 0; s->p=p; s->n=0; s->cap=cap; s->tab=t; s->mask=ts-1; s->cells=cells; s->born=s->holes=s->hole=s->probe=s->shy=s->fresh=s->melts=0; for(u j=0;j<ts;j++) t[j]=NONE; return 1; }
#define VMAX 250
#define DMAX 1000
u af_join(Shelf*s,int op,int k,u a,u b,u c){ const Piece*P=s->p; u w=1;
    switch(op){
    case NUM: return put(s,NUM,0,1,a,0,0);      case TICKS: return put(s,TICKS,0,1,0,0,0);
    case CELL: return a<s->cells?put(s,CELL,0,1,a,0,0):NONE;
    case ARR: return c&&a<s->cells&&c<=s->cells-a&&(!b||(b>=c&&b<=s->cells-a-c))?put(s,ARR,0,1,a,b,c):NONE;      /* b: so many cells further on stands the finer half of each number, when GROW writes on it */
    case LOC: return a<256?put(s,LOC,0,1,a,0,0):NONE;
    case LARR: return c&&a<256&&c<=256-a?put(s,LARR,0,1,a,0,c):NONE;
    case AT: case LAT: { u lim=op==AT?s->cells:256; if(!value(s,b)||!c||a>=lim||c>lim-a) return NONE; w=P[b].w+1u; return w>VMAX?NONE:put(s,(u)op,0,w,a,b,c); }
    case REF: if(!value(s,a)||!value(s,b)||!c) return NONE; w=P[a].w+P[b].w+1u; return w>VMAX?NONE:put(s,REF,0,w,a,b,c);
    case RREF: return k&1?(value(s,a)&&value(s,b)?put(s,RREF,1,1,a,b,1):NONE):value(s,a)&&c&&(!b||b>=c)?put(s,RREF,0,1,a,b,c):NONE;      /* k 1: how long the row is stands in value b */
    case ADR: return place(s,a)?put(s,ADR,0,P[a].w+1u,a,0,0):NONE;
    case ARG: if(!value(s,a)||(b!=NONE&&!(b<s->n&&P[b].op==ARG))) return NONE; w=b==NONE?1:P[b].w+1u; return w>16?NONE:put(s,ARG,0,w,a,b,0);
    case BOUND: if(!value(s,a)||(b!=NONE&&!row(s,b))) return NONE; return k&1?(place(s,c)?put(s,BOUND,1,1,a,b,c):NONE):put(s,BOUND,0,1,a,b,0);      /* k 1: c is where an imagining leaves its answer */
    case NOP: return put(s,NOP,0,1,0,0,0);
    case INC: case DEC: case MIX: case SET: { if(!place(s,a)||!value(s,b)) return NONE; const Piece t=P[a]; return put(s,(u)op,(u)(op==SET||reads(s,b,&t)||where_moves(s,a,&t)),1,a,b,0); }
    case SWAP: { if(!place(s,a)||!place(s,b)) return NONE; const Piece x=P[a],y=P[b]; return put(s,SWAP,(u)(where_moves(s,a,&x)||where_moves(s,a,&y)||where_moves(s,b,&x)||where_moves(s,b,&y)),1,a,b,0); }
    case THEN: if(!doing(s,a)||!doing(s,b)) return NONE; w=(P[a].w>P[b].w?P[a].w:P[b].w)+1u; return w>DMAX?NONE:put(s,THEN,0,w,a,b,0);
    case AGAIN: if(!value(s,a)||!doing(s,b)) return NONE; w=P[b].w+1u; return w>DMAX?NONE:put(s,AGAIN,0,w,a,b,0);
    case IF: if(!value(s,a)||!doing(s,b)||!doing(s,c)) return NONE; w=(P[b].w>P[c].w?P[b].w:P[c].w)+1u; return w>DMAX?NONE:put(s,IF,0,w,a,b,c);
    case TRY: if(!doing(s,a)||!value(s,b)||(c!=NONE&&!(c<s->n&&P[c].op==BOUND))) return NONE; if((u)(k&1)!=(c==NONE?0u:P[c].k)) return NONE; w=P[a].w+1u; return w>DMAX?NONE:put(s,TRY,(u)k&1,w,a,b,c);
    case HEAR: return place(s,a)&&value(s,b)?put(s,HEAR,0,1,a,b,0):NONE;
    case SAY: return value(s,a)&&value(s,b)?put(s,SAY,0,1,a,b,0):NONE;
    case LOOK: return place(s,a)&&value(s,b)&&value(s,c)?put(s,LOOK,0,1,a,b,c):NONE;      /* a = part c of piece b: 0 kind, 1 k, 2 w, 3 4 5 its a b c, 6 how many pieces there are */
    case MAKE: return place(s,a)&&row(s,b)&&!P[b].k&&P[b].c==5?put(s,MAKE,0,1,a,b,0):NONE;         /* a = the piece joined from the five cells kind k a b c; -1 if it cannot be */
    case DO: return value(s,a)?put(s,DO,0,1,a,0,0):NONE;
    case ASK: return (a==NONE||row(s,a))&&value(s,b)&&(c==NONE||row(s,c))&&(a!=NONE||c!=NONE)?put(s,ASK,0,1,a,b,c):NONE;      /* row a is put to door b, and the answer fills row c: first how many came, then they */
    case CALL: return value(s,a)&&(b==NONE||(b<s->n&&P[b].op==ARG))&&c<=256&&(b==NONE||P[b].w<=c)?put(s,CALL,0,1,a,b,c):NONE;      /* piece a with c cells of its own, the first of them what it is handed */
    case FLOW: case GROW: { if(!row(s,a)||!row(s,b)||!row(s,c)||k<0||P[a].k||P[b].k||P[c].k) return NONE; k&=63; const Piece*y=&P[a],*W=&P[b],*x=&P[c]; if(op==GROW){ y=&P[b]; W=&P[a]; }    /* GROW W += y * x */
        if(!lots(y->c,x->c,W->c)) return NONE; int still=y->op==ARR&&W->op==ARR&&x->op==ARR; const Piece*t=&P[a]; if(still) for(int z=0;z<2;z++){ const Piece*o=&P[z?b:c]; if(over(t->a,t->c,o->a,o->c)||(op==GROW&&t->b&&over(t->a+t->b,t->c,o->a,o->c))) return NONE; } if(op==GROW&&W->b&&k&32) return NONE;
        return put(s,(u)op,(u)k|(still?0:64u),1,a,b,c); } }
    if(op>=ADD&&op<=NE){ if(!value(s,a)||!value(s,b)) return NONE; w=P[a].w+P[b].w+1u; return w>VMAX?NONE:put(s,(u)op,0,w,a,b,0); }
    return NONE; }
/* A shelf read in again: first that every record is one the core could have joined, of the right size (so none can hold itself), then that it knows rightly whether it reads what it writes, and that none is there twice. */
u af_load(Shelf*s,u n){ if(n>s->cap) n=s->cap; for(u t=0;t<=s->mask;t++) s->tab[t]=NONE; s->n=n; s->holes=s->hole=0; u bad=NONE;
    for(int pass=0;pass<2&&bad==NONE;pass++){ s->shy=!pass; for(u j=0;j<n&&bad==NONE;j++){ Piece q=s->p[j]; s->probe=j+1; u ok=q.sum==(mix(q.op,q.k,q.a,q.b,q.c)^q.w*0x9E3779B1u); if(q.op==GONE){ ok=ok&&!q.k&&!q.w&&!q.a&&!q.b&&!q.c; if(pass) s->holes++; } else ok=ok&&af_join(s,q.op,q.k,q.a,q.b,q.c)==j;
        if(ok&&pass&&q.op!=GONE){ u h=mix(q.op,q.k,q.a,q.b,q.c)&s->mask; for(;s->tab[h]!=NONE;h=(h+1)&s->mask){ const Piece*o=&s->p[s->tab[h]]; if(o->op==q.op&&o->k==q.k&&o->a==q.a&&o->b==q.b&&o->c==q.c) ok=0; } s->tab[h]=j; } if(!ok) bad=j; } }
    s->probe=s->shy=0; if(bad==NONE) return n; s->n=s->holes=0; for(u t=0;t<=s->mask;t++) s->tab[t]=NONE; return bad; }
/* ---- what a value is now */
static u where(const Run*r,const Shelf*s,u n){ const Piece*p=&s->p[n]; u o; switch(p->op){ case CELL: return p->a; case AT: return p->a+(u)af_value(r,s,p->b)%p->c; case LOC: o=p->a; break; case LAT: o=p->a+(u)af_value(r,s,p->b)%p->c; break;
    default: return ((u)af_value(r,s,p->a)+(u)af_value(r,s,p->b)%p->c)%r->cells; } return o<r->size?r->base+o:NONE; }
i af_value(const Run*r,const Shelf*s,u n){ const Piece*p=&s->p[n]; switch(p->op){ case NUM: return (i)p->a; case TICKS: return (i)(u)r->ticks; case CELL: return r->m[p->a]; case AT: case LOC: case LAT: case REF: { u t=where(r,s,n); return t==NONE?0:r->m[t]; } case ADR: return (i)where(r,s,p->a); }
    i x=af_value(r,s,p->a),y=af_value(r,s,p->b); switch(p->op){ case ADD: return (i)((u)x+(u)y); case SUB: return (i)((u)x-(u)y); case MUL: return (i)((u)x*(u)y); case DIV: return af_div(x,y); case MOD: return af_mod(x,y); case SHL: return (i)((u)x<<((u)y&31)); case SHR: return af_shr(x,y);
    case AND: return x&y; case OR: return x|y; case XOR: return x^y; case MIN: return x<y?x:y; case MAX: return x>y?x:y; case LT: return x<y; case LE: return x<=y; case EQ: return x==y; default: return x!=y; } }
/* ---- the trail */
static void note(Run*r,u v){ r->trail[r->tr++&r->trmask]=(i)v; if(r->tr-r->low>(U)r->trmask+1) r->low=r->tr-r->trmask-1; }
static u back(Run*r){ return (u)r->trail[--r->tr&r->trmask]; }
static void note2(Run*r,U v){ note(r,(u)v); note(r,(u)(v>>32)); }
static U back2(Run*r){ U h=back(r); return h<<32|back(r); }
static void unwrite(Run*r){ u w=back(r),t=back(r); if(t<r->cells) r->m[t]=(i)w; }
/* ---- learning: whole numbers, rounded once, so that taking it back is exact */
static u rsh(U v,u k){ I x=(I)v; return (u)(U)(x<0?~(~x>>k):x>>k); }
void af_flow(i*m,u y,u W,u x,u n,u c,u k,int neg){ i*Y=m+y; const i*w=m+W,*X=m+x; u g=k&31; U half=g?(U)1<<(g-1):0;
    if(!(k&32)) for(u j=0;j<n;j++){ U t=half; const i*q=w+(U)j*c; for(u z=0;z<c;z++) t+=(U)((I)q[z]*X[z]); u d=rsh(t,g); Y[j]=(i)(neg?(u)Y[j]-d:(u)Y[j]+d); }
    else for(u a=0;a<n;a+=64){ U t[64]; u e=n-a<64?n-a:64; for(u j=0;j<e;j++) t[j]=half; for(u z=0;z<c;z++){ const i*q=w+(U)z*n+a; I v=X[z]; for(u j=0;j<e;j++) t[j]+=(U)(q[j]*v); } for(u j=0;j<e;j++){ u d=rsh(t[j],g); Y[a+j]=(i)(neg?(u)Y[a+j]-d:(u)Y[a+j]+d); } } }
void af_grow(i*m,u W,u e,u x,u n,u c,u k,int neg){ const i*E=m+e,*X=m+x; u g=k&31; U half=g?(U)1<<(g-1):0; for(u j=0;j<n;j++){ I v=E[j]; i*q=m+W+(U)j*c; for(u z=0;z<c;z++){ u d=rsh((U)(v*X[z])+half,g); q[z]=(i)(neg?(u)q[z]-d:(u)q[z]+d); } } }
/* Rounded up or down by chance, in the right measure: however little is learnt at a time, in the long run it is all there.  The chance is noted, so it too can be taken back. */
void af_grow_chance(i*m,u W,u e,u x,u n,u c,u k,int neg,u seed){ const i*E=m+e,*X=m+x; u g=k&31,low=g?(1u<<g)-1:0; for(u j=0;j<n;j++){ I v=E[j]; i*q=m+W+(U)j*c; u s0=seed+j*c; for(u z=0;z<c;z++){ u h=(s0+z)*0x9E3779B1u; h^=h>>15; h*=0x85EBCA77u; h^=h>>13; h*=0xC2B2AE3Du; h^=h>>16; u d=rsh((U)(v*X[z])+(h&low),g); q[z]=(i)(neg?(u)q[z]-d:(u)q[z]+d); } } }
/* W and R together are one number of 64 bits each: nothing is rounded, so nothing is lost, and taking it back is exact. */
void af_grow_fine(i*m,u W,u R,u e,u x,u n,u c,u k,int neg){ const i*E=m+e,*X=m+x; u g=32-(k&31); for(u j=0;j<n;j++){ I v=E[j]; i*q=m+W+(U)j*c,*t=m+R+(U)j*c; for(u z=0;z<c;z++){ U d=(U)(v*X[z])<<g; if(neg) d=0-d; u lo=(u)d,hi=(u)(d>>32),f=(u)t[z]+lo; t[z]=(i)f; q[z]=(i)((u)q[z]+hi+(f<lo)); } } }
/* Many lessons at once: y and x hold B rows one after another, and it comes to the same as B flows or grows one after another, to the last bit.
   Whole numbers add up to the same in whatever order, so many hands may share the work: af_share, if somebody has set it, lives f(c,from,to) over all of 0..n, in pieces, in any order. */
void (*af_share)(void(*f)(void*,u,u),void*c,u n,U work)=0;
int (*af_card)(i*m,u y,u W,u x,u n,u c,u B,u k,int neg,int grow)=0;      /* a graphics card that may take a big flow or grow; 1 if it is done */
typedef struct { i*m; u y,W,R,x,n,c,B,k,seed; int neg,how; } Job;
static void share(Job*q,void(*f)(void*,u,u),u n){ U work=(U)q->n*q->c*q->B; if(af_share&&n>1&&work>=150000) af_share(f,q,n,work); else f(q,0,n); }
static void flow_rows(void*v,u from,u to){ const Job*q=v;
    if(q->k&32&&to-from>1){ i*m=q->m; u n=q->n,c=q->c,g=q->k&31; U half=g?(U)1<<(g-1):0;      /* each row of links is fetched once for eight lessons */
        for(u f=from;f<to;f+=8) for(u a=0;a<n;a+=64){ U t[8][64]; u h=to-f<8?to-f:8,e=n-a<64?n-a:64; for(u b=0;b<h;b++) for(u j=0;j<e;j++) t[b][j]=half;
            for(u z=0;z<c;z++){ const i*w=m+q->W+(U)z*n+a; for(u b=0;b<h;b++){ I x=m[q->x+(f+b)*c+z]; if(x) for(u j=0;j<e;j++) t[b][j]+=(U)(w[j]*x); } }
            for(u b=0;b<h;b++){ i*y=m+q->y+(f+b)*n+a; for(u j=0;j<e;j++){ u d=rsh(t[b][j],g); y[j]=(i)(q->neg?(u)y[j]-d:(u)y[j]+d); } } } return; }
    if(q->k&32||q->n<16){ for(u b=from;b<to;b++) af_flow(q->m,q->y+b*q->n,q->W,q->x+b*q->c,q->n,q->c,q->k,q->neg); return; }
    i*m=q->m; u n=q->n,c=q->c,g=q->k&31; U half=g?(U)1<<(g-1):0;
    for(u a=from;a<to;a+=16){ u e=to-a<16?to:a+16; for(u j=0;j<n;j++){ const i*w=m+q->W+(U)j*c; for(u b=a;b<e;b++){ const i*X=m+q->x+(U)b*c; U t=half; for(u z=0;z<c;z++) t+=(U)((I)w[z]*X[z]); u d=rsh(t,g); i*y=m+q->y+(U)b*n+j; *y=(i)(q->neg?(u)*y-d:(u)*y+d); } } } }
static void flow_part(void*v,u from,u to){ const Job*q=v; af_flow(q->m,q->y+from,q->W+from*q->c,q->x,to-from,q->c,q->k,q->neg); }
static void grow_rows(void*v,u from,u to){ const Job*q=v; i*m=q->m; u n=q->n,c=q->c; for(u j=from;j<to;j++) for(u b=0;b<q->B;b++){ u e=q->y+b*n+j; if(!m[e]&&(q->how!=1)) continue; u w=q->W+j*c,x=q->x+b*c;
    if(q->how==0) af_grow(m,w,e,x,1,c,q->k,q->neg); else if(q->how==2) af_grow_fine(m,w,q->R+j*c,e,x,1,c,q->k,q->neg); else af_grow_chance(m,w,e,x,1,c,q->k,q->neg,q->seed+(b*n+j)*c); } }
void af_flows(i*m,u y,u W,u x,u yn,u Wn,u xn,u k,int neg){ u B=lots(yn,xn,Wn); if(!B) return; Job q={m,y,W,0,x,yn/B,xn/B,B,k,0,neg,0}; if(B==1&&(!af_share||Wn<150000)){ af_flow(m,y,W,x,yn,xn,k,neg); return; } if(af_card&&af_card(m,y,W,x,q.n,q.c,B,k,neg,0)) return; if(B<16&&!(k&32)) for(u b=0;b<B;b++){ share(&q,flow_part,q.n); q.y+=q.n; q.x+=q.c; } else share(&q,flow_rows,B); }
/* how: 0 rounded, 1 by chance, 2 fine, with the finer half at R */
void af_grows(i*m,u W,u R,u e,u x,u Wn,u en,u xn,u k,int neg,int how,u seed){ u B=lots(en,xn,Wn); if(!B) return; if(B==1&&(!af_share||Wn<150000)){ if(how==0) af_grow(m,W,e,x,en,xn,k,neg); else if(how==2) af_grow_fine(m,W,R,e,x,en,xn,k,neg); else af_grow_chance(m,W,e,x,en,xn,k,neg,seed); return; } Job q={m,e,W,R,x,en/B,xn/B,B,k,seed,neg,how}; if(!how&&af_card&&af_card(m,e,W,x,q.n,q.c,B,k,neg,1)) return; share(&q,grow_rows,q.n); }
static u spot(const Run*r,const Shelf*s,const Piece*p){ if(p->op==ARR) return p->a; if(p->op==LARR) return p->a+p->c<=r->size?r->base+p->a:NONE; (void)s; u t=(u)af_value(r,s,p->a); return t<r->cells&&p->c<=r->cells-t?t:NONE; }
static u span(const Run*r,const Shelf*s,const Piece*p,u*n){ if(!p->k){ u t=spot(r,s,p); *n=t==NONE?0:p->c; return t; } u t=(u)af_value(r,s,p->a); i l=af_value(r,s,p->b); *n=0; if(l<=0||t>=r->cells||(u)l>r->cells-t) return NONE; *n=(u)l; return t; }      /* a row whose length may stand in a cell */
/* ---- running */
static void push(Run*r,u n,int b){ if(r->top>=r->stcap) return; Frame*f=&r->st[r->top++]; f->node=n; f->k=0; f->mark=0; f->back=(uint8_t)b; f->ph=f->run=f->pad=0; f->pad2=0; }
static void open_all(Run*r){ r->trial=0; r->wlo=0; r->wlen=NONE; r->dead=~(U)0; r->floor=0; }
int af_born(Run*r,i*m,u cells,u named,Frame*st,u stcap,i*trail,u trsize){ if(!cells||named>cells||!stcap||trsize<1024||trsize&(trsize-1)) return 0; uint8_t*z=(uint8_t*)r; for(u j=0;j<sizeof*r;j++) z[j]=0; r->m=m; r->cells=cells; r->st=st; r->stcap=stcap; r->trail=trail; r->trmask=trsize-1; r->last=NONE; r->base=named; open_all(r); return 1; }
int af_sound(const Run*r,const Shelf*s){ if(r->top>r->stcap||r->low>r->tr||r->tr-r->low>(U)r->trmask+1||r->begun>r->tr||(r->last!=NONE&&!doing(s,r->last))||s->cells>r->cells||r->base>r->cells||r->size>r->cells-r->base||r->trial>r->top||r->going>2||(r->top&&!r->going)) return 0;
    for(u q=0;q<r->top;q++){ const Frame*f=&r->st[q]; if(!doing(s,f->node)||f->back>1||f->ph>2||f->run>1) return 0; u o=s->p[f->node].op; if((o==DO||o==CALL)&&(f->ph||f->run)&&f->k!=NONE&&!doing(s,f->k)) return 0; if(o==CALL&&(f->ph||f->run)&&((u)(f->mark>>32)>r->cells||(u)f->mark>r->cells-(u)(f->mark>>32))) return 0; }
    return !r->trial||(s->p[r->st[r->trial-1].node].op==TRY&&!r->st[r->trial-1].back); }
int af_start(Run*r,const Shelf*s,u n){ if(r->top||r->owe||!doing(s,n)||s->p[n].w+1u>r->stcap) return 0; note(r,r->last); note2(r,r->begun); r->last=n; r->begun=r->tr; r->going=1; push(r,n,0); return 1; }
/* Frames lo.. are turned from what is half done into what has to be undone; the topmost is undone first. */
static void turn(Run*r,const Shelf*s,u lo){ u j=lo,top=r->top; for(u q=lo;q<top;q++){ Frame f=r->st[q]; if(f.back){ r->st[j++]=f; continue; }
        const Piece*p=&s->p[f.node]; if(f.run&&q+1==top){ if(p->op==AGAIN) f.mark++; else f.ph++; f.run=0; }
        u n=NONE; int stay=0; switch(p->op){ case THEN: n=f.ph==1?p->a:f.ph==2?f.node:NONE; break; case IF: if(f.ph) n=f.k?p->b:p->c; break; case DO: if(f.ph) n=f.k; break; case AGAIN: stay=1; break;
            case CALL: if(f.ph||f.run){ stay=1; if(f.ph) n=f.k; } break; case TRY: if(f.ph||f.run){ stay=1; if(f.ph==1&&!f.run) n=p->a; } break; default: break; }
        if(stay){ f.back=1; f.ph=1; f.run=0; r->st[j++]=f; }
        if(n!=NONE){ Frame g={0,n,0,1,0,0,0,0}; r->st[j++]=g; } }
    r->top=j; }
int af_undo(Run*r,const Shelf*s){ if(r->going==2) return 1; if(r->last==NONE||r->begun<r->low+3||r->said>r->begun||s->p[r->last].w+1u>r->stcap) return 0;
    r->going=2; if(r->top){ turn(r,s,0); open_all(r); } else push(r,r->last,1); return 1; }
/* The trial in hand is given up: what it did is undone, and the one around it goes on. */
static void fail(Run*r,const Shelf*s){ u t=r->trial-1; Frame*f=&r->st[t]; int whole=r->top==t+1; turn(r,s,t+1); f->ph=1; f->run=1; f->k=0x80000000u; if(whole) push(r,s->p[f->node].a,1);      /* its body had just ended: all of it has to be undone */
    const i*z=r->trail; U b=f->mark-5; u k=r->trmask; r->trial=(u)z[b&k]; r->wlo=(u)z[(b+1)&k]; r->wlen=(u)z[(b+2)&k]; r->dead=(U)(u)z[(b+4)&k]<<32|(u)z[(b+3)&k]; if(!r->trial) r->floor=0; }
static int mine(const Run*r,const Shelf*s,u t,u n){ return r->wlen==NONE||t-r->wlo<r->wlen||(t>=s->cells&&n<=r->cells-t); }   /* inside a trial: only the row it was given, and the cells of its own calls */
u af_melt(Run*r,Shelf*s){ u n=s->n,*on=s->tab,free=0; if(r->going==2) return 0; for(u j=0;j<=s->mask;j++) on[j]=j<s->born;
    #define REACH(v) do{ u q_=(u)(v); if(q_<n) on[q_]=1; }while(0)
    for(u j=0;j<r->cells;j++) REACH(r->m[j]); for(u j=0;j<r->top;j++){ REACH(r->st[j].node); REACH(r->st[j].k); } REACH(r->last);
    U lo=r->tr; for(u j=0;j<r->top;j++){ const Frame*f=&r->st[j]; if(s->p[f->node].op==TRY&&!f->back&&(f->ph||f->run)&&f->mark-5<lo) lo=f->mark-5; }      /* the outermost trial that is not yet decided, or just being undone: from its beginning on, all may still be needed */
    if(lo>r->low) r->low=lo; for(U t=lo;t<r->tr;t++) REACH(r->trail[t&r->trmask]);
    for(int more=1;more;){ more=0; for(u j=n;j--;) if(on[j]==1){ on[j]=2; const Piece*p=&s->p[j]; u k[3]={p->a,p->b,p->c}; for(int z=0;z<3;z++) if(k[z]<n&&!on[k[z]]){ on[k[z]]=1; if(k[z]>j) more=1; } } }
    for(u j=0;j<n;j++) if(!on[j]&&s->p[j].op!=GONE){ Piece z={GONE,0,0,0,0,0,mix(GONE,0,0,0,0)}; s->p[j]=z; if(r->hard) r->hard[j]=0; free++; }
    s->holes+=free; s->melts++; s->hole=s->born; for(u j=0;j<=s->mask;j++) s->tab[j]=NONE;
    for(u j=0;j<n;j++){ const Piece*p=&s->p[j]; if(p->op==GONE) continue; u h=mix(p->op,p->k,p->a,p->b,p->c)&s->mask; while(s->tab[h]!=NONE) h=(h+1)&s->mask; s->tab[h]=j; } return free; }
#define KID(n,b) do{ f->run=1; push(r,(n),(b)); }while(0)
#define POP r->top--
#define GIVEUP do{ fail(r,s); goto next; }while(0)
int af_go(Run*r,Shelf*s,I left){ i*m=r->m; for(;;){ next:
        if(r->owe){ if(left<=0) return 1; U t=r->owe<(U)left?r->owe:(U)left; r->owe-=t; left-=(I)t; if(r->owe) return 1; }
        if(!r->top){ if(r->going==2){ r->begun=back2(r); r->last=back(r); r->base=s->cells; r->size=0; } r->going=0; return 0; }
        if(left<=0) return 1; Frame*f=&r->st[r->top-1]; const Piece*p=&s->p[f->node]; int b=f->back;
        if(r->trial&&!b&&(r->ticks>=r->dead||r->tr+AF_MARGIN-r->floor>(U)r->trmask+1)) GIVEUP;
        if(r->hard&&!b&&!f->ph&&r->hard[f->node]&&r->wlen==NONE&&(p->op==AGAIN||(!f->run&&!f->mark))){ if(f->run){ f->run=0; f->mark++; } r->from=f->mark; U t0=r->ticks; u nd=f->node,tp=r->top; I can=left,lim=can; if(r->trial&&r->dead-r->ticks<(U)lim) lim=(I)(r->dead-r->ticks); can=lim; POP; r->hard[nd](r,&can,r->trial?r->floor+r->trmask+1-AF_MARGIN:~(U)0); left-=lim-can; r->ticks+=(U)(lim-can); if(r->ticks!=t0||r->top<tp) goto next; f=&r->st[r->top-1]; p=&s->p[f->node]; }
        left--; r->ticks++; if(f->run){ f->run=0; if(p->op==AGAIN) f->mark+=(U)!b; else f->ph++; }
        switch(p->op){
        case INC: case DEC: case MIX: case SET: { int l=p->k&1; if(b&&l){ unwrite(r); POP; break; } u t=where(r,s,p->a); if(t!=NONE&&!b&&!mine(r,s,t,1)) GIVEUP; i v=af_value(r,s,p->b); if(l){ note(r,t); note(r,t==NONE?0:(u)m[t]); }
            if(t!=NONE){ if(p->op==SET) m[t]=v; else if(p->op==MIX) m[t]^=v; else m[t]=(i)(((p->op==INC)!=b)?(u)m[t]+(u)v:(u)m[t]-(u)v); } POP; } break;
        case SWAP: { u x,y; if(b&&p->k&1){ y=back(r); x=back(r); } else { x=where(r,s,p->a); y=where(r,s,p->b); if(!b&&((x!=NONE&&!mine(r,s,x,1))||(y!=NONE&&!mine(r,s,y,1)))) GIVEUP; if(p->k&1){ note(r,x); note(r,y); } } if(x<r->cells&&y<r->cells){ i t=m[x]; m[x]=m[y]; m[y]=t; } POP; } break;
        case THEN: if(f->ph==2) POP; else KID((f->ph==0)!=b?p->a:p->b,b); break;
        case AGAIN: if(!b){ if(af_value(r,s,p->a)) KID(p->b,0); else { note2(r,f->mark); POP; } } else { if(!f->ph){ f->mark=back2(r); f->ph=1; } if(f->mark){ f->mark--; KID(p->b,1); } else POP; } break;
        case IF: if(!f->ph){ f->k=b?back(r):(u)(af_value(r,s,p->a)!=0); KID(f->k?p->b:p->c,b); } else { if(!b) note(r,f->k); POP; } break;
        case DO: if(!f->ph){ u n=b?back(r):(u)af_value(r,s,p->a); if(!doing(s,n)||r->top+s->p[n].w+1u>r->stcap){ if(!b){ r->slips++; note(r,NONE); } POP; } else { f->k=n; KID(n,b); } } else { if(!b) note(r,f->k); POP; } break;
        case CALL: if(!f->ph){ u n=b?back(r):(u)af_value(r,s,p->a),nb=r->base+r->size; if(!doing(s,n)||r->top+s->p[n].w+1u>r->stcap||p->c>r->cells-nb){ if(!b){ r->slips++; note(r,NONE); } POP; break; }
                if(!b){ u q=0; i v[16]; for(u a=p->b;a!=NONE;a=s->p[a].b) v[q++]=af_value(r,s,s->p[a].a); for(u z=0;z<p->c;z++){ note(r,(u)m[nb+z]); m[nb+z]=z<q?v[z]:0; } }
                f->k=n; f->mark=(U)r->base<<32|r->size; r->base=nb; r->size=p->c; KID(n,b); }
            else { u nb=r->base; if(b) for(u z=p->c;z--;) m[nb+z]=(i)back(r); r->base=(u)(f->mark>>32); r->size=(u)f->mark; if(!b) note(r,f->k); POP; } break;
        case TRY: if(!b){ if(!f->ph){ U dead=r->dead; u lo=0,len=NONE; if(p->c!=NONE){ const Piece*q=&s->p[p->c]; i t=af_value(r,s,q->a); if(t>0&&r->ticks+(u)t<dead) dead=r->ticks+(u)t; if(q->b!=NONE){ lo=span(r,s,&s->p[q->b],&len); if(!p->k&&r->wlen!=NONE&&!(lo-r->wlo<r->wlen&&len<=r->wlen-(lo-r->wlo))){ lo=r->wlo; len=0; } } } if(len==NONE&&!p->k){ lo=r->wlo; len=r->wlen; }      /* what is only imagined may touch anything: it is all undone */
                    if(!r->trial) r->floor=r->tr; note(r,r->trial); note(r,r->wlo); note(r,r->wlen); note2(r,r->dead); f->mark=r->tr; r->trial=r->top; r->wlo=lo; r->wlen=len; r->dead=dead; KID(p->a,0); }
                else if(f->ph==1&&p->k){ u v=(u)af_value(r,s,p->b); u t=r->trial-1; fail(r,s); r->st[t].k=v; }
                else if(f->ph==1){ if(af_value(r,s,p->b)){ const i*z=r->trail; U q=f->mark-5; u k=r->trmask; r->trial=(u)z[q&k]; r->wlo=(u)z[(q+1)&k]; r->wlen=(u)z[(q+2)&k]; r->dead=(U)(u)z[(q+4)&k]<<32|(u)z[(q+3)&k]; if(!r->trial) r->floor=0; note(r,1); POP; } else fail(r,s); }
                else if(p->k){ u t=where(r,s,s->p[p->c].c); if(t!=NONE&&!mine(r,s,t,1)) GIVEUP; r->tr-=5; note(r,t); note(r,t==NONE?0:(u)m[t]); if(t!=NONE) m[t]=(i)f->k; POP; }
                else { r->tr-=5; note(r,0); POP; } }
            else if(!f->ph){ if(p->k){ unwrite(r); POP; } else if(back(r)) KID(p->a,1); else POP; } else { r->tr-=5; POP; } break;
        case HEAR: if(b) unwrite(r); else { if(r->trial) GIVEUP; u t=where(r,s,p->a); i v=r->hear?r->hear(r->who,af_value(r,s,p->b)):0; note(r,t); note(r,t==NONE?0:(u)m[t]); if(t!=NONE) m[t]=v; r->said=r->tr; } POP; break;
        case SAY: if(b) (void)back(r); else { if(r->trial) GIVEUP; i v=af_value(r,s,p->a),port=af_value(r,s,p->b); note(r,(u)v); r->said=r->tr; if(r->say) r->say(r->who,port,v); } POP; break;
        case ASK: if(b) (void)back(r); else { if(r->trial) GIVEUP; const Piece*Q=p->a==NONE?0:&s->p[p->a],*A=p->c==NONE?0:&s->p[p->c]; u nq=0,na=0,q=Q?span(r,s,Q,&nq):0,a=A?span(r,s,A,&na):0; i door=af_value(r,s,p->b); note(r,0); r->said=r->tr;
                i got=r->ask?r->ask(r->who,door,nq?m+q:0,nq,na>1?m+a+1:0,na>1?na-1:0):-1; if(got>=(i)na) got=(i)na-1; if(na) m[a]=got; r->owe=(nq+na+15)/16; r->ticks+=r->owe; } POP; break;
        case LOOK: case MAKE: if(b) unwrite(r); else { u t=where(r,s,p->a); if(t!=NONE&&!mine(r,s,t,1)) GIVEUP; i v=-1; if(p->op==LOOK){ u n=(u)af_value(r,s,p->b); i c=af_value(r,s,p->c); const Piece*q=n<s->n&&s->p[n].op!=GONE?&s->p[n]:0; v=c==6?(i)s->n:!q?-1:c==0?q->op:c==1?q->k:c==2?q->w:c==3?(i)q->a:c==4?(i)q->b:c==5?(i)q->c:-1; }
                else { u o=spot(r,s,&s->p[p->b]); if(o!=NONE){ const i*z=m+o; v=(i)af_join(s,z[0],z[1]&255,(u)z[2],(u)z[3],(u)z[4]); if(v==-1&&s->n>=s->cap){ r->owe=s->n/16+1; r->ticks+=r->owe; if(af_melt(r,s)) v=(i)af_join(s,z[0],z[1]&255,(u)z[2],(u)z[3],(u)z[4]); } } } note(r,t); note(r,t==NONE?0:(u)m[t]); if(t!=NONE) m[t]=v; } POP; break;
        case FLOW: case GROW: { const Piece*A=&s->p[p->a],*B=&s->p[p->b],*X=&s->p[p->c]; u a,w,x,seed=0,fine=p->op==GROW&&!A->k?A->b:0; if(b&&p->op==GROW&&p->k&32) seed=back(r); if(b&&p->k&64){ x=back(r); w=back(r); a=back(r); } else { a=spot(r,s,A); w=spot(r,s,B); x=spot(r,s,X); if(a!=NONE&&w!=NONE&&x!=NONE&&p->k&64&&(over(a,A->c,w,B->c)||over(a,A->c,x,X->c)||(fine&&(fine>r->cells-a||A->c>r->cells-a-fine||over(a+fine,A->c,w,B->c)||over(a+fine,A->c,x,X->c))))) a=NONE; if(a==NONE||w==NONE||x==NONE){ a=w=x=NONE; r->slips+=(u)!b; } else if(!b&&!mine(r,s,a,A->c)) GIVEUP; else if(!b&&r->wlen!=NONE&&a-r->wlo<r->wlen&&A->c>r->wlen-(a-r->wlo)) GIVEUP; else if(!b&&fine&&(!mine(r,s,a+fine,A->c)||(r->wlen!=NONE&&a+fine-r->wlo<r->wlen&&A->c>r->wlen-(a+fine-r->wlo)))) GIVEUP; if(!b&&p->k&64){ note(r,a); note(r,w); note(r,x); } if(!b&&p->op==GROW&&p->k&32) note(r,seed=(u)r->ticks*0x2545F491u); }
            if(a<r->cells&&w<r->cells&&x<r->cells){ if(p->op==FLOW) af_flows(m,a,w,x,A->c,B->c,X->c,p->k&63,b); else af_grows(m,a,a+fine,w,x,A->c,B->c,X->c,p->k&31,b,fine?2:p->k&32?1:0,seed); } U cost=p->op==FLOW?af_cost(A->c,B->c,X->c):af_cost(B->c,A->c,X->c); r->owe=cost; r->ticks+=cost; POP; } break;
        default: POP; } } }
