"""The machine code for phones, tried without a phone: what native.c writes for AArch64 is read by LLVM's own disassembler, and what it read is lived here line by line, beside the slow core.  python tests/test_arm.py [HOW MANY]"""
import os,sys,re,random,subprocess,tempfile; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); import af; from af import *
here=os.path.dirname(os.path.abspath(__file__)); D=tempfile.mkdtemp(); M64=2**64-1; M32=2**32-1
open(D+'/a.c','w').write('#include <stdint.h>\n__declspec(align(4096)) uint8_t af_arena[1<<24];\n' if os.name=='nt' else '#include <stdint.h>\nuint8_t af_arena[1<<24];\n'); lib=D+'/arm'+EXT
build(os.path.join(here,'../core/alphaframer.c'),lib,'-w','-DAF_ARM=1','-DAF_BARE=1',os.path.join(here,'../core/native.c'),D+'/a.c','-Wl,--export-all-symbols' if os.name=='nt' else '-g0'); A_=C.CDLL(lib); base=C.addressof(C.c_uint8.in_dll(A_,'af_arena'))
def rd(a,n): return int.from_bytes(C.string_at(a,n),'little')
def wr(a,v,n): C.memmove(a,(v&((1<<8*n)-1)).to_bytes(n,'little'),n)
def s32(v): v&=M32; return v-(v>>31<<32)
def s64(v): v&=M64; return v-(v>>63<<64)
def read_arm(code):
    open(D+'/c.s','w').write('.text\n'+''.join(f'.inst {int.from_bytes(code[z:z+4],"little")}\n' for z in range(0,len(code)&~3,4))); subprocess.run(['clang','--target=aarch64-linux-gnu','-c',D+'/c.s','-o',D+'/c.o'],check=True)
    t=subprocess.run(['llvm-objdump','-d','--no-show-raw-insn','-M','no-aliases',D+'/c.o'],capture_output=True,text=True,check=True).stdout; o={}
    for l in t.split('\n'):
        m=re.match(r'\s*([0-9a-f]+):\s+(\S+)\s*(.*)',l)
        if m: o[int(m[1],16)]=(m[2],[x.strip() for x in re.split(r',(?![^\[]*\])',m[3].split('//')[0].split('<')[0].strip())] if m[3] else [])
    return o
count=[0]; used=set()
class Arm:
    def __init__(s,prog): s.p=prog; s.stack=C.create_string_buffer(1<<16)
    def run(s,at,a0,a1,a2):
        r=[0]*31; r[0],r[1],r[2]=a0,a1,a2; top=(C.addressof(s.stack)+60000)&~15; sp=top; saved=[0x1111*(i+1) for i in range(31)]; r[19:31]=saved[19:31]; r[30]=0xdead0000; n=z=c=v=0; pc=at-base
        def g(x):
            if x=='sp': return sp
            if x in('wzr','xzr'): return 0
            if x[0]=='#': return int(x[1:],0)
            return r[int(x[1:])]&(M32 if x[0]=='w' else M64)
        def p(x,val):
            nonlocal sp
            if x=='sp': sp=val&M64
            elif x not in('wzr','xzr'): r[int(x[1:])]=val&(M32 if x[0]=='w' else M64)
        def adr(x):
            q=[y.strip() for y in x.strip('[]').split(',')]; a=g(q[0])
            if len(q)==1: return a
            if q[1][0]=='#': return a+int(q[1][1:],0)
            assert len(q)==3 and q[2]=='uxtw #2',x; return a+((g(q[1])&M32)<<2)
        cond=dict(eq=lambda:z,ne=lambda:not z,hs=lambda:c,lo=lambda:not c,hi=lambda:c and not z,ls=lambda:not c or z,ge=lambda:n==v,lt=lambda:n!=v,gt=lambda:not z and n==v,le=lambda:z or n!=v)
        while 1:
            op,a=s.p[pc]; count[0]+=1; used.add(op); pc+=4; w=a and a[0][0]=='w'; bits=32 if w else 64; mask=(1<<bits)-1
            if op in('add','sub'): x,y=g(a[1]),g(a[2]); y=y<<int(a[3].split('#')[1]) if len(a)>3 else y; p(a[0],x+y if op=='add' else x-y)
            elif op in('subs','adds','cmp','cmn'):
                if op[0]=='c': op='subs' if op=='cmp' else 'adds'; a=['wzr' if w else 'xzr']+a

                assert a[0] in('wzr','xzr'); x,y=g(a[1])&mask,g(a[2])&mask; f=s32 if w else s64; t=x-y if op=='subs' else x+y; q=f(x)-f(y) if op=='subs' else f(x)+f(y); n=int(t>>(bits-1)&1); z=int(t&mask==0); c=int(x>=y if op=='subs' else t>mask); v=int(f(t&mask)!=q)
            elif op=='mov': p(a[0],g(a[1]))
            elif op in('lsr','asr','lsl'): x,y=g(a[1])&mask,g(a[2])&(bits-1); p(a[0],x>>y if op=='lsr' else x<<y if op=='lsl' else (s32 if w else s64)(x)>>y)
            elif op=='mul': p(a[0],g(a[1])*g(a[2]))
            elif op=='neg': p(a[0],-g(a[1]))
            elif op=='mvn': p(a[0],~g(a[1]))
            elif op=='cset': p(a[0],int(bool(cond[a[1]]())))
            elif op=='movz': p(a[0],int(a[1][1:],0)<<(int(a[2].split('#')[1]) if len(a)>2 else 0))
            elif op=='movn': p(a[0],~(int(a[1][1:],0)<<(int(a[2].split('#')[1]) if len(a)>2 else 0)))
            elif op=='movk': h=int(a[2].split('#')[1]) if len(a)>2 else 0; p(a[0],g(a[0])&~(0xffff<<h)|int(a[1][1:],0)<<h)
            elif op in('and','orr','eor'): x,y=g(a[1]),g(a[2]); p(a[0],x&y if op=='and' else x|y if op=='orr' else x^y)
            elif op in('ldr','str'):
                q=4 if w else 8; t=adr(a[1]); p(a[0],rd(t,q)) if op=='ldr' else wr(t,g(a[0]),q)
            elif op=='madd': p(a[0],g(a[1])*g(a[2])+g(a[3]))
            elif op=='msub': p(a[0],g(a[3])-g(a[1])*g(a[2]))
            elif op=='sdiv': x,y=s32(g(a[1])),s32(g(a[2])); q=abs(x)//abs(y) if y else 0; p(a[0],-q if (x<0)!=(y<0) else q)
            elif op=='udiv': x,y=g(a[1]),g(a[2]); p(a[0],x//y if y else 0)
            elif op=='lslv': p(a[0],g(a[1])<<(g(a[2])&31))
            elif op=='asrv': p(a[0],s32(g(a[1]))>>(g(a[2])&31))
            elif op in('ubfm','sbfm'):
                R,S,x=int(a[2][1:],0),int(a[3][1:],0),g(a[1]); q=(x>>R)&((1<<(S-R+1))-1) if S>=R else (x&((1<<(S+1))-1))<<(bits-R); top_=S-R if S>=R else S+bits-R; p(a[0],q if op=='ubfm' else q-((q>>top_&1)<<(top_+1)))
            elif op in('csel','csinc'): p(a[0],g(a[1]) if cond[a[3]]() else g(a[2])+(op=='csinc'))
            elif op=='b': pc=int(a[0],16)
            elif op[:2]=='b.': pc=int(a[0],16) if cond[op[2:]]() else pc
            elif op in('cbz','cbnz'): pc=int(a[1],16) if (g(a[0])==0)==(op=='cbz') else pc
            elif op=='blr':
                assert sp%16==0; C.CFUNCTYPE(None,u64,u64,u64,u64)(g(a[0]))(*r[:4]); r[0:19]=[0xBAD0BAD0BAD0+i for i in range(19)]; r[30]=0
            elif op=='ret': assert sp==top and r[19:30]==saved[19:30] and r[30]==0xdead0000,'what was lent is not given back'; return s32(r[0])
            else: raise AssertionError(f'{op} {a}')
H=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,u64); AF=A_.af_native; AF.argtypes=[C.POINTER(Native),C.POINTER(Run),C.POINTER(Shelf),C.c_int]
def arm(L):      # life L goes as ARM code from now on
    L.fast=False; AF(L.nat,L.r,L.shelf,1); t=C.cast(L.nat.hard,C.POINTER(C.c_void_p)); m=Arm(read_arm(C.string_at(base,L.nat.at))); L._keep=[]
    for j in range(L.shelf.n):
        if t[j]: f=H(lambda r,l,lim,at=t[j]: m.run(at,r,l,lim)); L._keep.append(f); t[j]=C.cast(f,C.c_void_p).value
    return L.nat.made
bad=0; made=0; names=dict(src=open(os.path.join(here,'test_hard.py'),encoding='utf8').read()); ns={}; exec(names['src'][names['src'].index('def value'):names['src'].index('bad=0')],dict(random=random),ns)
nat=open(os.path.join(here,'test_native.py'),encoding='utf8').read(); g=dict(globals()); exec(nat[nat.index('def two'):nat.index('A,B=two(make=table)')],g); exec(nat[nat.index('def deep'):nat.index('wrong=left=0')],g); N=int(sys.argv[1]) if sys.argv[1:] else 60
def beside(name,A,B,ticks,lot):
    global bad,made
    err=[]
    made+=arm(B); born=list(A.m); A.fast=False; A.start('live'); B.start('live'); left=ticks
    while left>0:
        q=min(left,lot.choice((3,40,900,20000))); left-=q; a=A.go(q); b=B.go(q)
        if a!=b or list(A.m)!=list(B.m) or (A.r.tr,A.r.low,A.r.ticks,A.r.top)!=(B.r.tr,B.r.low,B.r.ticks,B.r.top): bad+=1; print('differs',name,(A.r.tr,A.r.low,A.r.ticks,A.r.top),(B.r.tr,B.r.low,B.r.ticks,B.r.top)); return
        if not a: break
    if A.undo()!=B.undo() or list(A.m)!=list(B.m): bad+=1; print('does not come home',name)
src_=names['src']; i=src_.index("head='")+5; head=eval(src_[i:src_.index('\n',i)])
for seed in range(N):
    r=random.Random(seed+5000); block=ns['block']; ns_=block.__globals__; ns_.update(ns); text=head+'to part(u, &p, &q[7]):\n    let w = 2\n    let mine[5]\n'+'\n'.join(block(r,1,0,True))+'\nto live:\n'+'\n'.join(block(r,1,0,False))+'\n'; beside(f'program {seed}',read(text,trail=1<<12),read(text,trail=1<<12),20000,r)
    g['deep'].__globals__.update(E=g['E']) if 'E' in g else None; f=g['deep'](seed); beside(f'deep {seed}',f(),f(),1500,r)
beside('the numbers at the edge',g['table'](),g['table'](),60000,random.Random(1)); beside('learning',*(read(open(os.path.join(here,'../examples/learn.af'),encoding='utf8').read()) for _ in '12'),30000,random.Random(2))
print(f'ARM code: {made} pieces, {count[0]:,} instructions of {len(used)} kinds lived, wrong {bad}'); sys.exit(bad>0)
