"""Alphaframer for people: text is only a way of looking.  The life itself is pieces and cells (core/alphaframer.c).
  python af.py run FILE.af [--ticks N]     live; stopped after N ticks the life is kept beside the file, and `run` goes on from there
  python af.py back FILE.af                undo all it did since it began, as far as it remembers
  python af.py show FILE.af [PIECE]        write the pieces as text again
  python af.py cells FILE.af               what the cells hold
"""
import ast,ctypes as C,os,re,subprocess,struct,sys,zlib
HERE=os.path.dirname(os.path.abspath(__file__)); u32,i32,u8,u16,u64=C.c_uint32,C.c_int32,C.c_uint8,C.c_uint16,C.c_uint64; NONE=0xffffffff
OPS={n:i for i,n in enumerate('NUM CELL AT ADD SUB MUL DIV MOD SHR AND XOR MIN MAX LT LE EQ NE ARR'.split())}; OPS.update({n:32+i for i,n in enumerate('INC DEC MIX SET SWAP THEN AGAIN IF TRY HEAR SAY FLOW GROW NOP LOOK MAKE DO'.split())}); NAME={v:k for k,v in OPS.items()}
class Piece(C.Structure): _fields_=[('op',u8),('k',u8),('w',u16),('a',u32),('b',u32),('c',u32),('sum',u32)]
class Shelf(C.Structure): _fields_=[('p',C.POINTER(Piece)),('n',u32),('cap',u32),('tab',C.POINTER(u32)),('mask',u32),('cells',u32)]
class Frame(C.Structure): _fields_=[('mark',u64),('node',u32),('k',u32),('back',u8),('ph',u8),('run',u8),('pad',u8),('pad2',u32)]
HEAR=C.CFUNCTYPE(i32,C.c_void_p,i32); SAY=C.CFUNCTYPE(None,C.c_void_p,i32,i32)
class Run(C.Structure): _fields_=[('m',C.POINTER(i32)),('st',C.POINTER(Frame)),('top',u32),('stcap',u32),('trail',C.POINTER(i32)),('trmask',u32),('slips',u32),('tr',u64),('said',u64),('ticks',u64),('hear',HEAR),('say',SAY),('who',C.c_void_p)]
def core():
    src=os.path.join(HERE,'core','alphaframer.c'); out=os.path.join(HERE,'core','alphaframer.dll' if os.name=='nt' else 'alphaframer.so')
    if not os.path.exists(out) or os.path.getmtime(out)<max(os.path.getmtime(src),os.path.getmtime(src[:-1]+'h')): subprocess.run(['clang' if os.name=='nt' else 'cc','-O3','-shared','-fPIC' if os.name!='nt' else '-O3',src,'-o',out],check=True)
    L=C.CDLL(out); S,R=C.POINTER(Shelf),C.POINTER(Run)
    L.af_init.argtypes=[S,C.POINTER(Piece),u32,C.POINTER(u32),u32,u32]; L.af_join.argtypes=[S,C.c_int,C.c_int,u32,u32,u32]; L.af_join.restype=u32; L.af_load.argtypes=[S,u32]; L.af_load.restype=u32
    L.af_start.argtypes=[R,S,u32]; L.af_undo.argtypes=[R,S,u32,u64]; L.af_turn_back.argtypes=[R,S,u64]; L.af_go.argtypes=[R,S,C.c_int64]; return L
class Life:
    """cells, shelf and run together: the whole of a being written in this language"""
    def __init__(s,cells,cap=1<<16,stack=4096,trail=1<<20):
        s.L=core(); s.ncell,s.cap,s.stack,s.ntrail=cells,cap,stack,trail; s.p=(Piece*cap)(); s.tab=(u32*(cap*4))(); s.m=(i32*max(cells,1))(); s.st=(Frame*stack)(); s.trail=(i32*trail)(); s.shelf=Shelf(); s.L.af_init(s.shelf,s.p,cap,s.tab,cap*4,cells); s.said=[]; s.ears=lambda port:0; s.mouth=lambda port,v:s.said.append((port,v)); s.names={}; s.where={}; s.main=None
        s.r=Run(s.m,s.st,0,stack,s.trail,trail-1,0,0,0,0,HEAR(lambda w,p:s.ears(p)),SAY(lambda w,p,v:s.mouth(p,v)),None)
    def join(s,op,a=0,b=0,c=0,k=0):
        n=s.L.af_join(s.shelf,OPS[op],k,a&NONE,b&NONE,c&NONE); 
        if n==NONE: raise SyntaxError(f'these cannot be joined: {op} {a} {b} {c}')
        return n
    def start(s,name): assert s.L.af_start(s.r,s.shelf,s.names[name] if isinstance(name,str) else name),'it lies too deep'
    def go(s,ticks=1<<60): return bool(s.L.af_go(s.r,s.shelf,ticks))
    def undo(s,name,mark=0): return bool(s.L.af_undo(s.r,s.shelf,s.names[name] if isinstance(name,str) else name,mark)) and not s.go()
    def turn_back(s,mark=0): return bool(s.L.af_turn_back(s.r,s.shelf,mark)) and not s.go()
    def __getitem__(s,name): a,n=s.where[name]; return s.m[a] if n is None else list(s.m[a:a+n])
    def __setitem__(s,name,v):
        a,n=s.where[name]
        if n is None: s.m[a]=v
        else:
            for i,x in enumerate(v): s.m[a+i]=x
    def save(s,path):       # written whole beside the old one, then put in its place: a power cut costs nothing already kept
        r=s.r; names=repr((s.names,s.where,s.main)).encode(); nt=min(r.tr,s.ntrail); body=struct.pack('<9Q',s.ncell,s.cap,s.stack,s.ntrail,s.shelf.n,r.top,r.tr,r.said,r.ticks)+struct.pack('<IQ',r.slips,len(names))+names+bytes(s.p)[:20*s.shelf.n]+bytes(s.m)+bytes(s.st)[:32*r.top]+(bytes(s.trail) if nt==s.ntrail else bytes(s.trail)[:4*nt])
        with open(path+'.new','wb') as f: f.write(b'AFLIFE01'+struct.pack('<I',zlib.crc32(body))+body); f.flush(); os.fsync(f.fileno())
        os.replace(path+'.new',path)
    @staticmethod
    def wake(path):
        d=open(path,'rb').read(); assert d[:8]==b'AFLIFE01' and zlib.crc32(d[12:])==struct.unpack('<I',d[8:12])[0],'this life is torn'; o=12; nc,cap,st,nt,n,top,tr,said,ticks=struct.unpack_from('<9Q',d,o); o+=72; slips,ln=struct.unpack_from('<IQ',d,o); o+=12; s=Life(nc,cap,st,nt); s.names,s.where,s.main=ast.literal_eval(d[o:o+ln].decode()); o+=ln
        def fill(x,size):
            nonlocal o; C.memmove(x,d[o:o+size],size); o+=size
        fill(s.p,20*n); assert s.L.af_load(s.shelf,n)==n,'a piece is torn'; fill(s.m,4*nc); fill(s.st,32*top); fill(s.trail,4*min(tr,nt)); s.r.top,s.r.tr,s.r.said,s.r.ticks,s.r.slips=top,tr,said,ticks,slips; return s
# ---------------------------------------------------------------- text -> pieces
BIN={ast.Add:'ADD',ast.Sub:'SUB',ast.Mult:'MUL',ast.FloorDiv:'DIV',ast.Mod:'MOD',ast.RShift:'SHR',ast.BitAnd:'AND',ast.BitXor:'XOR'}; CMP={ast.Lt:'LT',ast.LtE:'LE',ast.Eq:'EQ',ast.NotEq:'NE',ast.Gt:'LT',ast.GtE:'LE'}
def read(text,spare=64,**kw):
    lines=[]; decl=[]; at=0; where={}
    for no,l in enumerate(text.split('\n'),1):
        l=l.split('#')[0].rstrip()
        if l.strip(): lines.append((no,len(l)-len(l.lstrip()),l.strip()))
    for no,ind,l in lines:
        m=re.match(r'cell\s+(\w+)(?:\[(\d+)\])?(?:\s*=\s*(.*))?$',l) if ind==0 else None
        if m: n=int(m[2]) if m[2] else None; where[m[1]]=(at,n); decl.append((at,n or 1,m[3],no)); at+=n or 1
    L=Life(at+spare,**kw); L.where=where
    for a,n,v,no in decl:
        if v:
            v=[int(x,0) for x in v.split()]
            for i in range(n): L.m[a+i]=v[i%len(v)]
    def val(t,no):
        def e(x):
            if isinstance(x,ast.Constant): return L.join('NUM',int(x.value))
            if isinstance(x,ast.UnaryOp) and isinstance(x.op,ast.USub): return L.join('NUM',-x.operand.value) if isinstance(x.operand,ast.Constant) else L.join('SUB',L.join('NUM',0),e(x.operand))
            if isinstance(x,ast.Name):
                if x.id in where: assert where[x.id][1] is None,f'line {no}: {x.id} is a row of cells, say which one'; return L.join('CELL',where[x.id][0])
                if x.id in L.names: return L.join('NUM',L.names[x.id])           # the name of a piece used as a value is its number
                raise SyntaxError(f'line {no}: nobody here is called {x.id}')
            if isinstance(x,ast.Subscript):
                a,n=where[x.value.id]; i=x.slice
                if isinstance(i,ast.Constant): return L.join('CELL',a+i.value%(n or 1))
                return L.join('AT',a,e(i),n or 1)
            if isinstance(x,ast.BinOp): return L.join(BIN[type(x.op)],e(x.left),e(x.right))
            if isinstance(x,ast.Compare): a,b=e(x.left),e(x.comparators[0]); t=type(x.ops[0]); return L.join(CMP[t],b,a) if t in (ast.Gt,ast.GtE) else L.join(CMP[t],a,b)
            if isinstance(x,ast.Call) and x.func.id in ('min','max'): return L.join(x.func.id.upper(),*map(e,x.args))
            raise SyntaxError(f'line {no}: not a value: {t}')
        return e(ast.parse(t.strip(),mode='eval').body)
    row=lambda n,no: L.join('ARR',where[n][0],0,where[n][1] or 1)
    def block(i,ind):
        out=[]
        while i<len(lines) and lines[i][1]==ind:
            no,_,l=lines[i]; i+=1
            def body(i): 
                assert i<len(lines) and lines[i][1]>ind,f'line {no}: nothing stands inside'; return block(i,lines[i][1])
            if m:=re.match(r'while\s+(.*):$',l): b,i=body(i); out.append(L.join('AGAIN',val(m[1],no),b))
            elif m:=re.match(r'if\s+(.*):$',l):
                b,i=body(i); z=L.join('NOP')
                if i<len(lines) and lines[i][1]==ind and lines[i][2]=='else:': i+=1; z,i=body(i)
                out.append(L.join('IF',val(m[1],no),b,z))
            elif l=='try:':
                b,i=body(i); assert i<len(lines) and lines[i][1]==ind and lines[i][2].startswith('keep if '),f'line {no}: a try ends with `keep if ...`'; out.append(L.join('TRY',b,val(lines[i][2][8:],no))); i+=1
            elif l=='rest': out.append(L.join('NOP'))
            elif m:=re.match(r'hear\s+(.*)\s+from\s+(.*)$',l): out.append(L.join('HEAR',val(m[1],no),val(m[2],no)))
            elif m:=re.match(r'say\s+(.*)\s+to\s+(.*)$',l): out.append(L.join('SAY',val(m[1],no),val(m[2],no)))
            elif m:=re.match(r'do\s+(.*)$',l): out.append(L.join('DO',val(m[1],no)))
            elif m:=re.match(r'look\s+(.*)\s+at\s+(.*)\s+part\s+(.*)$',l): out.append(L.join('LOOK',val(m[1],no),val(m[2],no),val(m[3],no)))
            elif m:=re.match(r'make\s+(.*)\s+of\s+(\w+)$',l): out.append(L.join('MAKE',val(m[1],no),row(m[2],no)))
            elif m:=re.match(r'flow\s+(\w+)\s*\+=\s*(\w+)(\'?)\s*\*\s*(\w+)\s*>>\s*(\d+)$',l): out.append(L.join('FLOW',row(m[1],no),row(m[2],no),row(m[4],no),k=int(m[5])+32*bool(m[3])))
            elif m:=re.match(r'grow\s+(\w+)\s*\+=\s*(\w+)\s*\*\s*(\w+)\s*>>\s*(\d+)$',l): out.append(L.join('GROW',row(m[1],no),row(m[2],no),row(m[3],no),k=int(m[4])))
            elif m:=re.match(r'(.*?)\s*<->\s*(.*)$',l): out.append(L.join('SWAP',val(m[1],no),val(m[2],no)))
            elif m:=re.match(r'(.*?)\s*(\+=|-=|\^=|(?<![<>=!])=(?!=))\s*(.*)$',l): out.append(L.join({'+=':'INC','-=':'DEC','^=':'MIX','=':'SET'}[m[2]],val(m[1],no),val(m[3],no)))
            elif l in L.names: out.append(L.names[l])
            else: raise SyntaxError(f'line {no}: I do not know what this does: {l}')
        assert i>=len(lines) or lines[i][1]<ind,f'line {lines[i][0]}: it stands too far in'
        n=out[-1]
        for x in out[-2::-1]: n=L.join('THEN',x,n)
        return n,i
    i=0
    while i<len(lines):
        no,ind,l=lines[i]
        if l.startswith('cell '): i+=1; continue
        m=re.match(r'to\s+(\w+):$',l); assert m and ind==0 and i+1<len(lines) and lines[i+1][1]>0,f'line {no}: here only `cell ...` or `to NAME:`'
        n,i=block(i+1,lines[i+1][1]); L.names[m[1]]=n; L.main=m[1]
    return L
# ---------------------------------------------------------------- pieces -> text
def show(L,n,names=True):
    own={v:k for k,v in L.names.items() if names and v!=n}; cells={a+i:(k if c is None else f'{k}[{i}]') for k,(a,c) in L.where.items() for i in range(c or 1)}; rows={a:k for k,(a,c) in L.where.items()}; SIGN=dict(ADD='+',SUB='-',MUL='*',DIV='//',MOD='%',SHR='>>',AND='&',XOR='^',LT='<',LE='<=',EQ='==',NE='!=')
    def v(n):
        p=L.p[n]; o=NAME[p.op]
        if o=='NUM': return str(C.c_int32(p.a).value)
        if o=='CELL': return cells.get(p.a,f'cell{p.a}')
        if o=='AT': return f'{rows.get(p.a,"cells"+str(p.a))}[{v(p.b)}]'
        if o in('MIN','MAX'): return f'{o.lower()}({v(p.a)}, {v(p.b)})'
        return f'({v(p.a)} {SIGN[o]} {v(p.b)})'
    R=lambda n: rows.get(L.p[n].a,f'cells{L.p[n].a}'); out=[]
    def d(n,t):
        p=L.p[n]; o=NAME[p.op]; w=lambda s: out.append('    '*t+s)
        if n in own: return w(own[n])
        if o=='THEN': d(p.a,t); d(p.b,t)
        elif o in('INC','DEC','MIX','SET'): w(f'{v(p.a)} {dict(INC="+=",DEC="-=",MIX="^=",SET="=")[o]} {v(p.b)}')
        elif o=='SWAP': w(f'{v(p.a)} <-> {v(p.b)}')
        elif o=='AGAIN': w(f'while {v(p.a)}:'); d(p.b,t+1)
        elif o=='IF':
            w(f'if {v(p.a)}:'); d(p.b,t+1)
            if NAME[L.p[p.c].op]!='NOP': w('else:'); d(p.c,t+1)
        elif o=='TRY': w('try:'); d(p.a,t+1); w(f'keep if {v(p.b)}')
        elif o=='HEAR': w(f'hear {v(p.a)} from {v(p.b)}')
        elif o=='SAY': w(f'say {v(p.a)} to {v(p.b)}')
        elif o=='NOP': w('rest')
        elif o=='DO': w(f'do {v(p.a)}')
        elif o=='LOOK': w(f'look {v(p.a)} at {v(p.b)} part {v(p.c)}')
        elif o=='MAKE': w(f'make {v(p.a)} of {R(p.b)}')
        elif o=='FLOW': w(f"flow {R(p.a)} += {R(p.b)}{chr(39) if p.k&32 else ''} * {R(p.c)} >> {p.k&31}")
        else: w(f'grow {R(p.a)} += {R(p.b)} * {R(p.c)} >> {p.k&31}')
    d(n,1); return '\n'.join(out)
if __name__=='__main__':
    what,f=sys.argv[1:3]; kept=f+'.life'; L=Life.wake(kept) if os.path.exists(kept) and what!='show' else read(open(f,encoding='utf8').read())
    if what=='run':
        t=int(sys.argv[sys.argv.index('--ticks')+1]) if '--ticks' in sys.argv else 1<<60; L.mouth=lambda port,v: print(f'says to {port}: {v}')
        if not L.r.top: L.start(L.main)
        more=L.go(t); L.save(kept); print('still going, kept' if more else 'done',f'| {L.r.ticks} ticks')
    elif what=='back': print('came back' if (L.turn_back() if L.r.top else L.undo(L.main)) else 'cannot: it spoke to the world, or it is too long ago'); L.save(kept)
    elif what=='cells': [print(k,'=',L[k]) for k in L.where]
    elif what=='show':
        for k in ([sys.argv[3]] if len(sys.argv)>3 else L.names): print(f'to {k}:\n{show(L,L.names[k])}\n')
