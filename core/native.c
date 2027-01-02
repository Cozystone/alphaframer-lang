/* Machine code without a compiler: the life's own pieces are written down as instructions of the processor it stands on, here, while it lives.
   So a phone, where there is no C compiler, is not left with the slow form, and a piece the life has just made is made fast too.
   The fast form does the same to the last bit: same cells, same trail, same ticks.  Where the ticks run out in the middle it lays down the frames the core would have, and the core goes on.
   For x86-64 and AArch64; elsewhere af_native does nothing and the core goes on alone. */
#include "native.h"
#ifdef AF_PHONE
#include "phone.h"
#else
#include <stddef.h>
#include <string.h>
#include <stdlib.h>
#endif
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#elif !defined(AF_BARE)&&!defined(AF_PHONE)
#include <sys/mman.h>
#endif
typedef uint32_t u; typedef int32_t i; typedef int64_t I; typedef uint64_t U;
#if defined(AF_ARM)||defined(__aarch64__)
#define ARM 1
#elif defined(__x86_64__)||defined(_M_X64)
#define X64 1
#endif
#include "hands.c"
#include "card.c"
static u over_(U a){ return a>1000000?1000000:(u)a; }
/* ---- which pieces can be fast: 1 no, 2 yes and it holds a loop, 3 yes and straight on */
static int vok(const Piece*P,u n){ const Piece*p=&P[n]; switch(p->op){ case TICKS: return 0; case NUM: case LOC: return 1; case CELL: return p->a<1u<<28; case AT: return p->a<1u<<28&&vok(P,p->b); case LAT: return vok(P,p->b); case ADR: return vok(P,p->a); default: return vok(P,p->a)&&vok(P,p->b); } }
static int kind(Native*N,const Shelf*s,u n){ if(N->state[n]) return N->state[n]; const Piece*P=s->p,*p=&P[n]; int r=1,a,b; u t=1,w=0; switch(p->op){
    case NOP: r=3; break; case INC: case DEC: case MIX: case SET: case SWAP: if(vok(P,p->a)&&vok(P,p->b)){ r=3; w=2*(p->k&1); } break;
    case FLOW: case GROW: { U z=1+(p->op==FLOW?af_cost(P[p->a].c,P[p->b].c,P[p->c].c):af_cost(P[p->b].c,P[p->a].c,P[p->c].c)); if(!(p->k&64)&&!(p->op==GROW&&p->k&32)&&z<1u<<30){ r=3; t=(u)z; } } break;
    case THEN: a=kind(N,s,p->a); b=kind(N,s,p->b); if(a>1&&b>1){ r=a<b?a:b; t=over_((U)3+N->t[p->a]+N->t[p->b]); w=over_((U)N->w[p->a]+N->w[p->b]); } break;
    case IF: a=kind(N,s,p->b); b=kind(N,s,p->c); if(a>1&&b>1&&vok(P,p->a)){ r=a<b?a:b; t=over_((U)2+(N->t[p->b]>N->t[p->c]?N->t[p->b]:N->t[p->c])); w=over_((U)1+(N->w[p->b]>N->w[p->c]?N->w[p->b]:N->w[p->c])); } break;
    case AGAIN: if(kind(N,s,p->b)>1&&vok(P,p->a)) r=2; break; }
    N->t[n]=t; N->w[n]=w; return N->state[n]=(uint8_t)r; }
#if defined(ARM)||defined(X64)
/* ---- what the fast pieces call */
static void lay(Run*r,U mark,u node,u bits){ Frame*f=&r->st[r->top++]; f->mark=mark; f->node=node; f->k=bits>>16; f->back=0; f->ph=(uint8_t)bits; f->run=(uint8_t)(bits>>8); f->pad=0; f->pad2=0; }
static void done(Run*r,U tr){ r->tr=tr; if(tr-r->low>(U)r->trmask+1) r->low=tr-r->trmask-1; }
static void learn(Run*r,const Piece*P,u n){ const Piece*p=&P[n],*A=&P[p->a],*B=&P[p->b],*X=&P[p->c]; if(p->op==FLOW) af_flows(r->m,A->a,B->a,X->a,A->c,B->c,X->c,p->k&63u,0); else af_grows(r->m,A->a,A->a+A->b,B->a,X->a,A->c,B->c,X->c,p->k&31u,0,A->b?2:0,0); }
/* ---- writing instructions.  Seven registers hold what is being reckoned (a value of 250 parts never needs more), the rest what is always wanted. */
typedef struct Up { const struct Up*up; u node; int mark; int k; u ph; } Up;                  /* mark: where the count of rounds stands, or -1.  k: 0, 1, or 2+ where the chosen side stands */
typedef struct { u at[3]; int n; const Up*up; } Stub;
typedef struct { uint8_t*c; u n,cap; const Piece*P; Native*N; u top; int slots,bad,ns,nu; Stub*s; Up*u; } W;
enum { MAXSTUB=4000, MAXUP=4000, MAXSLOT=200, ONE=1<<18 };
enum { LO_,HS_,LT_,GE_,LE_,GT_,EQ_,NE_,HI_,LS_ };           /* each with its opposite beside it */
static void b1(W*w,u v){ if(w->n<w->cap) w->c[w->n]=(uint8_t)v; else w->bad=1; w->n++; }
static void b4(W*w,u v){ b1(w,v); b1(w,v>>8); b1(w,v>>16); b1(w,v>>24); }
#define RUN(f) ((u)offsetof(Run,f))
#ifdef X64
enum { AX,CX,DX,BX,SP,BP,SI,DI }; static const uint8_t R_[7]={SI,DI,8,9,10,11,BP}; static const uint8_t CC_[10]={2,3,12,13,14,15,4,5,7,6};
enum { S_LEFT=32,S_LIM=40,S_K=48,S_BS=52,S_CELLS=56,S_0=64 };      /* on the stack, above what Windows wants free */
static void rr(W*w,int wide,u op,u reg,u rm){ u x=0x40|(u)wide<<3|(reg>>3)<<2|rm>>3; if(x!=0x40) b1(w,x); if(op>255) b1(w,op>>8); b1(w,op); b1(w,0xC0|(reg&7)<<3|(rm&7)); }
static void md(W*w,int wide,u op,u reg,u base,u d){ u x=0x40|(u)wide<<3|(reg>>3)<<2|base>>3; if(x!=0x40) b1(w,x); b1(w,op); b1(w,0x80|(reg&7)<<3|(base&7)); if((base&7)==4) b1(w,0x24); b4(w,d); }
static void mx(W*w,u op,u reg,u base,u idx){ u x=0x40|(reg>>3)<<2|(idx>>3)<<1|base>>3; if(x!=0x40) b1(w,x); b1(w,op); b1(w,0x44|(reg&7)<<3); b1(w,0x80|(idx&7)<<3|(base&7)); b1(w,0); }
static void ri(W*w,int wide,u ext,u r,u v){ u x=0x40|(u)wide<<3|r>>3; if(x!=0x40) b1(w,x); if((i)v>=-128&&(i)v<128){ b1(w,0x83); b1(w,0xC0|ext<<3|(r&7)); b1(w,v); } else { b1(w,0x81); b1(w,0xC0|ext<<3|(r&7)); b4(w,v); } }
#define T(d) R_[d]
#define MEM 12
#define TRAIL 13
#define LEFT 14
#define TR 15
static void imm(W*w,int d,u v){ u r=T(d); if(!v){ rr(w,0,0x31,r,r); return; } if(r>7) b1(w,0x41); b1(w,0xB8|(r&7)); b4(w,v); }
static void mov(W*w,int d,int s){ if(d!=s) rr(w,0,0x8B,T(d),T(s)); }
static void ldc(W*w,int d,u cell){ md(w,0,0x8B,T(d),MEM,cell*4); }
static void stc(W*w,int s,u cell){ md(w,0,0x89,T(s),MEM,cell*4); }
static void ldx(W*w,int d,int x){ mx(w,0x8B,T(d),MEM,T(x)); }
static void stx(W*w,int s,int x){ mx(w,0x89,T(s),MEM,T(x)); }
static void own(W*w,int d,u a){ md(w,0,0x8B,T(d),SP,S_BS); if(a) ri(w,0,0,T(d),a); }
static void alu(W*w,u op,int d,int s){ switch(op){ case ADD: rr(w,0,0x03,T(d),T(s)); break; case SUB: rr(w,0,0x2B,T(d),T(s)); break; case AND: rr(w,0,0x23,T(d),T(s)); break; case OR: rr(w,0,0x0B,T(d),T(s)); break; case XOR: rr(w,0,0x33,T(d),T(s)); break; case MUL: rr(w,0,0x0FAF,T(d),T(s)); break;
    case SHL: rr(w,0,0x8B,CX,T(s)); rr(w,0,0xD3,4,T(d)); break; case SHR: rr(w,0,0x8B,CX,T(s)); rr(w,0,0xD3,7,T(d)); break; case MIN: rr(w,0,0x3B,T(s),T(d)); rr(w,0,0x0F4C,T(d),T(s)); break; case MAX: rr(w,0,0x3B,T(s),T(d)); rr(w,0,0x0F4F,T(d),T(s)); break; } }
static int alui(W*w,u op,int d,u v){ switch(op){ case ADD: ri(w,0,0,T(d),v); return 1; case SUB: ri(w,0,5,T(d),v); return 1; case AND: ri(w,0,4,T(d),v); return 1; case OR: ri(w,0,1,T(d),v); return 1; case XOR: ri(w,0,6,T(d),v); return 1; case SHL: rr(w,0,0xC1,4,T(d)); b1(w,v&31); return 1; case SHR: rr(w,0,0xC1,7,T(d)); b1(w,v&31); return 1; case MUL: rr(w,0,0x69,T(d),T(d)); b4(w,v); return 1; } return 0; }
static void cmp(W*w,int a,int b){ rr(w,0,0x3B,T(a),T(b)); }
static void cmpi(W*w,int a,u v){ ri(w,0,7,T(a),v); }
static void set(W*w,int d,int cc){ b1(w,0x0F); b1(w,0x90|CC_[cc]); b1(w,0xC0); rr(w,0,0x0FB6,T(d),AX); }
static u jcc(W*w,int cc){ b1(w,0x0F); b1(w,0x80|CC_[cc]); b4(w,0); return w->n; }
static u jmp(W*w){ b1(w,0xE9); b4(w,0); return w->n; }
static void land(W*w,u from,u to){ if(from<=w->cap&&!w->bad){ u v=to-from; memcpy(w->c+from-4,&v,4); } }
static void divs(W*w,u op,int d,int s){ u a,b,e,f; rr(w,0,0x8B,CX,T(s)); rr(w,0,0x8B,AX,CX); ri(w,0,0,AX,1); ri(w,0,7,AX,1); a=jcc(w,HI_);      /* by 0 or by -1 */
    if(op==DIV){ rr(w,0,0xF7,3,T(d)); rr(w,0,0x23,T(d),CX); } else rr(w,0,0x31,T(d),T(d)); b=jmp(w); land(w,a,w->n); rr(w,0,0x8B,AX,T(d)); b1(w,0x99); rr(w,0,0xF7,7,CX); rr(w,0,0x85,DX,DX); e=jcc(w,EQ_);
    if(op==DIV){ rr(w,0,0x33,DX,CX); b1(w,0x0F); b1(w,0x89); b4(w,0); f=w->n; ri(w,0,5,AX,1); land(w,e,w->n); land(w,f,w->n); rr(w,0,0x8B,T(d),AX); }
    else { rr(w,0,0x8B,AX,DX); rr(w,0,0x33,AX,CX); b1(w,0x0F); b1(w,0x89); b4(w,0); f=w->n; rr(w,0,0x03,DX,CX); land(w,e,w->n); land(w,f,w->n); rr(w,0,0x8B,T(d),DX); } land(w,b,w->n); }
static void wrap(W*w,int d,u c){ if(!(c&(c-1))){ alui(w,AND,d,c-1); return; } cmpi(w,d,c); u a=jcc(w,LO_); rr(w,0,0x8B,AX,T(d)); rr(w,0,0x31,DX,DX); b1(w,0xB9); b4(w,c); rr(w,0,0xF7,6,CX); rr(w,0,0x8B,T(d),DX); land(w,a,w->n); }
static void wrapcells(W*w,int d){ md(w,0,0x3B,T(d),SP,S_CELLS); u a=jcc(w,LO_); rr(w,0,0x8B,AX,T(d)); rr(w,0,0x31,DX,DX); md(w,0,0xF7,6,SP,S_CELLS); rr(w,0,0x8B,T(d),DX); land(w,a,w->n); }
static void noteat(W*w){ rr(w,0,0x8B,AX,TR); md(w,0,0x23,AX,SP,S_K); rr(w,1,0xFF,0,TR); }
static void note(W*w,int d){ noteat(w); mx(w,0x89,T(d),TRAIL,AX); }
static void notei(W*w,u v){ noteat(w); b1(w,0x41); b1(w,0xC7); b1(w,0x44); b1(w,0x80|AX<<3|5); b1(w,0); b4(w,v); }
static u need_left(W*w,u t){ ri(w,1,7,LEFT,t); return jcc(w,LT_); }
static u need_trail(W*w,u n){ if(n) md(w,1,0x8D,AX,TR,n); else rr(w,1,0x8B,AX,TR); md(w,1,0x3B,AX,SP,S_LIM); return jcc(w,HI_); }
static void spend(W*w,u t){ ri(w,1,5,LEFT,t); }
#define SLOT(s) (S_0+8*(u)(s))
static void zero(W*w,int s){ md(w,1,0xC7,0,SP,SLOT(s)); b4(w,0); }
static void fromslot(W*w,int s){ md(w,1,0x8B,AX,BX,RUN(from)); md(w,1,0x89,AX,SP,SLOT(s)); }
static void one_more(W*w,int s){ md(w,1,0xFF,0,SP,SLOT(s)); }
static void keepi(W*w,int s,u v){ md(w,1,0xC7,0,SP,SLOT(s)); b4(w,v); }
static void noteslot(W*w,int s,int high){ noteat(w); md(w,0,0x8B,CX,SP,SLOT(s)+4*(u)high); mx(w,0x89,CX,TRAIL,AX); }
#ifdef _WIN32
static const uint8_t ARG_[4]={CX,DX,8,9};
#else
static const uint8_t ARG_[4]={DI,SI,DX,CX};
#endif
static void argi(W*w,int a,U v){ u r=ARG_[a]; b1(w,0x48|r>>3); b1(w,0xB8|(r&7)); b4(w,(u)v); b4(w,(u)(v>>32)); }
static void argrun(W*w){ rr(w,1,0x8B,ARG_[0],BX); }
static void argslot(W*w,int a,int s){ md(w,1,0x8B,ARG_[a],SP,SLOT(s)); }
static void argtr(W*w,int a){ rr(w,1,0x8B,ARG_[a],TR); }
static void stand(W*w,int s){ md(w,1,0x89,LEFT,SP,SLOT(s+1)); md(w,1,0x89,TR,SP,SLOT(s+2)); md(w,1,0x8B,AX,SP,S_LIM); md(w,1,0x89,AX,SP,SLOT(s+3)); md(w,1,0x8D,ARG_[2],SP,SLOT(s)); }
static void stood(W*w,int s){ md(w,1,0x8B,LEFT,SP,SLOT(s+1)); md(w,1,0x8B,TR,SP,SLOT(s+2)); }
static void shl16(W*w,int a){ rr(w,0,0xC1,4,ARG_[a]); b1(w,16); }
static void ori(W*w,int a,u v){ ri(w,0,1,ARG_[a],v); }
static void call(W*w,void*f){ b1(w,0x48); b1(w,0xB8); U v=(U)(uintptr_t)f; b4(w,(u)v); b4(w,(u)(v>>32)); b1(w,0xFF); b1(w,0xD0); }
static const uint8_t SAVE[8]={BX,BP,SI,DI,12,13,14,15};
static u begin(W*w){ for(int j=0;j<8;j++){ if(SAVE[j]>7) b1(w,0x41); b1(w,0x50|(SAVE[j]&7)); } b1(w,0x48); b1(w,0x81); b1(w,0xEC); b4(w,0); u at=w->n; rr(w,1,0x8B,BX,ARG_[0]); md(w,1,0x89,ARG_[1],SP,S_LEFT); md(w,1,0x89,ARG_[2],SP,S_LIM); md(w,1,0x8B,LEFT,ARG_[1],0);
    md(w,1,0x8B,MEM,BX,RUN(m)); md(w,1,0x8B,TRAIL,BX,RUN(trail)); md(w,1,0x8B,TR,BX,RUN(tr)); md(w,0,0x8B,AX,BX,RUN(trmask)); md(w,0,0x89,AX,SP,S_K); md(w,0,0x8B,AX,BX,RUN(base)); md(w,0,0x89,AX,SP,S_BS); md(w,0,0x8B,AX,BX,RUN(cells)); md(w,0,0x89,AX,SP,S_CELLS); return at; }
static u need_own(W*w){ md(w,0,0x81,7,BX,RUN(size)); b4(w,0); u at=w->n; (void)jcc(w,LO_); return at; }
static void fix(W*w,u begun,u owns,u slots,u top){ if(w->bad) return; u f=S_0+8*slots; f=(f+15)/16*16+8; memcpy(w->c+begun-4,&f,4); memcpy(w->c+owns-4,&top,4); }
static void end(W*w,u begun){ (void)begun; md(w,1,0x8B,AX,SP,S_LEFT); md(w,1,0x89,LEFT,AX,0); argtr(w,1); argrun(w); call(w,(void*)done); rr(w,0,0x31,AX,AX); b1(w,0x48); b1(w,0x81); b1(w,0xC4); b4(w,0); }
static void endfix(W*w,u at,u slots){ if(!w->bad){ u f=S_0+8*slots; f=(f+15)/16*16+8; memcpy(w->c+at-4,&f,4); } for(int j=8;j--;){ if(SAVE[j]>7) b1(w,0x41); b1(w,0x58|(SAVE[j]&7)); } b1(w,0xC3); }
static void ready(void*p,size_t n){ (void)p; (void)n; }
#else
enum { S_=96, M_=20, TRAIL_=21, LEFT_=22, TR_=23, LIM_=24, BS_=25, CELLS_=26, K_=27, LP_=28, RUN_=19, X1=16, X2=17, X3=8 }; static const uint8_t CC_[10]={3,2,11,10,13,12,0,1,8,9};
#define T(d) ((u)(9+(d)))
#define SLOT(s) (S_+8*(u)(s))
static void o(W*w,u v){ b4(w,v); }
static void r3(W*w,u op,u d,u n,u m){ o(w,op|m<<16|n<<5|d); }
static void im(W*w,u d,u v){ if(v>>16==0xffff&&(v&0xffff)!=0xffff){ o(w,0x12800000|(~v&0xffff)<<5|d); return; } o(w,0x52800000|(v&0xffff)<<5|d); if(v>>16) o(w,0x72A00000|(v>>16)<<5|d); }
static void im8(W*w,u d,U v){ o(w,0xD2800000|(u)(v&0xffff)<<5|d); for(u h=1;h<4;h++) if(v>>16*h&0xffff) o(w,0xF2800000|h<<21|(u)(v>>16*h&0xffff)<<5|d); }
static void mr(W*w,u d,u s){ r3(w,0x2A0003E0,d,0,s); }
static void imm(W*w,int d,u v){ im(w,T(d),v); }
static void mov(W*w,int d,int s){ if(d!=s) mr(w,T(d),T(s)); }
static void mc(W*w,u op,u r,u cell){ if(cell<4096) o(w,(op?0xB9400000:0xB9000000)|cell<<10|M_<<5|r); else { im(w,X1,cell); r3(w,op?0xB8605800:0xB8205800,r,M_,X1); } }
static void ldc(W*w,int d,u cell){ mc(w,1,T(d),cell); }
static void stc(W*w,int s,u cell){ mc(w,0,T(s),cell); }
static void ldx(W*w,int d,int x){ r3(w,0xB8605800,T(d),M_,T(x)); }
static void stx(W*w,int s,int x){ r3(w,0xB8205800,T(s),M_,T(x)); }
static void own(W*w,int d,u a){ o(w,0x11000000|a<<10|BS_<<5|T(d)); }
static void cmpr(W*w,u a,u b){ r3(w,0x6B00001F,0,a,b); }
static void cmp(W*w,int a,int b){ cmpr(w,T(a),T(b)); }
static void ci(W*w,u a,u v){ if(v<4096) o(w,0x7100001F|v<<10|a<<5); else if(0u-v<4096) o(w,0x3100001F|(0u-v)<<10|a<<5); else { im(w,X1,v); cmpr(w,a,X1); } }
static void cmpi(W*w,int a,u v){ ci(w,T(a),v); }
static u op3(u op){ switch(op){ case ADD: return 0x0B000000; case SUB: return 0x4B000000; case AND: return 0x0A000000; case OR: return 0x2A000000; case XOR: return 0x4A000000; case MUL: return 0x1B007C00; case SHL: return 0x1AC02000; default: return 0x1AC02800; } }
static void alu(W*w,u op,int d,int s){ if(op==MIN||op==MAX){ cmp(w,d,s); o(w,0x1A800000|T(s)<<16|(op==MIN?11u:12u)<<12|T(d)<<5|T(d)); } else r3(w,op3(op),T(d),T(d),T(s)); }
static int alui(W*w,u op,int d,u v){ if(op==MIN||op==MAX) return 0; if(op==SUB){ op=ADD; v=0u-v; } if(op==ADD&&v<4096) o(w,0x11000000|v<<10|T(d)<<5|T(d)); else if(op==ADD&&0u-v<4096) o(w,0x51000000|(0u-v)<<10|T(d)<<5|T(d)); else if(op==SHL){ v&=31; if(v) o(w,0x53000000|((32-v)&31)<<16|(31-v)<<10|T(d)<<5|T(d)); } else if(op==SHR) o(w,0x13007C00|(v&31)<<16|T(d)<<5|T(d)); else { im(w,X1,v); r3(w,op3(op),T(d),T(d),X1); } return 1; }
static void set(W*w,int d,int cc){ o(w,0x1A9F07E0|(CC_[cc]^1u)<<12|T(d)); }
static u jcc(W*w,int cc){ o(w,0x54000000|CC_[cc]); return w->n; }
static u jz(W*w,u r){ o(w,0x34000000|r); return w->n; }
static u jmp(W*w){ o(w,0x14000000); return w->n; }
static void land(W*w,u from,u to){ if(from>w->cap||w->bad) return; u v; memcpy(&v,w->c+from-4,4); I d=((I)to-(I)from+4)/4; if(v>>26==5) v=(v&0xFC000000)|((u)d&0x3ffffff); else v=(v&~(0x7ffffu<<5))|((u)d&0x7ffff)<<5; memcpy(w->c+from-4,&v,4); }
static void divs(W*w,u op,int d,int s){ u a,b,c; if(op==DIV){ r3(w,0x1AC00C00,X2,T(d),T(s)); a=jz(w,T(s)); o(w,0x1B008000|T(s)<<16|T(d)<<10|X2<<5|X3); b=jz(w,X3); r3(w,0x4A000000,X3,X3,T(s)); ci(w,X3,0); c=jcc(w,GE_); o(w,0x51000000|1<<10|X2<<5|X2); }
    else { im(w,X2,0); a=jz(w,T(s)); r3(w,0x1AC00C00,X2,T(d),T(s)); o(w,0x1B008000|T(s)<<16|T(d)<<10|X2<<5|X2); b=jz(w,X2); r3(w,0x4A000000,X3,X2,T(s)); ci(w,X3,0); c=jcc(w,GE_); r3(w,0x0B000000,X2,X2,T(s)); } land(w,a,w->n); land(w,b,w->n); land(w,c,w->n); mr(w,T(d),X2); }
static void rest(W*w,int d,u by){ cmpr(w,T(d),by); u a=jcc(w,LO_); r3(w,0x1AC00800,X2,T(d),by); o(w,0x1B008000|by<<16|T(d)<<10|X2<<5|T(d)); land(w,a,w->n); }
static void wrap(W*w,int d,u c){ if(!(c&(c-1))){ alui(w,AND,d,c-1); return; } im(w,X1,c); rest(w,d,X1); }
static void wrapcells(W*w,int d){ rest(w,d,CELLS_); }
static void noter(W*w,u r){ r3(w,0x0A000000,X2,TR_,K_); r3(w,0xB8205800,r,TRAIL_,X2); o(w,0x91000400|TR_<<5|TR_); }
static void note(W*w,int d){ noter(w,T(d)); }
static void notei(W*w,u v){ im(w,X1,v); noter(w,X1); }
static void lr8(W*w,u r,u f){ o(w,0xF9400000|f/8<<10|RUN_<<5|r); }
static u need_left(W*w,u t){ if(t<4096) o(w,0xF100001F|t<<10|LEFT_<<5); else { im(w,X1,t); r3(w,0xEB00001F,0,LEFT_,X1); } return jcc(w,LT_); }
static u need_trail(W*w,u n){ u r=TR_; if(n){ r=X2; if(n<4096) o(w,0x91000000|n<<10|TR_<<5|X2); else { im(w,X1,n); r3(w,0x8B000000,X2,TR_,X1); } } r3(w,0xEB00001F,0,r,LIM_); return jcc(w,HI_); }
static void spend(W*w,u t){ if(t<4096) o(w,0xD1000000|t<<10|LEFT_<<5|LEFT_); else { im(w,X1,t); r3(w,0xCB000000,LEFT_,LEFT_,X1); } }
static void sp8(W*w,int load,u r,u off){ o(w,(load?0xF9400000:0xF9000000)|off/8<<10|31<<5|r); }
static void zero(W*w,int s){ sp8(w,0,31,SLOT(s)); }
static void fromslot(W*w,int s){ lr8(w,X1,RUN(from)); sp8(w,0,X1,SLOT(s)); }
static void one_more(W*w,int s){ sp8(w,1,X1,SLOT(s)); o(w,0x91000400|X1<<5|X1); sp8(w,0,X1,SLOT(s)); }
static void keepi(W*w,int s,u v){ im(w,X1,v); sp8(w,0,X1,SLOT(s)); }
static void noteslot(W*w,int s,int high){ sp8(w,1,X1,SLOT(s)); if(high) o(w,0xD360FC00|X1<<5|X1); noter(w,X1); }
static void argi(W*w,int a,U v){ im8(w,(u)a,v); }
static void argrun(W*w){ r3(w,0xAA0003E0,0,0,RUN_); }
static void argslot(W*w,int a,int s){ sp8(w,1,(u)a,SLOT(s)); }
static void argtr(W*w,int a){ r3(w,0xAA0003E0,(u)a,0,TR_); }
static void stand(W*w,int s){ sp8(w,0,LEFT_,SLOT(s+1)); sp8(w,0,TR_,SLOT(s+2)); sp8(w,0,LIM_,SLOT(s+3)); o(w,0x91000000|SLOT(s)<<10|31<<5|2); }
static void stood(W*w,int s){ sp8(w,1,LEFT_,SLOT(s+1)); sp8(w,1,TR_,SLOT(s+2)); }
static void shl16(W*w,int a){ o(w,0x53103C00|(u)a<<5|(u)a); }
static void ori(W*w,int a,u v){ if(v){ im(w,X1,v); r3(w,0x2A000000,(u)a,(u)a,X1); } }
static void call(W*w,void*f){ im8(w,X1,(U)(uintptr_t)f); o(w,0xD63F0000|X1<<5); }
static void lr4(W*w,u r,u f){ o(w,0xB9400000|f/4<<10|RUN_<<5|r); }
static u begin(W*w){ o(w,0xD10003FF); u at=w->n; for(u r=19;r<=30;r++) sp8(w,0,r,(r-19)*8); r3(w,0xAA0003E0,RUN_,0,0); r3(w,0xAA0003E0,LP_,0,1); r3(w,0xAA0003E0,LIM_,0,2); o(w,0xF9400000|LP_<<5|LEFT_); lr8(w,M_,RUN(m)); lr8(w,TRAIL_,RUN(trail)); lr8(w,TR_,RUN(tr)); lr4(w,K_,RUN(trmask)); lr4(w,BS_,RUN(base)); lr4(w,CELLS_,RUN(cells)); return at; }
static u need_own(W*w){ lr4(w,X1,RUN(size)); o(w,0x7100001F|X1<<5); u at=w->n; (void)jcc(w,LO_); return at; }
static u room(u slots){ return (S_+8*slots+15)/16*16; }
static void orat(W*w,u at,u v){ u q; if(w->bad) return; memcpy(&q,w->c+at-4,4); q|=v; memcpy(w->c+at-4,&q,4); }
static void fix(W*w,u begun,u owns,u slots,u top){ orat(w,begun,room(slots)<<10); orat(w,owns,top<<10); }
static void end(W*w,u begun){ (void)begun; o(w,0xF9000000|LP_<<5|LEFT_); argtr(w,1); argrun(w); call(w,(void*)done); im(w,0,0); for(u r=19;r<=30;r++) sp8(w,1,r,(r-19)*8); o(w,0x910003FF); }
static void endfix(W*w,u at,u slots){ orat(w,at,room(slots)<<10); o(w,0xD65F03C0); }
static void ready(void*p,size_t n){
#ifdef __aarch64__
    U q; __asm__ volatile("mrs %0, ctr_el0":"=r"(q)); U d=4ull<<(q>>16&15),c=4ull<<(q&15); char*a=p,*e=a+n; for(char*x=(char*)((U)a&~(d-1));x<e;x+=d) __asm__ volatile("dc cvau, %0"::"r"(x)); __asm__ volatile("dsb ish"); for(char*x=(char*)((U)a&~(c-1));x<e;x+=c) __asm__ volatile("ic ivau, %0"::"r"(x)); __asm__ volatile("dsb ish\n isb");
#else
    (void)p; (void)n;
#endif
}
#endif
/* ---- values.  How many registers it takes if the greedier side goes first: with at most 125 ends, never more than seven */
static int leaf(const Piece*p){ return p->op==NUM||p->op==CELL||p->op==LOC; }
static int needs(const Piece*P,u n){ const Piece*p=&P[n]; if(leaf(p)) return 1; if(p->op==AT||p->op==LAT) return needs(P,p->b); if(p->op==ADR) return needs(P,p->a); if(p->op==REF) return needs(P,p->a)>needs(P,p->b)?needs(P,p->a):needs(P,p->a)==needs(P,p->b)?needs(P,p->a)+1:needs(P,p->b); int a=needs(P,p->a); if(P[p->b].op==NUM&&a>1) return a; int b=needs(P,p->b); return a==b?a+1:a>b?a:b; }
static void owns(W*w,u n){ if(n>w->top) w->top=n; }
static void value(W*w,u n,int d); 
static void where(W*w,u n,int d){ const Piece*p=&w->P[n]; if(d>6){ w->bad=1; return; } switch(p->op){ case CELL: imm(w,d,p->a); break; case LOC: owns(w,p->a+1); own(w,d,p->a); break; case AT: value(w,p->b,d); wrap(w,d,p->c); if(p->a) alui(w,ADD,d,p->a); break;
    case LAT: owns(w,p->a+p->c); value(w,p->b,d); wrap(w,d,p->c); if(d<6){ own(w,d+1,p->a); alu(w,ADD,d,d+1); } else w->bad=1; break;
    default: if(d>5){ w->bad=1; return; } if(needs(w->P,p->b)>needs(w->P,p->a)){ value(w,p->b,d); wrap(w,d,p->c); value(w,p->a,d+1); } else { value(w,p->a,d); value(w,p->b,d+1); wrap(w,d+1,p->c); } alu(w,ADD,d,d+1); wrapcells(w,d); } }
static int compared(u op){ return op==LT?LT_:op==LE?LE_:op==EQ?EQ_:NE_; }
/* the two sides of a comparison, and which one it then is */
static int sides(W*w,const Piece*p,int d){ const Piece*P=w->P; int cc=compared(p->op); if(d>5&&P[p->b].op!=NUM){ w->bad=1; return cc; } if(P[p->b].op==NUM){ value(w,p->a,d); cmpi(w,d,P[p->b].a); } else if(needs(P,p->b)>needs(P,p->a)){ value(w,p->b,d); value(w,p->a,d+1); cmp(w,d+1,d); } else { value(w,p->a,d); value(w,p->b,d+1); cmp(w,d,d+1); } return cc; }
static void value(W*w,u n,int d){ const Piece*P=w->P,*p=&P[n]; if(d>6||w->bad){ w->bad=1; return; } switch(p->op){ case NUM: imm(w,d,p->a); return; case CELL: ldc(w,d,p->a); return; case ADR: where(w,p->a,d); return; case AT: case LOC: case LAT: case REF: where(w,n,d); ldx(w,d,d); return; }
    if(p->op>=LT&&p->op<=NE){ int cc=sides(w,p,d); set(w,d,cc); return; } const Piece*b=&P[p->b]; if(b->op==NUM){ u v=b->a; if((p->op==DIV||p->op==MOD)&&v&&!(v&(v-1))&&(i)v>0){ value(w,p->a,d); if(p->op==MOD) alui(w,AND,d,v-1); else { u g=0; while(1u<<g<v) g++; if(g) alui(w,SHR,d,g); } return; }
        if(p->op!=DIV&&p->op!=MOD&&p->op!=MIN&&p->op!=MAX){ value(w,p->a,d); alui(w,p->op,d,v); return; } }
    if(d>5){ w->bad=1; return; } int back=needs(P,p->b)>needs(P,p->a); value(w,back?p->b:p->a,d); value(w,back?p->a:p->b,d+1); int x=back?d+1:d,y=back?d:d+1; if(p->op==DIV||p->op==MOD) divs(w,p->op,x,y); else if(back&&p->op!=SUB&&p->op!=SHL&&p->op!=SHR){ alu(w,p->op,y,x); return; } else alu(w,p->op,x,y); mov(w,d,x); }
static u unless(W*w,u n){ const Piece*p=&w->P[n]; if(p->op>=LT&&p->op<=NE){ int cc=sides(w,p,0); return jcc(w,cc^1); } value(w,n,0); cmpi(w,0,0); return jcc(w,EQ_); }
/* ---- doings */
static void writes(W*w,const Piece*p){ int log=p->k&1; const Piece*t=&w->P[p->a]; if(p->op==SWAP){ where(w,p->a,0); where(w,p->b,1); if(log){ note(w,0); note(w,1); } ldx(w,2,0); ldx(w,3,1); stx(w,3,0); stx(w,2,1); return; }
    int nv=needs(w->P,p->b),x=0,at=1; if(t->op==CELL) value(w,p->b,0); else if(needs(w->P,p->a)+(t->op==LAT)>nv){ where(w,p->a,0); value(w,p->b,1); x=1; at=0; } else { value(w,p->b,0); where(w,p->a,1); }
    int old=2; if(p->op==SET&&!log){ if(t->op==CELL) stc(w,x,t->a); else stx(w,x,at); return; }
    if(t->op==CELL) ldc(w,old,t->a); else ldx(w,old,at); if(log){ if(t->op==CELL) notei(w,t->a); else note(w,at); note(w,old); }
    if(p->op!=SET){ alu(w,p->op==MIX?XOR:p->op==INC?ADD:SUB,old,x); x=old; } if(t->op==CELL) stc(w,x,t->a); else stx(w,x,at); }
static u flat(W*w,u n){ const Piece*p=&w->P[n]; if(w->bad) return 0; switch(p->op){ case NOP: return 1; case THEN: { u a=flat(w,p->a); return a+flat(w,p->b)+3; }
    case IF: { u a=unless(w,p->a),x=flat(w,p->b); spend(w,x); notei(w,1); u b=jmp(w); land(w,a,w->n); x=flat(w,p->c); spend(w,x); notei(w,0); land(w,b,w->n); return 2; }
    case FLOW: case GROW: argrun(w); argi(w,1,(U)(uintptr_t)w->P); argi(w,2,n); call(w,(void*)learn); return w->N->t[n]; default: writes(w,p); return 1; } }
static const Up*above(W*w,const Up*up,u node,int mark,int k,u ph){ if(w->nu>=MAXUP){ w->bad=1; return up; } Up*x=&w->u[w->nu++]; x->up=up; x->node=node; x->mark=mark; x->k=k; x->ph=ph; return x; }
static void check(W*w,u ticks,u words,const Up*up){ if(w->ns>=MAXSTUB){ w->bad=1; return; } Stub*s=&w->s[w->ns++]; s->up=up; s->at[0]=need_left(w,ticks); s->at[1]=need_trail(w,words); s->n=2; }
static int slot(W*w){ if(w->slots>=MAXSLOT) w->bad=1; return w->slots++; }
/* before a loop is lived round by round: might it be lived in blocks, by many hands?  (hands.c) */
static void manyhands(W*w,u n,int k){ const Piece*p=&w->P[n]; Nest*M=w->N->nests[n]; if(!M){ Nest t; if(!nest(w->P,n,&t)) return; M=malloc(sizeof t); if(!M) return; *M=t; w->N->nests[n]=M; } if(w->slots!=k+1) return; for(int q=0;q<3;q++) (void)slot(w);
    const Piece*c=&w->P[p->a]; if(needs(w->P,c->b)>5) return; value(w,c->b,0); value(w,c->a,1); alu(w,SUB,0,1); cmpi(w,0,M->two||af_eager?2:512); u no=jcc(w,LT_); stand(w,k); argrun(w); argi(w,1,(U)(uintptr_t)M); call(w,(void*)rows); stood(w,k); land(w,no,w->n); }
static void gen(W*w,u n,const Up*up){ const Piece*p=&w->P[n]; Native*N=w->N; if(w->bad) return; if(N->state[n]==3&&N->t[n]<1000000){ check(w,N->t[n],N->w[n],above(w,up,n,-1,0,0)); u t=flat(w,n); spend(w,t); return; }
    if(p->op==THEN){ check(w,1,0,above(w,up,n,-1,0,0)); spend(w,1); gen(w,p->a,above(w,up,n,-1,0,0x100)); check(w,1,0,above(w,up,n,-1,0,1)); spend(w,1); gen(w,p->b,above(w,up,n,-1,0,0x101)); check(w,1,0,above(w,up,n,-1,0,2)); spend(w,1); return; }
    if(p->op==IF){ int q=slot(w); check(w,1,0,above(w,up,n,-1,0,0)); spend(w,1); u a=unless(w,p->a); keepi(w,q,1); gen(w,p->b,above(w,up,n,-1,1,0x100)); u b=jmp(w); land(w,a,w->n); keepi(w,q,0); gen(w,p->c,above(w,up,n,-1,0,0x100)); land(w,b,w->n); check(w,1,1,above(w,up,n,-1,2+q,1)); spend(w,1); noteslot(w,q,0); return; }
    if(p->op!=AGAIN){ w->bad=1; return; } int k=0; if(up||w->slots!=1){ k=slot(w); zero(w,k); } manyhands(w,n,k); u top=w->n; check(w,1,2,above(w,up,n,k,0,0)); spend(w,1); u out=unless(w,p->a); gen(w,p->b,above(w,up,n,k,0,0x100)); one_more(w,k); u j=jmp(w); land(w,j,top); land(w,out,w->n); noteslot(w,k,0); noteslot(w,k,1); }
static void lays(W*w,const Up*x){ if(!x||w->bad) return; lays(w,x->up); argrun(w); if(x->mark<0) argi(w,1,0); else argslot(w,1,x->mark); if(x->k<2) argi(w,3,(U)x->k<<16|x->ph); else { argslot(w,3,x->k-2); shl16(w,3); ori(w,3,x->ph); } argi(w,2,x->node); call(w,(void*)lay); }
static u make(W*w,u n){ /* how many bytes, or 0 */
    w->n=0; w->bad=w->ns=w->nu=w->slots=0; w->top=0; u at=begin(w); int lp=w->P[n].op==AGAIN; if(lp) fromslot(w,slot(w)); u ow=need_own(w),first=w->n; gen(w,n,0); u out=w->n,e; end(w,at); e=w->n; endfix(w,e,(u)w->slots);
    land(w,first,w->n); lays(w,above(w,0,n,lp?0:-1,0,0)); land(w,jmp(w),out); for(int z=0;z<w->ns&&!w->bad;z++){ Stub*s=&w->s[z]; for(int q=0;q<s->n;q++) land(w,s->at[q],w->n); lays(w,s->up); land(w,jmp(w),out); }
    fix(w,at,ow,(u)w->slots,w->top); return w->bad?0:w->n; }
static int open_(Native*N,int writing){
#ifdef AF_BARE
    (void)N; (void)writing; return 1;
#elif defined(_WIN32)
    DWORD old; return VirtualProtect(N->code,N->cap,writing?PAGE_READWRITE:PAGE_EXECUTE_READ,&old)!=0;
#else
    return !mprotect(N->code,N->cap,writing?PROT_READ|PROT_WRITE:PROT_READ|PROT_EXEC);
#endif
}
void af_native_end(Native*N,uint32_t cap){ if(N->nests) for(u j=0;j<cap;j++) free(N->nests[j]); free(N->nests); free(N->hard); free(N->state); free(N->want); free(N->t); free(N->w);
#ifdef AF_BARE
#elif defined(_WIN32)
    if(N->code) VirtualFree(N->code,0,MEM_RELEASE);
#else
    if(N->code) munmap(N->code,N->cap);
#endif
    memset(N,0,sizeof*N); N->off=1; }
int af_native(Native*N,Run*r,Shelf*s,int all){ u n=s->n; if(N->off) return 0;
    if(!N->hard){ N->cap=1u<<24; u c=s->cap;
#ifdef AF_BARE
        extern uint8_t af_arena[1<<24]; N->code=af_arena;
#elif defined(_WIN32)
        N->code=VirtualAlloc(0,N->cap,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);
#else
        N->code=mmap(0,N->cap,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); if(N->code==MAP_FAILED) N->code=0;
#endif
        N->hard=calloc(c,sizeof*N->hard); N->state=calloc(c,1); N->want=calloc(c,1); N->t=calloc(c,4); N->w=calloc(c,4); N->nests=calloc(c,sizeof*N->nests); if(!N->nests||!N->code||!N->hard||!N->state||!N->want||!N->t||!N->w){ N->off=1; return 0; } if(!H_hands()){ (void)af_hands(0); (void)af_cards(1); } N->fresh=s->fresh+1; all=1; }
    if(s->melts!=N->melts){ N->melts=s->melts; for(u j=s->born;j<s->cap;j++){ N->hard[j]=0; N->state[j]=0; free(N->nests[j]); N->nests[j]=0; } N->at=N->keep; N->fresh=s->fresh+1; all=1; }
    r->hard=N->hard; if(s->fresh==N->fresh) return (int)N->made; if(!all&&s->fresh-N->fresh<n/8&&++N->waits<16) return (int)N->made; N->waits=0; N->fresh=s->fresh;
    memset(N->want,0,n); const Piece*P=s->p; for(u j=0;j<n;j++) if(P[j].op>=INC) (void)kind(N,s,j);
    for(u j=0;j<n;j++){ const Piece*p=&P[j]; u a=NONE,b=NONE; int v=N->state[j]>1?1:2; if(p->op==THEN){ a=p->a; b=p->b; } else if(p->op==AGAIN) a=p->b; else if(p->op==IF){ a=p->b; b=p->c; } else if(p->op==TRY) a=p->a; else if((p->op==DO||p->op==CALL)&&P[p->a].op==NUM&&P[p->a].a<n&&P[P[p->a].a].op>=INC){ a=P[p->a].a; v=2; } if(a!=NONE) N->want[a]|=(uint8_t)v; if(b!=NONE) N->want[b]|=(uint8_t)v; }      /* inside a fast one: 1.  Lived by itself: 2 */
    W w={0}; w.P=P; w.N=N; int opened=0; size_t from=N->at; for(int pass=0;pass<2;pass++){ for(u j=pass?s->born:0;j<(pass?n:s->born<n?s->born:n);j++) if(N->state[j]>1&&!N->hard[j]&&(N->want[j]!=1||P[j].op==AGAIN)&&(N->state[j]==2||N->t[j]>5)){
            if(!w.s){ w.s=malloc(MAXSTUB*sizeof(Stub)); w.u=malloc(MAXUP*sizeof(Up)); if(!w.s||!w.u) break; } if(!opened){ if(!open_(N,1)) break; opened=1; } w.c=N->code+N->at; w.cap=(u)(N->cap-N->at<ONE?N->cap-N->at:ONE); u k=make(&w,j); if(!k){ N->state[j]=1; continue; }
            N->hard[j]=(Hard)(uintptr_t)w.c; N->at+=(k+15)&~(size_t)15; N->made++; } if(!pass) N->keep=N->at; }
    free(w.s); free(w.u); if(opened){ if(!open_(N,0)){ N->off=1; r->hard=0; return 0; } ready(N->code+from,N->at-from); } return (int)N->made; }
#else
void af_native_end(Native*N,uint32_t cap){ (void)N; (void)cap; }
int af_native(Native*N,Run*r,Shelf*s,int all){ (void)kind; (void)N; (void)r; (void)s; (void)all; return 0; }
#endif
