"""Alphaframer for people: text is only a way of looking.  The life itself is pieces and cells (core/alphaframer.c).
  python af.py run FILE.af [--ticks N] [--hard]   live.  The life is kept in FILE.af.life, also every ten seconds; `run` goes on from there, or does `live` once more
  python af.py back FILE.af                       undo the last run, or what is half done; again for the one before
  python af.py new FILE.af                        put the kept life aside (FILE.af.life.old) and begin a new one
  python af.py show FILE.af [PIECE]               the pieces of the kept life, or of the text, written as text again
  python af.py cells FILE.af                      what the cells hold
"""
import ast,ctypes as C,hashlib,os,re,subprocess,struct,sys,tempfile,time,zlib
HERE=os.path.dirname(os.path.abspath(__file__)); u32,i32,u8,u16,u64=C.c_uint32,C.c_int32,C.c_uint8,C.c_uint16,C.c_uint64; NONE=0xffffffff
VALS='NUM CELL AT LOC LAT REF ADR TICKS ADD SUB MUL DIV MOD SHL SHR AND OR XOR MIN MAX LT LE EQ NE ARR LARR RREF ARG BOUND'.split(); DOES='INC DEC MIX SET SWAP THEN AGAIN IF TRY HEAR SAY FLOW GROW NOP LOOK MAKE DO CALL'.split(); OPS={n:i for i,n in enumerate(VALS)}|{n:32+i for i,n in enumerate(DOES)}; NAME={v:k for k,v in OPS.items()}
class Wrong(Exception): pass
class Piece(C.Structure): _fields_=[('op',u8),('k',u8),('w',u16),('a',u32),('b',u32),('c',u32),('sum',u32)]
class Shelf(C.Structure): _fields_=[('p',C.POINTER(Piece)),('n',u32),('cap',u32),('tab',C.POINTER(u32)),('mask',u32),('cells',u32)]
class Frame(C.Structure): _fields_=[('mark',u64),('node',u32),('k',u32),('back',u8),('ph',u8),('run',u8),('pad',u8),('pad2',u32)]
assert C.sizeof(Frame)==24 and C.sizeof(Piece)==20
HEAR=C.CFUNCTYPE(i32,C.c_void_p,i32); SAY=C.CFUNCTYPE(None,C.c_void_p,i32,i32); BIG='tr low said begun floor dead ticks owe'.split(); SMALL='cells stcap trmask top last base size trial wlo wlen slips going'.split()
class Run(C.Structure): _fields_=[('m',C.POINTER(i32)),('st',C.POINTER(Frame)),('trail',C.POINTER(i32)),('hard',C.c_void_p),('hear',HEAR),('say',SAY),('who',C.c_void_p)]+[(n,u64) for n in BIG]+[(n,u32) for n in SMALL]
CC=['clang' if os.name=='nt' else 'cc']; EXT='.dll' if os.name=='nt' else '.so'
def build(src,out,*more): 
    r=subprocess.run(CC+['-O3','-march=native','-shared']+([] if os.name=='nt' else ['-fPIC'])+[src,*more,'-o',out],capture_output=True,text=True)
    if r.returncode: raise Wrong('the C compiler refused:\n'+r.stderr[:2000])
_core=None
def core():
    global _core
    if _core: return _core
    src=os.path.join(HERE,'core','alphaframer.c'); out=os.path.join(HERE,'core','alphaframer'+EXT)
    if not os.path.exists(out) or os.path.getmtime(out)<max(os.path.getmtime(src),os.path.getmtime(src[:-1]+'h')): build(src,out)
    L=_core=C.CDLL(out); S,R,P,U=C.POINTER(Shelf),C.POINTER(Run),C.POINTER(Piece),C.POINTER(u32)
    for f,a,r in [('init',[S,P,u32,U,u32,u32],C.c_int),('join',[S,C.c_int,C.c_int,u32,u32,u32],u32),('load',[S,u32],u32),('born',[R,C.POINTER(i32),u32,u32,C.POINTER(Frame),u32,C.POINTER(i32),u32],C.c_int),('sound',[R,S],C.c_int),('start',[R,S,u32],C.c_int),('undo',[R,S],C.c_int),('go',[R,S,C.c_int64],C.c_int)]: g=getattr(L,'af_'+f); g.argtypes=a; g.restype=r
    return L
class Life:
    """cells, shelf and run together: the whole of a being written in this language"""
    def __init__(s,named,spare=4096,cap=1<<16,stack=4096,trail=1<<20):
        if trail<1024 or trail&(trail-1): raise Wrong(f'a trail must hold 1024, 2048, 4096 ... words, not {trail}')
        if not(0<cap<1<<28 and 0<stack<1<<20 and 0<named<1<<30 and 0<=spare<1<<30): raise Wrong('such a life cannot be')
        s.L=core(); s.cells,s.named,s.cap,s.stack,s.ntrail=named+spare,named,cap,stack,trail; t=1
        while t<=cap*2: t*=2
        s.p=(Piece*cap)(); s.tab=(u32*t)(); s.m=(i32*s.cells)(); s.st=(Frame*stack)(); s.trail=(i32*trail)(); s.shelf=Shelf(); s.r=Run()
        if not s.L.af_init(s.shelf,s.p,cap,s.tab,t,named) or not s.L.af_born(s.r,s.m,s.cells,named,s.st,stack,s.trail,trail): raise Wrong('such a life cannot be')
        s.ears=lambda port:0; s.said=[]; s.mouth=lambda port,v:s.said.append((port,v)); s._h,s._s=HEAR(lambda w,p:s.ears(p)),SAY(lambda w,p,v:s.mouth(p,v)); s.r.hear,s.r.say=s._h,s._s; s.names,s.where,s.own,s.slot={}, {}, {}, {}; s.main=None; s.text=''
    def join(s,op,a=0,b=0,c=0,k=0):
        n=s.L.af_join(s.shelf,OPS[op],k,a&NONE,b&NONE,c&NONE)
        if n==NONE: raise Wrong('the shelf of pieces is full' if s.shelf.n>=s.cap else f'these cannot be joined: {op}'+(' (the rows do not fit one another, or lie over one another)' if op in('FLOW','GROW') else ' (too big)'))
        return n
    def start(s,name):
        n=s.names[name] if isinstance(name,str) else name; own=s.own.get(name)
        if own and own[0]: raise Wrong(f'{name} wants to be handed something; only another piece can do it')
        if own and own[1]: n=s.join('CALL',s.join('NUM',n),NONE,own[1])
        if not s.L.af_start(s.r,s.shelf,n): raise Wrong('something is still going' if s.r.top or s.r.owe else 'it lies too deep')
    def go(s,ticks=1<<60): return bool(s.L.af_go(s.r,s.shelf,ticks))
    def do(s,name): s.start(name); s.go()
    def undo(s):
        if not s.L.af_undo(s.r,s.shelf): return False
        s.go(); return True
    def __getitem__(s,name): a,n=s.where[name]; return s.m[a] if n is None else list(s.m[a:a+n])
    def __setitem__(s,name,v):
        a,n=s.where[name]; v=[v] if n is None else list(v)
        if len(v)!=(n or 1): raise Wrong(f'{name} has {n or 1} cells, not {len(v)}')
        for i,x in enumerate(v): s.m[a+i]=int(x)
    def save(s,path):       # written whole beside the old one, then put in its place: a power cut costs nothing already kept
        r=s.r; about=repr((s.names,s.where,s.own,s.slot,s.main,s.text)).encode(); nt=min(r.tr,s.ntrail); body=struct.pack('<7Q',s.named,s.cells-s.named,s.cap,s.stack,s.ntrail,s.shelf.n,len(about))+struct.pack('<8Q12I',*(getattr(r,n) for n in BIG+SMALL))+about+C.string_at(s.p,20*s.shelf.n)+C.string_at(s.m,4*s.cells)+C.string_at(s.st,24*r.top)+C.string_at(s.trail,4*nt)
        with open(path+'.new','wb') as f: f.write(b'AFLIFE02'+struct.pack('<I',zlib.crc32(body))+body); f.flush(); os.fsync(f.fileno())
        os.replace(path+'.new',path)
    @staticmethod
    def wake(path):
        d=open(path,'rb').read()
        if d[:8]!=b'AFLIFE02': raise Wrong(f'{path} is not a life of this version')
        if len(d)<172 or zlib.crc32(d[12:])!=struct.unpack('<I',d[8:12])[0]: raise Wrong(f'{path} is torn')
        named,spare,cap,st,nt,n,la=struct.unpack_from('<7Q',d,12); v=struct.unpack_from('<8Q12I',d,68); o=68+112; R=dict(zip(BIG+SMALL,v))
        if n>cap or R['top']>st or o+la+20*n+4*(named+spare)+24*R['top']+4*min(R['tr'],nt)!=len(d): raise Wrong(f'{path} does not hold together')
        s=Life(named,spare,cap,st,nt); s.names,s.where,s.own,s.slot,s.main,s.text=ast.literal_eval(d[o:o+la].decode()); o+=la
        for x,size in ((s.p,20*n),(s.m,4*s.cells),(s.st,24*R['top']),(s.trail,4*min(R['tr'],nt))): C.memmove(x,d[o:o+size],size); o+=size
        if s.L.af_load(s.shelf,n)!=n: raise Wrong(f'{path}: a piece is torn')
        for k,x in R.items():
            if k not in('cells','stcap','trmask'): setattr(s.r,k,x)
        if not s.L.af_sound(s.r,s.shelf): raise Wrong(f'{path}: this life would go astray')
        return s
    def harden(s,*names):
        import hard; return hard.harden(s,names or list(s.names))
# ---------------------------------------------------------------- text -> pieces
BIN={ast.Add:'ADD',ast.Sub:'SUB',ast.Mult:'MUL',ast.FloorDiv:'DIV',ast.Mod:'MOD',ast.RShift:'SHR',ast.LShift:'SHL',ast.BitAnd:'AND',ast.BitOr:'OR',ast.BitXor:'XOR'}; CMP={ast.Lt:'LT',ast.LtE:'LE',ast.Eq:'EQ',ast.NotEq:'NE',ast.Gt:'LT',ast.GtE:'LE'}; W=r'[^\W\d]\w*'
KEPT={'cell','to','let','while','if','else','try','keep','rest','hear','say','do','look','make','flow','grow','ticks','min','max','abs','at','and','or','not','with','within','in'}
def gives(l):
    """PLACE OP VALUE, where OP stands outside all brackets"""
    d=0
    for i,c in enumerate(l):
        d+=(c in '([')-(c in ')]')
        if d==0 and (m:=re.match(r'(//=|>>=|<<=|[-+^*%&|]=|=(?!=))',l[i:])) and i and l[i-1] not in '<>!=': return None,l[:i],m[1],l[i+len(m[1]):]
def read(text,**kw):
    lines=[]; where={}; decl=[]; at=0; heads={}
    for no,l in enumerate(text.split('\n'),1):
        l=l.split('#')[0].rstrip()
        if '\t' in l: raise Wrong(f'line {no}: a tab; use spaces')
        if l.strip(): lines.append((no,len(l)-len(l.lstrip()),l.strip()))
    def new(name,no,among):
        if name in KEPT: raise Wrong(f'line {no}: the word `{name}` already means something')
        if name in among or name in where or name in heads: raise Wrong(f'line {no}: there is already a `{name}`')
    for no,ind,l in lines:
        if ind: continue
        if l.startswith('cell '):
            m=re.fullmatch(rf'cell\s+({W})(?:\[(\d+)\])?(?:\s*=\s*(.+))?',l)
            if not m: raise Wrong(f'line {no}: a cell is written `cell NAME`, `cell NAME[HOW MANY]`, and `= numbers` after it if it is not born 0')
            new(m[1],no,()); n=int(m[2]) if m[2] else None
            if n==0: raise Wrong(f'line {no}: a row of no cells')
            try: v=[int(x,0) for x in m[3].split()] if m[3] else []
            except ValueError: raise Wrong(f'line {no}: only whole numbers, with spaces between them')
            if len(v)>1 and len(v)!=(n or 1): raise Wrong(f'line {no}: {len(v)} numbers for {n or 1} cells')
            if any(not -2**31<=x<2**31 for x in v): raise Wrong(f'line {no}: a cell holds -2147483648 to 2147483647')
            where[m[1]]=(at,n); decl.append((at,n or 1,v)); at+=n or 1
        else:
            m=re.fullmatch(rf'to\s+({W})\s*(?:\((.*)\))?\s*:',l)
            if not m: raise Wrong(f'line {no}: at the edge stands only `cell ...` or `to NAME:`')
            new(m[1],no,()); args=[]
            for a in filter(None,map(str.strip,(m[2] or '').split(','))):
                q=re.fullmatch(rf'(&?)({W})(?:\[(\d+)\])?',a)
                if not q or (q[3] and not q[1]): raise Wrong(f'line {no}: what is handed over is written NAME for a number, &NAME for a place, &NAME[HOW MANY] for a row')
                if q[2] in [x[0] for x in args]: raise Wrong(f'line {no}: two called {q[2]}')
                new(q[2],no,()); args.append((q[2],bool(q[1]),int(q[3]) if q[3] else None))
            if len(args)>16: raise Wrong(f'line {no}: no more than 16 can be handed over')
            heads[m[1]]=(no,args)
    if not heads: raise Wrong('nothing is done here: there is no `to NAME:`')
    slots={}; body_of={}; cur=None
    for no,ind,l in lines:
        if ind==0: cur=re.match(rf'to\s+({W})',l)[1] if l.startswith('to ') else None
        elif cur is None: raise Wrong(f'line {no}: it stands inside nothing')
        else: body_of.setdefault(cur,[]).append((no,ind,l))
    order=list(heads)
    for h in order:         # a piece that calls itself, or one further down, is reached through a hidden cell that holds its number
        if h not in body_of: raise Wrong(f'line {heads[h][0]}: {h} does nothing')
        for no,_,l in body_of[h]:
            for g in order[order.index(h):]:
                if g not in slots and re.search(rf'(?<!\w){re.escape(g)}(?!\w)',l): slots[g]=at; at+=1
    L=Life(max(at,1),**kw); L.where=where; L.text=text; L.slot=slots; J=L.join
    for a,n,v in decl:
        for i in range(n if v else 0): L.m[a+i]=v[i%len(v)]
    for h in order:
        args=heads[h][1]; loc={a:(i,n,ref) for i,(a,ref,n) in enumerate(args)}; top=[len(args)]; lazy=bool(args)
        def fixed(x,no,what='a number'):
            if isinstance(x,ast.UnaryOp) and isinstance(x.op,ast.USub): x,sg=x.operand,-1
            else: sg=1
            if not isinstance(x,ast.Constant) or type(x.value) is not int: raise Wrong(f'line {no}: {what} must be a whole number')
            v=sg*x.value
            if not -2**31<=v<2**32: raise Wrong(f'line {no}: {v} does not fit into a cell')
            return v
        def spot(x,no,whole=False):       # a place: one cell
            name=x.id if isinstance(x,ast.Name) else x.value.id if isinstance(x,ast.Subscript) and isinstance(x.value,ast.Name) else None
            if name is None: raise Wrong(f'line {no}: this is no place to keep something')
            if name in loc: a,n,ref=loc[name]
            elif name in where: (a,n),ref=where[name],None
            else: raise Wrong(f'line {no}: nobody here is called `{name}`')
            if isinstance(x,ast.Name):
                if n and not whole: raise Wrong(f'line {no}: {name} is a row of {n} cells; say which one, as {name}[0]')
                if ref: return J('REF',J('LOC',a),J('NUM',0),n or 1)
                return J('LOC' if ref is not None else 'CELL',a)
            if not n: raise Wrong(f'line {no}: {name} is one cell, not a row')
            if ref is False or ref is None:
                if isinstance(x.slice,ast.Constant) and type(x.slice.value) is int: 
                    if not 0<=x.slice.value<n: raise Wrong(f'line {no}: {name} has the cells 0 to {n-1}')
                    return J('CELL' if ref is None else 'LOC',a+x.slice.value)
                return J('AT' if ref is None else 'LAT',a,e(x.slice,no),n)
            return J('REF',J('LOC',a),e(x.slice,no),n)
        def e(x,no):
            if isinstance(x,ast.Constant) or (isinstance(x,ast.UnaryOp) and isinstance(x.op,ast.USub) and isinstance(x.operand,ast.Constant)): return J('NUM',fixed(x,no))
            if isinstance(x,ast.UnaryOp):
                if isinstance(x.op,ast.USub): return J('SUB',J('NUM',0),e(x.operand,no))
                if isinstance(x.op,ast.Not): return J('EQ',e(x.operand,no),J('NUM',0))
            if isinstance(x,ast.Name):
                if x.id=='ticks': return J('TICKS')
                if x.id in heads and x.id not in loc: return J('NUM',L.names[x.id]) if x.id in L.names else J('CELL',slots[x.id])
                if x.id in OPS: return J('NUM',OPS[x.id])
                return spot(x,no)
            if isinstance(x,ast.Subscript): return spot(x,no)
            if isinstance(x,ast.BinOp):
                if type(x.op) not in BIN: raise Wrong(f'line {no}: '+('there are only whole numbers here: use // ' if isinstance(x.op,ast.Div) else 'there is no such reckoning here'))
                return J(BIN[type(x.op)],e(x.left,no),e(x.right,no))
            if isinstance(x,ast.BoolOp):
                v=[J('NE',e(y,no),J('NUM',0)) for y in x.values]; n=v[0]
                for y in v[1:]: n=J('AND' if isinstance(x.op,ast.And) else 'OR',n,y)
                return n
            if isinstance(x,ast.Compare):
                s=[x.left]+x.comparators; n=None
                for o,a,b in zip(x.ops,s,s[1:]):
                    if type(o) not in CMP: raise Wrong(f'line {no}: there is no such comparison here')
                    a,b=e(a,no),e(b,no); q=J(CMP[type(o)],*((b,a) if type(o) in(ast.Gt,ast.GtE) else (a,b))); n=q if n is None else J('AND',n,q)
                return n
            if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and not x.keywords:
                f,a=x.func.id,x.args
                if f in('min','max') and len(a)>1:
                    n=e(a[0],no)
                    for y in a[1:]: n=J(f.upper(),n,e(y,no))
                    return n
                if f=='abs' and len(a)==1: y=e(a[0],no); return J('MAX',y,J('SUB',J('NUM',0),y))
                if f=='at' and len(a)==1: return address(a[0],no)
                if f in heads: raise Wrong(f'line {no}: {f} is a doing, not a value; hand it a place (&) to leave its answer in')
            raise Wrong(f'line {no}: not a value: {ast.unparse(x)}')
        def address(x,no):
            if isinstance(x,ast.Name) and x.id in loc and loc[x.id][2]: return J('LOC',loc[x.id][0])
            if isinstance(x,ast.Name) and ((x.id in loc and loc[x.id][1]) or (x.id in where and where[x.id][1])): x=ast.Subscript(x,ast.Constant(0))
            return J('ADR',spot(x,no))
        def parse(t,no):
            try: return ast.parse(t.strip(),mode='eval').body
            except (SyntaxError,ValueError): raise Wrong(f'line {no}: I cannot read `{t.strip()}`') from None
        val=lambda t,no: e(parse(t,no),no); place=lambda t,no: spot(parse(t,no),no)
        def row(t,no):
            m=re.fullmatch(rf'({W})(?:\[(.+):\s*(\d+)\s*\])?',t.strip()); 
            if not m or not(m[1] in loc or m[1] in where): raise Wrong(f'line {no}: `{t.strip()}` is no row; a row is NAME, or NAME[FROM:HOW MANY]')
            name=m[1]; a,n=(loc[name][0],loc[name][1]) if name in loc else where[name]; ref=loc[name][2] if name in loc else None; n=n or 1
            if m[2]:
                k=int(m[3]); b=J('ADD',J('LOC',a) if ref else J('ADR',J('LOC' if ref is not None else 'CELL',a)),val(m[2],no))
                if k>n or not k: raise Wrong(f'line {no}: {name} has {n} cells')
                return J('RREF',b,0,k)
            return J('RREF',J('LOC',a),0,n) if ref else J('LARR' if ref is not None else 'ARR',a,0,n)
        def handed(g,t,no):
            a=parse('_('+t+')',no).args if t.strip() else []; want=heads[g][1] if g else [(None,False,None)]*len(a)
            if len(a)!=len(want): raise Wrong(f'line {no}: {g} wants {len(want)} things handed over, not {len(a)}')
            v=[address(x,no) if w[1] else e(x,no) for x,w in zip(a,want)]; n=NONE
            for x,w in zip(a,want):
                if w[1] and w[2]:
                    nm=x.id if isinstance(x,ast.Name) else None; have=(loc[nm][1] if nm in loc else where.get(nm,(0,0))[1]) if nm else None
                    if nm and have!=w[2]: raise Wrong(f'line {no}: {g} wants a row of {w[2]} cells, {nm} has {have or 1}')
            for y in v[::-1]: n=J('ARG',y,n)
            return n,len(v)
        ls=body_of[h]
        def block(i,ind):
            out=[]
            while i<len(ls) and ls[i][1]==ind:
                no,_,l=ls[i]; i+=1
                def body(i): 
                    if i>=len(ls) or ls[i][1]<=ind: raise Wrong(f'line {no}: nothing stands inside')
                    return block(i,ls[i][1])
                try:
                    if m:=re.fullmatch(r'while\s+(.*):',l): c=val(m[1],no); b,i=body(i); out.append(J('AGAIN',c,b))
                    elif m:=re.fullmatch(r'if\s+(.*):',l):
                        c=val(m[1],no); b,i=body(i); z=J('NOP')
                        if i<len(ls) and ls[i][1]==ind and ls[i][2]=='else:': no=ls[i][0]; i+=1; z,i=body(i)
                        out.append(J('IF',c,b,z))
                    elif m:=re.fullmatch(r'try(?:\s+(\S.*?)\s+ticks)?(?:\s+within\s+(.+))?:',l):
                        lim=J('BOUND',val(m[1] or '0',no),row(m[2],no) if m[2] else NONE) if m[1] or m[2] else NONE; b,i=body(i)
                        if not(i<len(ls) and ls[i][1]==ind and ls[i][2].startswith('keep if ')): raise Wrong(f'line {no}: a try ends with `keep if ...`')
                        out.append(J('TRY',b,val(ls[i][2][8:],ls[i][0]),lim)); i+=1
                    elif l=='rest': out.append(J('NOP'))
                    elif m:=re.fullmatch(rf'let\s+({W})(?:\[(\d+)\])?(?:\s*=\s*(.+))?',l):
                        new(m[1],no,loc); n=int(m[2]) if m[2] else None
                        if n==0 or (n and m[3]) or top[0]+(n or 1)>256: raise Wrong(f'line {no}: a piece may have 256 cells of its own; a row of them is born 0')
                        v=val(m[3] or '0',no); a=top[0]; top[0]+=n or 1; loc[m[1]]=(a,n,False)
                        if n: 
                            for q in range(n): out.append(J('SET',J('LOC',a+q),J('NUM',0)))
                        else: out.append(J('SET',J('LOC',a),v))
                    elif m:=re.fullmatch(r'hear\s+(.*)\s+from\s+(.*)',l): out.append(J('HEAR',place(m[1],no),val(m[2],no)))
                    elif m:=re.fullmatch(r'say\s+(.*)\s+to\s+(.*)',l): out.append(J('SAY',val(m[1],no),val(m[2],no)))
                    elif m:=re.fullmatch(r'do\s+(.*?)\s+with\s+(.*)',l): a,n=handed(None,m[2],no); out.append(J('CALL',val(m[1],no),a,256 if n<=16 else n))
                    elif m:=re.fullmatch(r'do\s+(.*)',l): out.append(J('DO',val(m[1],no)))
                    elif m:=re.fullmatch(r'look\s+(.*)\s+at\s+(.*)\s+part\s+(.*)',l): out.append(J('LOOK',place(m[1],no),val(m[2],no),val(m[3],no)))
                    elif m:=re.fullmatch(r'make\s+(.*)\s+of\s+(.*)',l): out.append(J('MAKE',place(m[1],no),row(m[2],no)))
                    elif m:=re.fullmatch(r"flow\s+(.+?)\s*\+=\s*(.+?)('?)\s*\*\s*(.+?)\s*>>\s*(\d+)",l):
                        if int(m[5])>31: raise Wrong(f'line {no}: a shift is 0 to 31')
                        out.append(J('FLOW',row(m[1],no),row(m[2],no),row(m[4],no),k=int(m[5])+32*bool(m[3])))
                    elif m:=re.fullmatch(r'grow\s+(.+?)\s*\+=\s*(.+?)\s*\*\s*(.+?)\s*>>\s*(\d+)',l):
                        if int(m[4])>31: raise Wrong(f'line {no}: a shift is 0 to 31')
                        out.append(J('GROW',row(m[1],no),row(m[2],no),row(m[3],no),k=int(m[4])))
                    elif m:=re.fullmatch(r'(.*?)\s*<->\s*(.*)',l): out.append(J('SWAP',place(m[1],no),place(m[2],no)))
                    elif (m:=re.fullmatch(rf'({W})\s*(?:\((.*)\))?',l)) and m[1] in heads:
                        g=m[1]; a,n=handed(g,m[2] or '',no); own=L.own.get(g)
                        if g in L.names and not own: out.append(L.names[g])
                        else: out.append(J('CALL',J('NUM',L.names[g]) if g in L.names else J('CELL',slots[g]),a,own[1] if own else 256))
                    elif m:=gives(l):
                        t,o=place(m[1],no),m[2]; v=val(m[3],no); out.append(J({'+=':'INC','-=':'DEC','^=':'MIX'}[o],t,v) if o in('+=','-=','^=') else J('SET',t,v if o=='=' else J({'*=':'MUL','//=':'DIV','%=':'MOD','>>=':'SHR','<<=':'SHL','&=':'AND','|=':'OR'}[o],t,v)))
                    else: raise Wrong(f'line {no}: I do not know what this does: {l}')
                except Wrong as w: raise w if str(w).startswith('line ') else Wrong(f'line {no}: {w}') from None
            if i<len(ls) and ls[i][1]>ind: raise Wrong(f'line {ls[i][0]}: it stands too far in')
            def tie(v): return v[0] if len(v)==1 else J('THEN',tie(v[:len(v)//2]),tie(v[len(v)//2:]))       # halved, so that a long piece does not lie deep
            return tie(out),i
        n,i=block(0,ls[0][1])
        if i<len(ls): raise Wrong(f'line {ls[i][0]}: it stands too far out')
        L.names[h]=n
        if top[0]: L.own[h]=(args,top[0])
        if h in slots: L.m[slots[h]]=n
    L.main='live' if 'live' in L.names else order[-1]; return L
# ---------------------------------------------------------------- pieces -> text
def show(L,n,indent=1):
    own={v:k for k,v in L.names.items() if v!=n}; cells={a+i:(k if c is None else f'{k}[{i}]') for k,(a,c) in L.where.items() for i in range(c or 1)}; rows={(a,c):k for k,(a,c) in L.where.items()}; slot={v:k for k,v in L.slot.items()}; SIGN=dict(ADD='+',SUB='-',MUL='*',DIV='//',MOD='%',SHL='<<',SHR='>>',AND='&',OR='|',XOR='^',LT='<',LE='<=',EQ='==',NE='!=')
    def v(n):
        p=L.p[n]; o=NAME[p.op]
        if o=='NUM': return own.get(p.a,str(C.c_int32(p.a).value)) if NAME.get(L.p[p.a].op if p.a<L.shelf.n else -1) in DOES and p.a in own and False else str(C.c_int32(p.a).value)
        if o=='TICKS': return 'ticks'
        if o=='CELL': return slot.get(p.a) or cells.get(p.a,f'cell{p.a}')
        if o=='LOC': return f'own{p.a}'
        if o=='AT': return f'{rows.get((p.a,p.c),f"cells{p.a}")}[{v(p.b)}]'
        if o=='LAT': return f'own{p.a}[{v(p.b)}]'
        if o=='REF': return f'there({v(p.a)})[{v(p.b)}]'
        if o=='ADR': return f'at({v(p.a)})'
        if o in('MIN','MAX'): return f'{o.lower()}({v(p.a)}, {v(p.b)})'
        return f'({v(p.a)} {SIGN[o]} {v(p.b)})'
    def R(n): p=L.p[n]; o=NAME[p.op]; return rows.get((p.a,p.c),rows.get((p.a,None)) if p.c==1 else None) or f'cells{p.a}[0:{p.c}]' if o=='ARR' else f'own{p.a}[0:{p.c}]' if o=='LARR' else f'there({v(p.a)})[0:{p.c}]'
    out=[]
    def d(n,t):
        p=L.p[n]; o=NAME[p.op]; w=lambda s: out.append('    '*t+s)
        if n in own and own[n] not in L.own: return w(own[n])
        if o=='THEN': d(p.a,t); d(p.b,t)
        elif o in('INC','DEC','MIX','SET'): w(f'{v(p.a)} {dict(INC="+=",DEC="-=",MIX="^=",SET="=")[o]} {v(p.b)}')
        elif o=='SWAP': w(f'{v(p.a)} <-> {v(p.b)}')
        elif o=='AGAIN': w(f'while {v(p.a)}:'); d(p.b,t+1)
        elif o=='IF':
            w(f'if {v(p.a)}:'); d(p.b,t+1)
            if NAME[L.p[p.c].op]!='NOP': w('else:'); d(p.c,t+1)
        elif o=='TRY': b=L.p[p.c] if p.c!=NONE else None; w('try'+(f' {v(b.a)} ticks' if b and v(b.a)!='0' else '')+(f' within {R(b.b)}' if b and b.b!=NONE else '')+':'); d(p.a,t+1); w(f'keep if {v(p.b)}')
        elif o=='HEAR': w(f'hear {v(p.a)} from {v(p.b)}')
        elif o=='SAY': w(f'say {v(p.a)} to {v(p.b)}')
        elif o=='NOP': w('rest')
        elif o=='DO': w(f'do {v(p.a)}')
        elif o=='CALL':
            a=[]; q=p.b
            while q!=NONE: a.append(v(L.p[q].a)); q=L.p[q].b
            f=L.p[p.a]; g=(own.get(f.a) or ({x:k for k,x in L.names.items()}.get(f.a))) if NAME[f.op]=='NUM' else slot.get(f.a) if NAME[f.op]=='CELL' else None
            if g: a=[x[3:-1] if r[1] and x.startswith('at(') else x for x,r in zip(a,L.own[g][0])] if g in L.own else a; w(f'{g}({", ".join(a)})')
            else: w(f'do {v(p.a)}'+(' with '+', '.join(a) if a else ''))
        elif o=='LOOK': w(f'look {v(p.a)} at {v(p.b)} part {v(p.c)}')
        elif o=='MAKE': w(f'make {v(p.a)} of {R(p.b)}')
        elif o=='FLOW': w(f"flow {R(p.a)} += {R(p.b)}{chr(39) if p.k&32 else ''} * {R(p.c)} >> {p.k&31}")
        else: w(f'grow {R(p.a)} += {R(p.b)} * {R(p.c)} >> {p.k&31}')
    d(n,indent); return '\n'.join(out)
def main(a):
    if len(a)<2 or a[0] not in('run','back','new','show','cells'): print(__doc__); return 2
    what,f=a[:2]; kept=f+'.life'; text=open(f,encoding='utf8').read()
    if what=='new':
        if os.path.exists(kept): os.replace(kept,kept+'.old')
        print('a new life begins with the next run'); return 0
    L=Life.wake(kept) if os.path.exists(kept) else read(text)
    if L.text!=text: print(f'The text has changed since this life was born; the life goes on as it was. To begin again from the text: new {f}')
    if what=='run':
        t=int(a[a.index('--ticks')+1]) if '--ticks' in a else None; L.mouth=lambda port,v: print(f'says to {port}: {v}',flush=True)
        def ear(port):
            l=sys.stdin.readline()
            try: return int(l)
            except ValueError: return 0
        L.ears=ear
        if '--hard' in a: L.harden()
        if not L.r.top and not L.r.owe: L.start(L.main)
        more=True; last=time.time()
        try:
            while more and t!=0:
                s=min(t,1<<24) if t is not None else 1<<24; more=L.go(s); t=None if t is None else t-s
                if time.time()-last>10: L.save(kept); last=time.time()
        except KeyboardInterrupt: pass
        L.save(kept); print('still going, kept' if more else 'done',f'| {L.r.ticks} ticks')
    elif what=='back': ok=L.undo(); print('came back' if ok else 'cannot: nothing stands to be undone, or something was said or heard since, or it is too long ago; nothing was touched'); L.save(kept); return 0 if ok else 1
    elif what=='cells': [print(k,'=',L[k]) for k in L.where]
    else:
        for k in (a[2:] or L.names): print(f'to {k}:\n{show(L,L.names[k])}\n')
    return 0
if __name__=='__main__':
    try: sys.exit(main(sys.argv[1:]))
    except (Wrong,OSError) as w: print(w); sys.exit(1)
