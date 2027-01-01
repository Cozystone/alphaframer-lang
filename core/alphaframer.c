#include "alphaframer.h"
typedef uint32_t u; typedef int32_t i; typedef int64_t I;
static u mix(u op,u k,u a,u b,u c){ u x=(op|k<<8)*0x9E3779B1u^a*0x85EBCA77u; x^=x>>13; x=x*0xC2B2AE3Du^b; x^=x>>15; x=x*0x27D4EB2Fu^c; x^=x>>12; x*=0x297A2D39u; return x^(x>>15); }
static int over(u a,u n,u b,u m){ return a<b+m&&b<a+n; }
static int reads(const Shelf*s,u n,u lo,u len){ const Piece*p=&s->p[n]; switch(p->op){ case NUM: return 0; case CELL: return over(p->a,1,lo,len); case ARR: return over(p->a,p->c,lo,len); case AT: return over(p->a,p->c,lo,len)||reads(s,p->b,lo,len); default: return reads(s,p->a,lo,len)||reads(s,p->b,lo,len); } }
static int value(const Shelf*s,u n){ return n<s->n&&s->p[n].op<ARR; }
static int doing(const Shelf*s,u n){ return n<s->n&&s->p[n].op>=INC; }
static int place(const Shelf*s,u n){ return n<s->n&&(s->p[n].op==CELL||s->p[n].op==AT); }
static int arr(const Shelf*s,u n){ return n<s->n&&s->p[n].op==ARR; }
static u len(const Piece*p){ return p->op==CELL?1:p->c; }
#define LOUD 0x80   /* k bit of a doing: something in it is said to the world */
static u put(Shelf*s,u op,u k,u w,u a,u b,u c){ u h=mix(op,k,a,b,c),j=h&s->mask; for(;s->tab[j]!=NONE;j=(j+1)&s->mask){ Piece*q=&s->p[s->tab[j]]; if(q->op==op&&q->k==k&&q->a==a&&q->b==b&&q->c==c) return s->tab[j]; }
    if(s->n>=s->cap) return NONE; Piece*q=&s->p[s->n]; q->op=(uint8_t)op; q->k=(uint8_t)k; q->w=(uint16_t)w; q->a=a; q->b=b; q->c=c; q->sum=h^w*0x9E3779B1u; s->tab[j]=s->n; return s->n++; }
void af_init(Shelf*s,Piece*p,u cap,u*t,u ts,u cells){ s->p=p; s->n=0; s->cap=cap; s->tab=t; s->mask=ts-1; s->cells=cells; for(u j=0;j<ts;j++) t[j]=NONE; }
u af_join(Shelf*s,int op,int k,u a,u b,u c){ const Piece*P=s->p; u w=1,loud;
    if(op==NUM) return put(s,NUM,0,1,a,0,0);
    if(op==CELL) return a<s->cells?put(s,CELL,0,1,a,0,0):NONE;
    if(op==ARR) return c&&a<s->cells&&c<=s->cells-a?put(s,ARR,0,1,a,0,c):NONE;
    if(op==AT){ if(!value(s,b)||!c||a>=s->cells||c>s->cells-a) return NONE; w=P[b].w+1u; return w>1000?NONE:put(s,AT,0,w,a,b,c); }
    if(op>=ADD&&op<=NE){ if(!value(s,a)||!value(s,b)) return NONE; w=P[a].w+P[b].w+1u; return w>1000?NONE:put(s,(u)op,0,w,a,b,0); }
    switch(op){
    case NOP: return put(s,NOP,0,1,0,0,0);
    case INC: case DEC: case MIX: case SET: { if(!place(s,a)||!value(s,b)) return NONE; u lo=P[a].a,n=len(&P[a]); int lossy=op==SET||reads(s,b,lo,n)||(P[a].op==AT&&reads(s,P[a].b,lo,n)); return put(s,(u)op,(u)lossy,1,a,b,0); }
    case SWAP: { if(!place(s,a)||!place(s,b)) return NONE; int l=0; for(int z=0;z<2;z++){ u t=z?a:b; for(int y=0;y<2;y++){ u o=y?a:b; if(P[o].op==AT&&reads(s,P[o].b,P[t].a,len(&P[t]))) l=1; } } return put(s,SWAP,(u)l,1,a,b,0); }
    case THEN: if(!doing(s,a)||!doing(s,b)) return NONE; w=(P[a].w>P[b].w?P[a].w:P[b].w)+1u; loud=(P[a].k|P[b].k)&LOUD; return w>1000?NONE:put(s,THEN,loud,w,a,b,0);
    case AGAIN: if(!value(s,a)||!doing(s,b)) return NONE; w=P[b].w+1u; return w>1000?NONE:put(s,AGAIN,P[b].k&LOUD,w,a,b,0);
    case IF: if(!value(s,a)||!doing(s,b)||!doing(s,c)) return NONE; w=(P[b].w>P[c].w?P[b].w:P[c].w)+1u; return w>1000?NONE:put(s,IF,(P[b].k|P[c].k)&LOUD,w,a,b,c);
    case TRY: if(!doing(s,a)||!value(s,b)||P[a].k&LOUD) return NONE; w=P[a].w+1u; return w>1000?NONE:put(s,TRY,0,w,a,b,0);
    case HEAR: return place(s,a)&&value(s,b)?put(s,HEAR,0,1,a,b,0):NONE;
    case SAY: return value(s,a)&&value(s,b)?put(s,SAY,LOUD,1,a,b,0):NONE;
    case LOOK: return place(s,a)&&value(s,b)&&value(s,c)?put(s,LOOK,0,1,a,b,c):NONE;      /* a = part c of piece b: 0 kind, 1 k, 2 w, 3 4 5 its a b c, 6 how many pieces there are */
    case MAKE: return place(s,a)&&arr(s,b)&&P[b].c==5?put(s,MAKE,0,1,a,b,0):NONE;         /* a = the piece joined from the five cells kind k a b c; -1 if it cannot be */
    case DO: return value(s,a)?put(s,DO,0,1,a,0,0):NONE;
    case FLOW: case GROW: { if(!arr(s,a)||!arr(s,b)||!arr(s,c)||k<0||k>63) return NONE; const Piece*y=&P[a],*W=&P[b],*x=&P[c]; if(op==GROW){ y=&P[b]; W=&P[a]; }   /* GROW W += y * x */
        if((uint64_t)y->c*x->c!=W->c) return NONE; const Piece*t=&P[a]; for(int z=0;z<2;z++){ const Piece*o=&P[z?b:c]; if(over(t->a,t->c,o->a,o->c)) return NONE; } return put(s,(u)op,(u)k,1,a,b,c); } }
    return NONE; }
u af_load(Shelf*s,u n){ if(n>s->cap) n=s->cap; for(u j=0;j<n;j++){ Piece q=s->p[j]; if(q.sum!=(mix(q.op,q.k,q.a,q.b,q.c)^q.w*0x9E3779B1u)) break; u v=af_join(s,q.op,q.op==FLOW||q.op==GROW?q.k:0,q.a,q.b,q.c); if(v!=j||s->p[j].k!=q.k||s->p[j].w!=q.w){ s->n=j; return j; } } return s->n; }
static u where(const Run*r,const Shelf*s,u n){ const Piece*p=&s->p[n]; return p->op==CELL?p->a:p->a+(u)af_value(r,s,p->b)%p->c; }
i af_value(const Run*r,const Shelf*s,u n){ const Piece*p=&s->p[n]; if(p->op==NUM) return (i)p->a; if(p->op<=AT) return r->m[where(r,s,n)];
    i x=af_value(r,s,p->a),y=af_value(r,s,p->b); switch(p->op){ case ADD: return (i)((u)x+(u)y); case SUB: return (i)((u)x-(u)y); case MUL: return (i)((u)x*(u)y);
    case DIV: return y==0?0:y==-1?(i)(0u-(u)x):x/y-((x%y!=0)&&((x<0)!=(y<0))); case MOD: { if(y==0||y==-1) return 0; i z=x%y; return z&&((z<0)!=(y<0))?z+y:z; } case SHR: { u g=(u)y&31; return x<0?(i)~(~(u)x>>g):(i)((u)x>>g); }
    case AND: return x&y; case XOR: return x^y; case MIN: return x<y?x:y; case MAX: return x>y?x:y; case LT: return x<y; case LE: return x<=y; case EQ: return x==y; default: return x!=y; } }
static void note(Run*r,i v){ r->trail[r->tr++&r->trmask]=v; }
static i back(Run*r){ return r->trail[--r->tr&r->trmask]; }
static int reach(const Run*r,uint64_t mark){ return r->tr-mark<=(uint64_t)r->trmask+1&&r->said<=mark; }
static u rsh(I v,u k){ return (u)(uint64_t)(v<0?~(~v>>k):v>>k); }
static u flow(Run*r,const Shelf*s,const Piece*p,int neg){ u k=p->k&31; const Piece*A=&s->p[p->a],*B=&s->p[p->b],*X=&s->p[p->c]; i*m=r->m; const i*x=m+X->a; I half=k?(I)1<<(k-1):0;
    if(p->op==FLOW){ i*y=m+A->a; const i*w=m+B->a; u n=A->c,c=X->c; for(u j=0;j<n;j++){ uint64_t t=(uint64_t)half; if(p->k&32) for(u z=0;z<c;z++) t+=(uint64_t)((I)w[z*n+j]*x[z]); else for(u z=0;z<c;z++) t+=(uint64_t)((I)w[j*c+z]*x[z]); u d=rsh((I)t,k); y[j]=(i)(neg?(u)y[j]-d:(u)y[j]+d); } return B->c/16; }
    i*w=m+A->a; const i*e=m+B->a; u n=B->c,c=X->c; for(u j=0;j<n;j++) for(u z=0;z<c;z++){ u d=rsh((I)((uint64_t)((I)e[j]*x[z])+(uint64_t)half),k); w[j*c+z]=(i)(neg?(u)w[j*c+z]-d:(u)w[j*c+z]+d); } return A->c/16; }
static void push(Run*r,u n,int b){ Frame*f=&r->st[r->top++]; f->node=n; f->k=0; f->mark=0; f->back=(uint8_t)b; f->ph=f->run=f->pad=0; f->pad2=0; }
int af_start(Run*r,const Shelf*s,u n){ if(!doing(s,n)||r->top+s->p[n].w+1u>r->stcap) return 0; push(r,n,0); return 1; }
int af_undo(Run*r,const Shelf*s,u n,uint64_t mark){ if(r->top||!doing(s,n)||s->p[n].w+1u>r->stcap||!reach(r,mark)) return 0; push(r,n,1); return 1; }
/* What is half done is turned into what has to be undone, frame by frame; the topmost is undone first. */
int af_turn_back(Run*r,const Shelf*s,uint64_t mark){ if(!reach(r,mark)) return 0; u j=0,top=r->top; for(u q=0;q<top;q++){ Frame f=r->st[q]; if(f.back){ r->st[j++]=f; continue; }
        const Piece*p=&s->p[f.node]; if(f.run&&q+1==top){ if(p->op==AGAIN) f.k++; else f.ph++; f.run=0; }
        u n=NONE; switch(p->op){ case THEN: n=f.ph==1?p->a:f.ph==2?f.node:NONE; break; case IF: if(f.ph) n=f.k?p->b:p->c; break; case DO: if(f.ph) n=f.k; break; case TRY: if(f.ph==1&&!f.run) n=p->a; break;
            case AGAIN: f.back=1; f.ph=1; f.run=0; r->st[j++]=f; break; default: break; }
        if(n!=NONE){ Frame g={0,n,0,1,0,0,0,0}; r->st[j++]=g; } }
    r->top=j; return 1; }
#define KID(n,b) do{ f->run=1; push(r,(n),(b)); }while(0)
#define POP r->top--
int af_go(Run*r,Shelf*s,I left){ i*m=r->m; while(r->top){ if(left<=0) return 1; left--; r->ticks++; Frame*f=&r->st[r->top-1]; const Piece*p=&s->p[f->node]; int b=f->back; if(f->run){ f->run=0; if(p->op==AGAIN) f->k+=(u)!b; else f->ph++; }
        switch(p->op){
        case INC: case DEC: case MIX: case SET: { int l=p->k&1; if(b&&l){ i w=back(r); u t=(u)back(r); m[t]=w; POP; break; } u t=where(r,s,p->a); i v=af_value(r,s,p->b); if(l){ note(r,(i)t); note(r,m[t]); }
            if(p->op==SET) m[t]=v; else if(p->op==MIX) m[t]^=v; else m[t]=(i)(((p->op==INC)!=b)?(u)m[t]+(u)v:(u)m[t]-(u)v); POP; } break;
        case SWAP: { u x,y; if(b&&p->k&1){ y=(u)back(r); x=(u)back(r); } else { x=where(r,s,p->a); y=where(r,s,p->b); if(p->k&1){ note(r,(i)x); note(r,(i)y); } } i t=m[x]; m[x]=m[y]; m[y]=t; POP; } break;
        case THEN: if(f->ph==2) POP; else KID((f->ph==0)!=b?p->a:p->b,b); break;
        case AGAIN: if(!b){ if(af_value(r,s,p->a)) KID(p->b,0); else { note(r,(i)f->k); POP; } } else { if(!f->ph){ f->k=(u)back(r); f->ph=1; } if(f->k){ f->k--; KID(p->b,1); } else POP; } break;
        case IF: if(!f->ph){ f->k=b?(u)back(r):(u)(af_value(r,s,p->a)!=0); KID(f->k?p->b:p->c,b); } else { if(!b) note(r,(i)f->k); POP; } break;
        case DO: if(!f->ph){ if(b) f->k=(u)back(r); else { u n=(u)af_value(r,s,p->a); if(!doing(s,n)||r->top+s->p[n].w+1u>r->stcap){ r->slips++; n=NONE; } f->k=n; } if(f->k==NONE){ if(!b) note(r,-1); POP; } else KID(f->k,b); } else { if(!b) note(r,(i)f->k); POP; } break;
        case TRY: if(!b){ if(!f->ph){ f->mark=r->tr; KID(p->a,0); } else if(f->ph==1){ if(af_value(r,s,p->b)){ note(r,1); POP; } else if(!reach(r,f->mark)){ r->slips++; note(r,1); POP; } else KID(p->a,1); } else { note(r,0); POP; } }
            else { if(!f->ph&&back(r)) KID(p->a,1); else POP; } break;
        case HEAR: if(b){ i w=back(r); m[(u)back(r)]=w; } else { u t=where(r,s,p->a); i port=af_value(r,s,p->b); note(r,(i)t); note(r,m[t]); m[t]=r->hear?r->hear(r->who,port):0; } POP; break;
        case SAY: if(b) (void)back(r); else { i v=af_value(r,s,p->a),port=af_value(r,s,p->b); note(r,v); r->said=r->tr; if(r->say) r->say(r->who,port,v); } POP; break;
        case LOOK: case MAKE: if(b){ i w=back(r); m[(u)back(r)]=w; } else { u t=where(r,s,p->a); i v; if(p->op==LOOK){ u n=(u)af_value(r,s,p->b); i c=af_value(r,s,p->c); const Piece*q=n<s->n?&s->p[n]:0; v=c==6?(i)s->n:!q?-1:c==0?q->op:c==1?q->k:c==2?q->w:c==3?(i)q->a:c==4?(i)q->b:c==5?(i)q->c:-1; }
                else { const i*z=m+s->p[p->b].a; v=(i)af_join(s,z[0],z[1],(u)z[2],(u)z[3],(u)z[4]); } note(r,(i)t); note(r,m[t]); m[t]=v; } POP; break;
        case FLOW: case GROW: left-=flow(r,s,p,b); POP; break;
        default: POP; } }
    return 0; }
