"""Hardening: a piece never changes its meaning, so it can be turned into machine code once and for good.
The hard form does the same to the last bit: same cells, same trail, same ticks.  Where the ticks run out in the middle it lays down the frames the core would have, and the core goes on."""
import ctypes as C,os,tempfile,hashlib
from af import NAME,NONE,OPS,EXT,Wrong,build,HERE
GOOD={'INC','DEC','MIX','SET','SWAP','THEN','AGAIN','IF','NOP','FLOW','GROW'}; SIGN=dict(ADD='+',SUB='-',MUL='*',AND='&',OR='|',XOR='^'); CMP=dict(LT='<',LE='<=',EQ='==',NE='!=')
def harden(L,names,write=False):
    P=L.p; memo={}
    def vok(n):
        p=P[n]; o=NAME[p.op]
        if o=='TICKS': return False
        if o in('NUM','CELL','LOC'): return True
        if o in('AT','LAT'): return vok(p.b)
        if o=='ADR': return vok(p.a)
        return vok(p.a) and vok(p.b)
    def ok(n):
        if n in memo: return memo[n]
        p=P[n]; o=NAME[p.op]; r=False
        if o in GOOD:
            if o=='NOP': r=True
            elif o in('FLOW','GROW'): r=not p.k&64 and not(o=='GROW' and p.k&32)
            elif o=='THEN': r=ok(p.a) and ok(p.b)
            elif o=='AGAIN': r=vok(p.a) and ok(p.b)
            elif o=='IF': r=vok(p.a) and ok(p.b) and ok(p.c)
            else: r=vok(p.a) and vok(p.b)
        memo[n]=r; return r
    want=[]; seen=set()
    def walk(n):
        if n in seen: return
        seen.add(n); p=P[n]; o=NAME[p.op]
        if ok(n): want.append(n)
        elif o=='THEN': walk(p.a); walk(p.b)
        elif o=='AGAIN': walk(p.b)
        elif o=='IF': walk(p.b); walk(p.c)
        elif o=='TRY': walk(p.a)
        elif o in('DO','CALL') and NAME[P[p.a].op]=='NUM' and P[p.a].a<L.shelf.n and P[P[p.a].a].op>=32: walk(P[p.a].a)
    for k in names: walk(L.names[k])
    again=set()           # each loop by itself too, so that one which was cut off in the middle goes on fast
    def loops(n):
        if n in again: return
        again.add(n); p=P[n]; o=NAME[p.op]
        if o=='AGAIN' and n not in want: want.append(n)
        for q in dict(THEN=(p.a,p.b),IF=(p.b,p.c),AGAIN=(p.b,)).get(o,()): loops(q)
    for n in list(want): loops(n)
    out=['#include "%s"'%os.path.join(HERE,'core','alphaframer.c').replace('\\','/'),'#define NOTE(v) T[tr++&K]=(int32_t)(v)','#define LAY(M,N,Q,H,R) do{ Frame*f=&r->st[r->top++]; f->mark=(M); f->node=(N); f->k=(Q); f->back=0; f->ph=(H); f->run=(R); f->pad=0; f->pad2=0; }while(0)']
    top=[0]; uid=[0]
    def need(k): top[0]=max(top[0],k)
    def where(n):
        p=P[n]; o=NAME[p.op]
        if o=='CELL': return f'{p.a}u'
        if o=='LOC': need(p.a+1); return f'(bs+{p.a}u)'
        if o=='AT': return f'({p.a}u+(u)({v(p.b)})%{p.c}u)'
        if o=='LAT': need(p.a+p.c); return f'(bs+{p.a}u+(u)({v(p.b)})%{p.c}u)'
        return f'(((u)({v(p.a)})+(u)({v(p.b)})%{p.c}u)%cells)'
    def v(n):
        p=P[n]; o=NAME[p.op]
        if o=='NUM': return f'((i){p.a}u)'
        if o=='ADR': return f'((i){where(p.a)})'
        if o in('CELL','LOC','AT','LAT','REF'): return f'm[{where(n)}]'
        a,b=v(p.a),v(p.b)
        if o in SIGN: return f'((i)((u){a}{SIGN[o]}(u){b}))'
        if o in CMP: return f'({a}{CMP[o]}{b})'
        if o in('MIN','MAX'): return f'{o.lower()}_({a},{b})'
        if o=='SHL': return f'((i)((u){a}<<((u){b}&31)))'
        return f'af_{o.lower()}({a},{b})'
    out.append('static inline i min_(i a,i b){ return a<b?a:b; } static inline i max_(i a,i b){ return a>b?a:b; }')
    def cost(n):          # (most ticks, most words noted), or None when it holds a loop
        p=P[n]; o=NAME[p.op]
        if o=='AGAIN': return None
        if o=='THEN': a,b=cost(p.a),cost(p.b); return a and b and (3+a[0]+b[0],a[1]+b[1])
        if o=='IF': a,b=cost(p.b),cost(p.c); return a and b and (2+max(a[0],b[0]),1+max(a[1],b[1]))
        if o=='NOP': return 1,0
        if o=='FLOW': return 1+(P[p.b].c+15)//16,0
        if o=='GROW': return 1+(P[p.a].c+15)//16,0
        return 1,2*(p.k&1)
    def flat(n):          # code, and the ticks it always takes
        p=P[n]; o=NAME[p.op]
        if o=='NOP': return '',1
        if o=='THEN': a,x=flat(p.a); b,y=flat(p.b); return a+b,x+y+3
        if o=='IF': a,x=flat(p.b); b,y=flat(p.c); return f'if({v(p.a)}){{ {a} left-={x}; NOTE(1); }} else {{ {b} left-={y}; NOTE(0); }}\n',2
        if o=='FLOW': y,w,x=P[p.a],P[p.b],P[p.c]; return f'af_flow(r->m,{y.a}u,{w.a}u,{x.a}u,{y.c}u,{x.c}u,{p.k&63}u,0);\n',cost(n)[0]
        if o=='GROW' and P[p.a].b: w,y,x=P[p.a],P[p.b],P[p.c]; return f'af_grow_fine(r->m,{w.a}u,{w.a+w.b}u,{y.a}u,{x.a}u,{y.c}u,{x.c}u,{p.k&31}u,0);\n',cost(n)[0]
        if o=='GROW': w,y,x=P[p.a],P[p.b],P[p.c]; return f'af_grow(r->m,{w.a}u,{y.a}u,{x.a}u,{y.c}u,{x.c}u,{p.k&31}u,0);\n',cost(n)[0]
        if o=='SWAP': return f'{{ u x={where(p.a)},y={where(p.b)}; {"NOTE(x); NOTE(y);" if p.k&1 else ""} i t=m[x]; m[x]=m[y]; m[y]=t; }}\n',1
        e={'SET':'x','MIX':'m[t]^x','INC':'(i)((u)m[t]+(u)x)','DEC':'(i)((u)m[t]-(u)x)'}[o]
        return f'{{ u t={where(p.a)}; i x={v(p.b)}; {"NOTE(t); NOTE(m[t]);" if p.k&1 else ""} m[t]={e}; }}\n',1
    def gen(n,up,root=False):        # up: what to lay down for the pieces around this one
        p=P[n]; o=NAME[p.op]; c=cost(n); stop=lambda f: f'{{ {up} {f} goto out; }}'
        if c: code,k=flat(n); return f'if(left<{c[0]}||tr+{c[1]}>tlim) {stop(f"LAY(0,{n}u,0,0,0);")}\n{code}left-={k};\n'
        if o=='THEN':
            t=lambda h: f'if(left<1||tr>tlim) {stop(f"LAY(0,{n}u,0,{h},0);")} left--;\n'
            return t(0)+gen(p.a,up+f' LAY(0,{n}u,0,0,1);')+t(1)+gen(p.b,up+f' LAY(0,{n}u,0,1,1);')+t(2)
        if o=='IF':
            uid[0]+=1; q=f'q{uid[0]}'; return f'if(left<1||tr>tlim) {stop(f"LAY(0,{n}u,0,0,0);")} left--;\n{{ u {q}={v(p.a)}!=0; if({q}){{\n{gen(p.b,up+f" LAY(0,{n}u,1,0,1);")}}} else {{\n{gen(p.c,up+f" LAY(0,{n}u,0,0,1);")}}}\nif(left<1||tr+1>tlim) {stop(f"LAY(0,{n}u,{q},1,0);")} left--; NOTE({q}); }}\n'
        uid[0]+=1; k=f'k{uid[0]}'; return f'{{ U {k}={"r->from" if root else 0}; for(;;{k}++){{ if(left<1||tr+2>tlim) {stop(f"LAY({k},{n}u,0,0,0);")} left--;\nif(!{v(p.a)}){{ NOTE((u){k}); NOTE((u)({k}>>32)); break; }}\n{gen(p.b,up+f" LAY({k},{n}u,0,0,1);")}}} }}\n'
    for n in want:
        top[0]=0; body=gen(n,'',True); out.append('static ' if write else '__declspec(dllexport) ' if os.name=='nt' else ''); out.append(f'int h{n}(Run*r,I*pl,U tlim){{ if(r->size<{top[0]}u){{ LAY({"r->from" if NAME[P[n].op]=="AGAIN" else 0},{n}u,0,0,0); return 0; }} I left=*pl; i*restrict m=r->m; i*restrict T=r->trail; const u K=r->trmask,bs=r->base,cells=r->cells; U tr=r->tr; (void)bs; (void)cells;\n{body}out: __attribute__((unused));\n*pl=left; r->tr=tr; if(tr-r->low>(U)K+1) r->low=tr-K-1; return 0; }}')
    if write: return '\n'.join(out),want
    text='\n'.join(out); tag=hashlib.sha256(text.encode()+b''.join(open(os.path.join(HERE,'core',f),'rb').read() for f in('alphaframer.h','alphaframer.c'))).hexdigest()[:16]; d=os.path.join(tempfile.gettempdir(),'alphaframer'); os.makedirs(d,exist_ok=True); lib=os.path.join(d,tag+EXT)
    if not os.path.exists(lib):
        with open(os.path.join(d,tag+'.c'),'w',encoding='utf8') as f: f.write(text)
        build(os.path.join(d,tag+'.c'),lib,'-w')
    D=C.CDLL(lib); t=(C.c_void_p*L.cap)()
    for n in want: t[n]=C.cast(getattr(D,f'h{n}'),C.c_void_p)
    L._hard=(D,t); L.r.hard=C.cast(t,C.c_void_p); return len(want)
