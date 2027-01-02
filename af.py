"""Alphaframer for people: text is only a way of looking.  The life itself is pieces and cells (core/alphaframer.c).
  python af.py run FILE.af [--ticks N] [--hard]   live.  The life is kept in FILE.af.life, also every ten seconds; `run` goes on from there, or does `live` once more
  python af.py back FILE.af                       undo the last run, or what is half done; again for the one before
  python af.py new FILE.af                        put the kept life aside (FILE.af.life.old) and begin a new one
  python af.py show FILE.af [PIECE]               the pieces of the kept life, or of the text, written as text again
  python af.py cells FILE.af                      what the cells hold
  python af.py relive FILE.af [--json]            live the remembered past again with the text as it is NOW: where would it have gone another way?  (needs run --remember)
  python af.py check FILE.af [--json]             does it read well?      python af.py test FILE.af [--json]   live every piece whose name begins with test
  python af.py make FILE.af [-o PROGRAM] [--phone] [--cc 'COMPILER AND ITS WORDS'] [--allow DOORS]    one program that needs nothing beside it: the life, its machine code and the runner (core/run.c)
  python af.py phone [-o afrun]                   the runner alone, for Android (--phone above: one program for it)
  run also takes  --allow READ,WRITE,LIST,FETCH,SERVE,REPLY,SCREEN,TOUCH,POST,MAIL  (shut otherwise)   --in FOLDER (for files)   --hosts A,B (for FETCH)   --port N   --every SECONDS (keep the life)   --remember   --go-on   --watch (say when a row is written on outside itself)   --mail FOLDER --name ME
"""
import ast,json,keyword,ctypes as C,hashlib,os,re,subprocess,struct,sys,tempfile,time,zlib
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import doors
u32,i32,u8,u16,u64=C.c_uint32,C.c_int32,C.c_uint8,C.c_uint16,C.c_uint64; NONE=0xffffffff
VALS='NUM CELL AT LOC LAT REF ADR TICKS ADD SUB MUL DIV MOD SHL SHR AND OR XOR MIN MAX LT LE EQ NE ARR LARR RREF ARG BOUND'.split(); DOES='INC DEC MIX SET SWAP THEN AGAIN IF TRY HEAR SAY FLOW GROW NOP LOOK MAKE DO CALL ASK'.split(); OPS={n:i for i,n in enumerate(VALS)}|{n:32+i for i,n in enumerate(DOES)}; NAME={v:k for k,v in OPS.items()}
class Wrong(Exception): pass
class Piece(C.Structure): _fields_=[('op',u8),('k',u8),('w',u16),('a',u32),('b',u32),('c',u32),('sum',u32)]
class Shelf(C.Structure): _fields_=[('p',C.POINTER(Piece)),('n',u32),('cap',u32),('tab',C.POINTER(u32)),('mask',u32),('cells',u32),('born',u32),('holes',u32),('hole',u32),('probe',u32),('shy',u32),('fresh',u32),('melts',u32)]
class Frame(C.Structure): _fields_=[('mark',u64),('node',u32),('k',u32),('back',u8),('ph',u8),('run',u8),('pad',u8),('pad2',u32)]
assert C.sizeof(Frame)==24 and C.sizeof(Piece)==20
HEAR=C.CFUNCTYPE(i32,C.c_void_p,i32); SAY=C.CFUNCTYPE(None,C.c_void_p,i32,i32); ASK=C.CFUNCTYPE(i32,C.c_void_p,i32,C.POINTER(i32),u32,C.POINTER(i32),u32); BIG='tr low said begun floor dead ticks owe'.split(); SMALL='cells stcap trmask top last base size trial wlo wlen slips going'.split()
class Run(C.Structure): _fields_=[('m',C.POINTER(i32)),('st',C.POINTER(Frame)),('trail',C.POINTER(i32)),('hard',C.c_void_p),('hear',HEAR),('say',SAY),('who',C.c_void_p),('ask',ASK)]+[(n,u64) for n in BIG]+[(n,u32) for n in SMALL]+[('from_',u64)]
class Native(C.Structure): _fields_=[('code',C.c_void_p),('cap',C.c_size_t),('at',C.c_size_t),('keep',C.c_size_t),('hard',C.c_void_p),('state',C.c_void_p),('want',C.c_void_p),('t',C.c_void_p),('w',C.c_void_p)]+[(n,u32) for n in('fresh','melts','waits','made','off')]+[('nests',C.c_void_p)]
WINLIBS=['-lws2_32','-lwinhttp','-lgdi32','-luser32','-lwinmm']; CC=['clang' if os.name=='nt' else 'cc']; EXT='.dll' if os.name=='nt' else '.so'
def build(src,out,*more): 
    r=subprocess.run(CC+['-O3','-march=native','-shared']+([] if os.name=='nt' else ['-fPIC','-pthread'])+[src,*more,'-o',out],capture_output=True,text=True)
    if r.returncode: raise Wrong('the C compiler refused:\n'+r.stderr[:2000])
_core=None; FAST=not os.environ.get('AF_SLOW')
def core():
    global _core
    if _core: return _core
    src=os.path.join(HERE,'core','alphaframer.c'); out=os.path.join(HERE,'core','alphaframer'+EXT)
    more=os.path.join(HERE,'core','native.c')
    if not os.path.exists(out) or os.path.getmtime(out)<max(os.path.getmtime(x) for x in(src,src[:-1]+'h',more,more[:-1]+'h',os.path.join(HERE,'core','hands.c'),os.path.join(HERE,'core','card.c'))):      # made aside, then put in its place: several may begin at the same moment
        new=f'{out[:-len(EXT)]}.{os.getpid()}{EXT}'; build(src,new,more)
        try: os.replace(new,out)
        except OSError:       # another was quicker, and already lives by it
            if os.path.getmtime(out)<os.path.getmtime(src): out=new
            else: os.remove(new)
    L=_core=C.CDLL(out); S,R,P,U=C.POINTER(Shelf),C.POINTER(Run),C.POINTER(Piece),C.POINTER(u32)
    for f,a,r in [('init',[S,P,u32,U,u32,u32],C.c_int),('join',[S,C.c_int,C.c_int,u32,u32,u32],u32),('load',[S,u32],u32),('born',[R,C.POINTER(i32),u32,u32,C.POINTER(Frame),u32,C.POINTER(i32),u32],C.c_int),('sound',[R,S],C.c_int),('start',[R,S,u32],C.c_int),('undo',[R,S],C.c_int),('go',[R,S,C.c_int64],C.c_int),('melt',[R,S],u32),('native',[C.POINTER(Native),R,S,C.c_int],C.c_int),('cost',[u32,u32,u32],u64),('hands',[C.c_int],C.c_int),('cards',[C.c_int],C.c_int),('native_end',[C.POINTER(Native),u32],None)]: g=getattr(L,'af_'+f); g.argtypes=a; g.restype=r
    return L
class Life:
    """cells, shelf and run together: the whole of a being written in this language"""
    def __init__(s,named,spare=65536,cap=1<<16,stack=1<<16,trail=1<<20):
        if trail<1024 or trail&(trail-1): raise Wrong(f'a trail must hold 1024, 2048, 4096 ... words, not {trail}')
        if not(0<cap<1<<28 and 0<stack<1<<20 and 0<named<1<<30 and 0<=spare<1<<30): raise Wrong('such a life cannot be')
        s.L=core(); s.cells,s.named,s.cap,s.stack,s.ntrail=named+spare,named,cap,stack,trail; t=1
        while t<=cap*2: t*=2
        s.p=(Piece*cap)(); s.tab=(u32*t)(); s.m=(i32*s.cells)(); s.st=(Frame*stack)(); s.trail=(i32*trail)(); s.shelf=Shelf(); s.r=Run()
        if not s.L.af_init(s.shelf,s.p,cap,s.tab,t,named) or not s.L.af_born(s.r,s.m,s.cells,named,s.st,stack,s.trail,trail): raise Wrong('such a life cannot be')
        s.nat=Native(); s.fast=FAST; s.ears=lambda port:0; s.said=[]; s.mouth=lambda port,v:s.said.append((port,v)); s._h,s._s=HEAR(lambda w,p:s.ears(p)),SAY(lambda w,p,v:s.mouth(p,v)); s.r.hear,s.r.say=s._h,s._s; s.doors=doors.Doors(); s._a=ASK(lambda w,d,q,nq,a,na:s.doors.ask(d,q[:nq] if nq else [],a,na)); s.r.ask=s._a; s.names,s.where,s.own,s.slot={}, {}, {}, {}; s.main=None; s.first=NONE; s.text=''; s.hopes=[]
    def join(s,op,a=0,b=0,c=0,k=0):
        n=s.L.af_join(s.shelf,OPS[op],k,a&NONE,b&NONE,c&NONE)
        if n==NONE: raise Wrong('the shelf of pieces is full' if s.shelf.n>=s.cap and s.shelf.holes==0 else f'these cannot be joined: {op}'+(' (the rows do not fit one another, or lie over one another)' if op in('FLOW','GROW') else ' (too big)'))
        return n
    def melt(s): return s.L.af_melt(s.r,s.shelf)      # lets go of pieces nothing can reach any more; what went before cannot be undone then
    def start(s,name):
        if s.shelf.n+20>s.cap and s.shelf.holes<20 and not s.r.top: s.melt()
        n=s.names[name] if isinstance(name,str) else name; own=s.own.get(name)
        if own and own[0]: raise Wrong(f'{name} wants to be handed something; only another piece can do it')
        if own and own[1]: n=s.join('CALL',s.join('NUM',n),NONE,own[1])
        if not s.L.af_start(s.r,s.shelf,n): raise Wrong('something is still going' if s.r.top or s.r.owe else 'it lies too deep')
    def __del__(s):
        if getattr(s,'nat',None) is not None and s.nat.code: s.r.hard=None; s.L.af_native_end(s.nat,s.cap)
    def go(s,ticks=1<<60):      # as machine code wherever it can be, which changes nothing but the time it takes
        n=1<<20
        while s.fast:
            s.L.af_native(s.nat,s.r,s.shelf,0)
            if not s.L.af_go(s.r,s.shelf,min(ticks,n)): return False
            ticks-=n; n=min(n*2,1<<24)
            if ticks<=0: return True
        return bool(s.L.af_go(s.r,s.shelf,ticks))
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
        r=s.r; about=repr((s.names,s.where,s.own,s.slot,s.main,s.text,s.hopes)).encode(); plain=''.join((f'line {n}: '+('' if 'outside its row' in t else 'expected, and it is not so: ')+t).replace('\n',' ').replace('\0',' ')+'\n' for n,t in s.hopes).encode(); nt=min(r.tr,s.ntrail); body=struct.pack('<9Q',s.named,s.cells-s.named,s.cap,s.stack,s.ntrail,s.shelf.n|s.shelf.born<<32,len(about),s.first,len(plain))+struct.pack('<8Q12I',*(getattr(r,n) for n in BIG+SMALL))+about+plain+C.string_at(s.p,20*s.shelf.n)+C.string_at(s.m,4*s.cells)+C.string_at(s.st,24*r.top)+C.string_at(s.trail,4*nt)
        with open(path+'.new','wb') as f: f.write(b'AFLIFE05'+struct.pack('<I',zlib.crc32(body))+body); f.flush(); os.fsync(f.fileno())
        if os.path.exists(path): os.replace(path,path+'.before')
        os.replace(path+'.new',path)
        if os.name!='nt':       # the new name itself has to reach the disk
            d=os.open(os.path.dirname(os.path.abspath(path)),os.O_RDONLY)
            try: os.fsync(d)
            finally: os.close(d)
    @staticmethod
    def rise(path):         # the life that was kept; if it is torn or missing, the one kept before it
        for p in (path,path+'.before'):
            try:
                L=Life.wake(p)
                if p!=path: print(f'{path} is '+('torn' if os.path.exists(path) else 'not there')+f'; the one kept before it ({p}) goes on.  For a new life: python af.py new FILE',file=sys.stderr)
                return L
            except (Wrong,OSError,ValueError,SyntaxError,struct.error) as w: bad=w
        raise Wrong(f'neither {path} nor the one kept before it can be woken: {bad}')
    @staticmethod
    def wake(path):
        d=open(path,'rb').read()
        if d[:8]!=b'AFLIFE05': raise Wrong(f'{path} is not a life of this version')
        if len(d)<196 or zlib.crc32(d[12:])!=struct.unpack('<I',d[8:12])[0]: raise Wrong(f'{path} is torn')
        named,spare,cap,st,nt,n,la,first,lp=struct.unpack_from('<9Q',d,12); born,n=n>>32,n&NONE; v=struct.unpack_from('<8Q12I',d,84); o=84+112; R=dict(zip(BIG+SMALL,v))
        if n>cap or R['top']>st or o+la+lp+20*n+4*(named+spare)+24*R['top']+4*min(R['tr'],nt)!=len(d): raise Wrong(f'{path} does not hold together')
        s=Life(named,spare,cap,st,nt); s.names,s.where,s.own,s.slot,s.main,s.text,s.hopes=ast.literal_eval(d[o:o+la].decode()); o+=la+lp; s.first=first
        for x,size in ((s.p,20*n),(s.m,4*s.cells),(s.st,24*R['top']),(s.trail,4*min(R['tr'],nt))): C.memmove(x,d[o:o+size],size); o+=size
        if s.L.af_load(s.shelf,n)!=n: raise Wrong(f'{path}: a piece is torn')
        s.shelf.born=min(born,n)
        for k,x in R.items():
            if k not in('cells','stcap','trmask'): setattr(s.r,k,x)
        if not s.L.af_sound(s.r,s.shelf): raise Wrong(f'{path}: this life would go astray')
        return s
    def harden(s,*names):
        import hard; s.fast=False; return hard.harden(s,names or list(s.names))
# ---------------------------------------------------------------- text -> pieces
BIN={ast.Add:'ADD',ast.Sub:'SUB',ast.Mult:'MUL',ast.FloorDiv:'DIV',ast.Mod:'MOD',ast.RShift:'SHR',ast.LShift:'SHL',ast.BitAnd:'AND',ast.BitOr:'OR',ast.BitXor:'XOR'}; CMP={ast.Lt:'LT',ast.LtE:'LE',ast.Eq:'EQ',ast.NotEq:'NE',ast.Gt:'LT',ast.GtE:'LE'}; W=r'[^\W\d]\w*'
KEPT={'cell','to','let','while','if','else','try','keep','rest','hear','say','do','look','make','flow','grow','ticks','min','max','abs','at','and','or','not','with','in','each','expect','imagine','bring','give','leave','ask','elif','len'}; NUMS=doors.DOORS
def gives(l):
    """PLACE OP VALUE, where OP stands outside all brackets"""
    d=0
    for i,c in enumerate(l):
        d+=(c in '([')-(c in ')]')
        if d==0 and (m:=re.match(r'(//=|>>=|<<=|[-+^*%&|]=|=(?!=))',l[i:])) and i and l[i-1] not in '<>!=': return None,l[:i],m[1],l[i+len(m[1]):]
def times(l):
    """the first * outside all brackets, marked"""
    d=0
    for i,c in enumerate(l):
        d+=(c in '([')-(c in ')]')
        if c=='*' and not d: return l[:i]+'\x01'+l[i+1:]
    return l
def gather(text,near=HERE,name='',seen=None,words=None):
    """the lines of a text and of all it uses, each once; what stands in quotes is put aside"""
    seen=set() if seen is None else seen; words={} if words is None else words; out=[]; whole=[text]
    for no,l in enumerate(text.split('\n'),1):
        no=f'{no} of {name}' if name else no; i=0; t=''
        while i<len(l):
            c=l[i]
            if c=='#': break
            if c=='"' or (c=="'" and not(t and (t[-1].isalnum() or t[-1] in '_]'))):      # W' is a net the other way round, not a quote
                v=''; i+=1
                while i<len(l) and l[i]!=c:
                    if l[i]=='\\' and i+1<len(l):
                        i+=1
                        if l[i] not in 'nt\\"\'': raise Wrong(f'line {no}: after \\ comes n, t, \\ or a quote')
                        v+=dict(n='\n',t='\t').get(l[i],l[i])
                    else: v+=l[i]
                    i+=1
                if i>=len(l): raise Wrong(f'line {no}: the quote is never closed')
                t+=words.setdefault(v,f'_s{len(words)}_')
            else: t+=c
            i+=1
        t=t.rstrip()
        if '\t' in t: raise Wrong(f'line {no}: a tab; use spaces')
        if not t.strip(): continue
        ind=len(t)-len(t.lstrip()); t=t.strip()
        if ind==0 and t.startswith('use '):
            m=re.fullmatch(r'use\s+(_s\d+_)',t); f=next((v for v,k in words.items() if m and k==m[1]),None)
            if f is None: raise Wrong(f'line {no}: it is written use "NAME"')
            for d in ((near,) if '/' in f else (os.path.join(HERE,'lib'),near)):
                p=os.path.realpath(os.path.join(d,f if f.endswith('.af') else f+'.af'))
                if os.path.exists(p): break
            else: raise Wrong(f'line {no}: there is no {f}.af in the library nor here ("./{f}" means only here)')
            if p not in seen:
                seen.add(p); a,b,_=gather(open(p,encoding='utf8').read(),os.path.dirname(p),os.path.basename(p),seen,words); out+=a; whole+=b
        else: out.append((no,ind,t))
    return out,whole,words
def read(text,near=HERE,watch=False,_wants=None,**kw):
    errs=[]; raw_=text
    lines,whole,words=gather(text,near); text='\n'.join(whole); said={k:v for v,k in words.items()}; where={}; decl=[]; at=0; heads={}; fixed_names={}; fine=set()
    def fold(t,no):
        def f(x):
            if isinstance(x,ast.Constant) and type(x.value) is int: return x.value
            if isinstance(x,ast.Name) and x.id in fixed_names: return fixed_names[x.id]
            if isinstance(x,ast.Name) and len(said.get(x.id,''))==1: return ord(said[x.id])
            if isinstance(x,ast.UnaryOp) and isinstance(x.op,ast.USub): return -f(x.operand)
            if isinstance(x,ast.BinOp) and type(x.op) in BIN and not isinstance(x.op,(ast.LShift,)):
                a,b=f(x.left),f(x.right); k=BIN[type(x.op)]
                if b==0 and k in('DIV','MOD'): return 0
                return dict(ADD=a+b,SUB=a-b,MUL=a*b,DIV=a//b if b else 0,MOD=a%b if b else 0,SHR=a>>(b&31),AND=a&b,OR=a|b,XOR=a^b)[k]
            raise Wrong(f'line {no}: this must be a number known beforehand')
        try: v=f(ast.parse(t.strip(),mode='eval').body)
        except (SyntaxError,ValueError): raise Wrong(f'line {no}: I cannot read `{t}`') from None
        if not -2**31<=v<2**32: raise Wrong(f'line {no}: {v} does not fit into a cell')
        return v
    def new(name,no,among=None):      # what is a piece's own goes before what everyone has; so a library never trips over the names of its user
        if name in KEPT or keyword.iskeyword(name) or name in OPS or name in NUMS or re.fullmatch(r'_s\d+_',name): raise Wrong(f'line {no}: the word `{name}` already means something')
        if name in among if among is not None else name in where or name in heads or name in fixed_names: raise Wrong(f'line {no}: there is already a `{name}`')
    for no,ind,l in lines:
        if ind: continue
        if m:=re.fullmatch(rf'name\s+({W})\s*=\s*(.+)',l): new(m[1],no); fixed_names[m[1]]=fold(m[2],no)
        elif l.startswith('cell '):
            m=re.fullmatch(rf'cell\s+({W})(?:\[([^\]]+)\])?(\s+fine)?(?:\s*=\s*(.+))?',l)
            if not m: raise Wrong(f'line {no}: a cell is written `cell NAME`, `cell NAME[HOW MANY]`, and `= numbers` after it if it is not born 0; `fine` before that if `grow` is to lose nothing')
            m=[m[0],m[1],m[2],m[4],m[3]]
            new(m[1],no); n=fold(m[2],no) if m[2] else None
            if n is not None and not 0<n<1<<30: raise Wrong(f'line {no}: a row of no cells')
            if (m[3] or '') in said:
                v=[len(said[m[3]])]+[ord(c) for c in said[m[3]]]; n=n or len(v)
                if len(v)>n: raise Wrong(f'line {no}: this text needs {len(v)} cells')
                v+=[0]*(n-len(v))
            else:
                try: v=[int(x,0) if x not in fixed_names else fixed_names[x] for x in m[3].split()] if m[3] else []
                except ValueError: raise Wrong(f'line {no}: only whole numbers, with spaces between them, or a text in quotes')
            if len(v)>1 and len(v)!=(n or 1): raise Wrong(f'line {no}: {len(v)} numbers for {n or 1} cells')
            if any(not -2**31<=x<2**31 for x in v): raise Wrong(f'line {no}: a cell holds -2147483648 to 2147483647')
            where[m[1]]=(at,n); decl.append((at,n or 1,v)); at+=n or 1
            if m[4]: fine.add(m[1]); at+=n or 1
        else:
            m=re.fullmatch(rf'to\s+({W})\s*(?:\((.*)\))?\s*:',l)
            if not m: raise Wrong(f'line {no}: at the edge stands only `cell ...`, `name ... = ...`, `use "..."` or `to NAME:`')
            new(m[1],no); args=[]
            for a in filter(None,map(str.strip,(m[2] or '').split(','))):
                q=re.fullmatch(rf'(&?)({W})(?:\[([^\]]*)\])?(\s+fine)?',a)
                if not q or (q[3] is not None and not q[1]): raise Wrong(f'line {no}: what is handed over is written NAME for a number, &NAME for a place, &NAME[HOW MANY] for a row, &NAME[] for a row of any length')
                if q[2] in [x[0] for x in args]: raise Wrong(f'line {no}: two called {q[2]}')
                if q[4] and (q[3] is None or not q[3].strip()): raise Wrong(f'line {no}: only a row of known length is handed over fine: &NAME[HOW MANY] fine')
                if q[4]: fine.add((m[1],q[2]))
                new(q[2],no,[x[0] for x in args]); args.append((q[2],bool(q[1]),None if q[3] is None else -1 if not q[3].strip() else fold(q[3],no)))
            if sum(1+(x[2]==-1) for x in args)>16: raise Wrong(f'line {no}: no more than 16 can be handed over (a row of any length counts twice)')
            heads[m[1]]=(no,args)
    if not heads: raise Wrong('nothing is done here: there is no `to NAME:`')
    slots={}; body_of={}; cur=None
    for no,ind,l in lines:
        if ind==0: cur=re.match(rf'to\s+({W})',l)[1] if l.startswith('to ') else None
        elif cur is None: raise Wrong(f'line {no}: it stands inside nothing')
        else: body_of.setdefault(cur,[]).append((no,ind,l))
    for no,ind,l in lines:
        for k in re.findall(r'_s\d+_',l) if ind else ():
            if k not in where: v=[len(said[k])]+[ord(c) for c in said[k]]; where[k]=(at,len(v)); decl.append((at,len(v),v)); at+=len(v)
    order=list(heads)
    for h in order:         # a piece that calls itself, or one further down, is reached through a hidden cell that holds its number
        if h not in body_of: raise Wrong(f'line {heads[h][0]}: {h} does nothing')
        for no,_,l in body_of[h]:
            for g in order[order.index(h):]:
                if g not in slots and re.search(rf'(?<!\w){re.escape(g)}(?!\w)',l): slots[g]=at; at+=1
    for h,(no,args) in heads.items():
        if any(l.startswith('give ') for _,_,l in body_of[h]): args.append(('_out',True,None))      # a piece that gives something has a place for it, which nobody has to name
        if sum(1+(x[2]==-1) for x in args)>16: raise Wrong(f'line {no}: no more than 16 can be handed over')
    wants=_wants or {}; short=[False]
    L=Life(max(at,1),**kw); L.where=where; L.text=text; L.slot=slots; J=L.join
    for a,n,v in decl:
        for i in range(n if v else 0): L.m[a+i]=v[i%len(v)]
    for h in order:
        args=heads[h][1]; loc={}; top=[0]
        for a_,ref_,n_ in args: loc[a_]=(top[0],n_,ref_); top[0]+=1+(n_==-1)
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
                if n and not whole: raise Wrong(f'line {no}: {name} is a row{f" of {n} cells" if n>0 else ""}; say which one, as {name}[0]')
                if ref: return J('REF',J('LOC',a),J('NUM',0),n or 1)
                return J('LOC' if ref is not None else 'CELL',a)
            if not n: raise Wrong(f'line {no}: {name} is one cell, not a row')
            if ref is False or ref is None:
                if isinstance(x.slice,ast.Constant) and type(x.slice.value) is int: 
                    if not 0<=x.slice.value<n: raise Wrong(f'line {no}: {name} has the cells 0 to {n-1}')
                    return J('CELL' if ref is None else 'LOC',a+x.slice.value)
                return J('AT' if ref is None else 'LAT',a,e(x.slice,no),n)
            return J('REF',J('LOC',a),e(x.slice,no),n) if n>0 else J('REF',J('LOC',a),J('MOD',e(x.slice,no),J('LOC',a+1)),1<<30)
        def e(x,no):
            if isinstance(x,ast.Constant) or (isinstance(x,ast.UnaryOp) and isinstance(x.op,ast.USub) and isinstance(x.operand,ast.Constant)): return J('NUM',fixed(x,no))
            if isinstance(x,ast.UnaryOp):
                if isinstance(x.op,ast.USub): return J('SUB',J('NUM',0),e(x.operand,no))
                if isinstance(x.op,ast.Not): return J('EQ',e(x.operand,no),J('NUM',0))
            if isinstance(x,ast.Name):
                if x.id=='ticks': return J('TICKS')
                if x.id in heads and x.id not in loc: return J('NUM',L.names[x.id]) if x.id in L.names else J('CELL',slots[x.id])
                if x.id in OPS or x.id in NUMS or (x.id in fixed_names and x.id not in loc): return J('NUM',(OPS if x.id in OPS else NUMS if x.id in NUMS else fixed_names)[x.id])
                if x.id in said:
                    if len(said[x.id])!=1: raise Wrong(f'line {no}: a text is a row, not a number; only a single letter stands for its number')
                    return J('NUM',ord(said[x.id]))
                return spot(x,no)
            if isinstance(x,ast.Subscript): return spot(x,no)
            if isinstance(x,ast.BinOp):
                if type(x.op) not in BIN: raise Wrong(f'line {no}: '+('there are only whole numbers here: use // ' if isinstance(x.op,ast.Div) else 'there is no such reckoning here'))
                return J(BIN[type(x.op)],e(x.left,no),e(x.right,no))
            if isinstance(x,ast.IfExp): a,b=e(x.body,no),e(x.orelse,no); return J('ADD',b,J('MUL',J('SUB',a,b),J('NE',e(x.test,no),J('NUM',0))))       # both are reckoned, one is taken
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
                if f=='len' and len(a)==1 and isinstance(a[0],ast.Name): return span(a[0],no)[1]
                if f=='at' and len(a)==1: return address(a[0],no)
                if f in heads: raise Wrong(f'line {no}: {f} is a doing, not a value; hand it a place to leave its answer in, or write PLACE = {f}(...) on a line of its own')
            if isinstance(x,ast.Slice): raise Wrong(f'line {no}: a part of a row, [FROM:HOW MANY], is no number; it stands only where a whole row is wanted')
            raise Wrong(f'line {no}: not a value: {ast.unparse(x)}')
        def address(x,no):
            if isinstance(x,ast.Name) and x.id in loc and loc[x.id][2]: return J('LOC',loc[x.id][0])
            if isinstance(x,ast.Name) and ((x.id in loc and loc[x.id][1]) or (x.id in where and where[x.id][1])): x=ast.Subscript(x,ast.Constant(0))
            return J('ADR',spot(x,no))
        def span(x,no):       # address and length of a row: NAME, or NAME[FROM:HOW MANY], which stays inside NAME
            if isinstance(x,ast.Subscript) and isinstance(x.slice,ast.Slice):
                if not x.slice.lower or not x.slice.upper or x.slice.step: raise Wrong(f'line {no}: a part of a row is NAME[FROM:HOW MANY]')
                a,n=span(x.value,no); z=J('NUM',0); f=J('MIN',J('MAX',e(x.slice.lower,no),z),n); return J('ADD',a,f),J('MIN',J('MAX',e(x.slice.upper,no),z),J('SUB',n,f))
            if isinstance(x,ast.Name) and (x.id in loc or x.id in where):
                n=(loc[x.id] if x.id in loc else where[x.id])[1]; return address(x,no),J('LOC',loc[x.id][0]+1) if n==-1 else J('NUM',n or 1)
            return J('ADR',spot(x,no)),J('NUM',1)
        def bare(t,no):
            try: return ast.parse(t.strip(),mode='eval').body
            except (SyntaxError,ValueError): raise Wrong(f'line {no}: I cannot read `{t.strip()}`') from None
        ahead=[[]]; flag=[None]; loops=[]
        def own():
            if top[0]>=256: raise Wrong('a piece may have 256 cells of its own, and here it would need more')
            top[0]+=1; return top[0]-1
        class Lift(ast.NodeTransformer):        # a piece used as a value is lived first, and its answer stands in a cell of its own
            def visit_Call(s,x):
                x=s.generic_visit(x); g=x.func.id if isinstance(x.func,ast.Name) else None
                if g not in heads or x.keywords: return x
                w=heads[g][1]
                if not w or not w[-1][1] or w[-1][2]: raise Wrong(f'line {s.no}: {g} gives no number')
                count(g,len(x.args),s.no)
                c=own(); k=f'_t{c}'; loc[k]=(c,None,False); ahead[0].append(call(g,x.args+[ast.Name(k)],s.no)); return ast.Name(k)
        def count(g,n,no):      # used as a value: its answer's place is not to be named
            k=len(heads[g][1])-1
            if n!=k: raise Wrong(f'line {no}: {g} wants {k} thing{"s"*(k!=1)} handed over, not {n}')
        def parse(t,no): z=Lift(); z.no=no; return z.visit(bare(t,no))
        def free(f):        # nothing has told us to leave
            f=sorted(f); n=J('LOC',f[0])
            for x in f[1:]: n=J('OR',n,J('LOC',x))
            return J('EQ',n,J('NUM',0))
        def parts(t):       # cut at the commas that stand outside all brackets
            o=['']; d=0
            for c in t: d+=(c in '([')-(c in ')]'); o=o+[''] if c==',' and not d else o[:-1]+[o[-1]+c]
            return [x.strip() for x in o]
        def many(x): return (loc.get(x.id) or where.get(x.id) or (0,0))[1] if isinstance(x,ast.Name) else 0
        def build(t,l,no,anew):     # a whole row: one number fills it, a row as long is copied; anything else is a text out of texts and numbers
            xs=parse('_('+l+')',no).args; n=many(ast.Name(t))
            if not xs: raise Wrong(f'line {no}: {t} out of what?')
            one=xs[0]; part=isinstance(one,ast.Subscript) and isinstance(one.slice,ast.Slice); m=many(one)
            if anew and len(xs)==1 and not part and (not m or (m==n>0 and one.id not in said)):
                c=own(); k=f'_t{c}'; loc[k]=(c,None,False); o=[]
                if m: w=ast.Subscript(one,ast.Name(k))
                else: q=own(); w=ast.Name(f'_t{q}'); loc[w.id]=(q,None,False); o=[J('SET',J('LOC',q),e(one,no))]
                i=J('LOC',c); return o+[J('SET',i,J('NUM',0)),J('AGAIN',J('LT',i,span(ast.Name(t),no)[1]),J('THEN',J('SET',spot(ast.Subscript(ast.Name(t),ast.Name(k)),no),e(w,no)),J('INC',i,J('NUM',1))))]
            for g in ('text_clear','text_add','text_add_number'):
                if g not in heads: raise Wrong(f'line {no}: to put texts together, write use "text" at the top')
            o=[]
            if anew and isinstance(xs[0],ast.Name) and xs[0].id==t: xs=xs[1:]
            elif anew: o.append(call('text_clear',t,no))
            if any(isinstance(y,ast.Name) and y.id==t for x in xs for y in ast.walk(x)): raise Wrong(f'line {no}: {t} can stand only first in what {t} is made of')
            for x in xs:
                b=x.value if isinstance(x,ast.Subscript) and isinstance(x.slice,ast.Slice) else x; n=(loc.get(b.id) or where.get(b.id) or (0,0))[1] if isinstance(b,ast.Name) else 0
                o.append(call('text_add' if n else 'text_add_number',[ast.Name(t),x],no))
            return o
        val=lambda t,no: e(parse(t,no),no); place=lambda t,no: spot(mine(parse(t,no),no),no)
        def mine(x,no):
            y=x.value if isinstance(x,ast.Subscript) else x
            if isinstance(y,ast.Name) and y.id in said: raise Wrong(f'line {no}: a text in quotes is not to be written on')
            return x
        def row(t,no):
            x=parse(t,no); b=x.value if isinstance(x,ast.Subscript) and isinstance(x.slice,ast.Slice) else x
            if isinstance(b,ast.Name) and (b.id in loc or b.id in where) and ((loc[b.id] if b.id in loc else where[b.id])[1]==-1 or (b is not x and not isinstance(x.slice.upper,ast.Constant))): a,n=span(x,no); return J('RREF',a,n,1,k=1)
            m=re.fullmatch(rf'({W})(?:\[(.+):\s*(\d+)\s*\])?',t.strip())
            if not m or not(m[1] in loc or m[1] in where): raise Wrong(f'line {no}: `{t.strip()}` is no row; a row is NAME, or NAME[FROM:HOW MANY]')
            name=m[1]; a,n=(loc[name][0],loc[name][1]) if name in loc else where[name]; ref=loc[name][2] if name in loc else None; n=n or 1
            if m[2]:
                k=int(m[3]); f=x.slice.lower
                if not ref and isinstance(f,ast.Constant) and type(f.value) is int:       # a part that always lies in the same place is a row like any other, and as fast
                    if not k or f.value+k>n: raise Wrong(f'line {no}: {name} has {n} cells')
                    return J('LARR' if ref is not None else 'ARR',a+f.value,0,k)
                b=J('ADD',J('LOC',a) if ref else J('ADR',J('LOC' if ref is not None else 'CELL',a)),val(m[2],no))
                if k>n or not k: raise Wrong(f'line {no}: {name} has {n} cells')
                return J('RREF',b,0,k)
            return J('RREF',J('LOC',a),0,n) if ref else J('LARR' if ref is not None else 'ARR',a,0,n)
        def isfine(name): return ((h,name) if name in loc else name) in fine
        def growing(t,no):      # the row GROW writes on, with its finer half if it has one
            n=row(t,no); name=re.match(W,t.strip())[0]
            if not isfine(name): return n
            p=L.p[n]
            if p.k: raise Wrong(f'line {no}: of a fine row, `grow` takes the whole, or NAME[FROM:HOW MANY] with a fixed number behind the colon')
            return J(NAME[p.op],p.a,(loc[name] if name in loc else where[name])[1] or 1,p.c)
        def bound(t,no):        # a try within a fine row may write on both its halves
            n=row(t,no); name=re.match(W,t.strip())[0]; p=L.p[n]
            if not isfine(name): return n
            if name!=t.strip(): raise Wrong(f'line {no}: a try stands within the whole of a fine row, or none of it')
            return J(NAME[p.op],p.a,0,2*p.c)
        def handed(g,t,no):
            a=(parse('_('+t+')',no).args if t.strip() else []) if isinstance(t,str) else t; want=heads[g][1] if g else [(None,False,None)]*len(a)
            if g and len(a)==len(want)-1 and want[-1][0]=='_out': c=own(); loc[f'_t{c}']=(c,None,False); a=a+[ast.Name(f'_t{c}')]      # what it gives is not wanted here
            if len(a)!=len(want): k=len(want)-(want[-1:]!=[] and want[-1][0]=='_out'); raise Wrong(f'line {no}: {g} wants {k} thing{"s"*(k!=1)} handed over, not {len(a)}')
            v=[y for x,w in zip(a,want) for y in (span(x,no) if w[2]==-1 else [address(x,no)] if w[1] else [e(x,no)])]; n=NONE
            for x,w in zip(a,want):
                if (g,w[0]) in fine and not(isinstance(x,ast.Name) and isfine(x.id)): raise Wrong(f'line {no}: {g} wants a fine row for {w[0]}')
                if w[1] and w[2] and w[2]>0:
                    nm=x.id if isinstance(x,ast.Name) else None; have=(loc[nm][1] if nm in loc else where.get(nm,(0,0))[1]) if nm else None
                    if nm and have!=w[2]: raise Wrong(f'line {no}: {g} wants a row of {w[2]} cells, {nm} has {"any number" if have==-1 else have or 1}')
            for y in v[::-1]: n=J('ARG',y,n)
            return n,len(v)
        ls=body_of[h]
        def hope(x,t,no):       # if it is not so: both sides, then which expectation it was
            L.hopes.append([str(no),re.sub(r'_s\d+_',lambda m: json.dumps(said[m[0]],ensure_ascii=False),t.strip())]); z=J('SAY',J('NUM',len(L.hopes)-1),J('NUM',doors.EXPECT))
            if isinstance(x,ast.Compare):
                for y in reversed([x.left]+x.comparators): z=J('THEN',J('SAY',e(y,no),J('NUM',doors.SIDE)),z)
            return J('IF',e(x,no),J('NOP'),z)
        def inside(t,no):       # watching: is what is written on inside its row?
            x=bare(t,no)
            if any(isinstance(y,ast.Call) for y in ast.walk(x)): return []
            if not watch or not isinstance(x,ast.Subscript) or not isinstance(x.value,ast.Name) or isinstance(x.slice,ast.Constant): return []
            _,n=span(x.value,no); k=e(x.slice,no); L.hopes.append([str(no),f'{t.strip()} is written on, outside its row']); z=J('THEN',J('SAY',k,J('NUM',doors.SIDE)),J('SAY',J('NUM',len(L.hopes)-1),J('NUM',doors.EXPECT)))
            return [J('IF',J('AND',J('LE',J('NUM',0),k),J('LT',k,n)),J('NOP'),z)]
        def wanted(g):
            if g not in wants: short[0]=True
            return wants.get(g,256)
        def call(g,t,no):
            a,n=handed(g,t,no); own=L.own.get(g)
            if g in L.names and not own: return L.names[g]
            return J('CALL',J('NUM',L.names[g]) if g in L.names else J('CELL',slots[g]),a,own[1] if own else wanted(g))
        def tie(v): return v[0] if len(v)==1 else J('THEN',tie(v[:len(v)//2]),tie(v[len(v)//2:]))       # halved, so that a long piece does not lie deep
        def block(i,ind,one=False):
            out=[]; total=set()
            while i<len(ls) and ls[i][1]==ind and not(one and out):
                no,_,l=ls[i]; i+=1; acc=set(); before=len(out); ahead[0]=mine_=[]
                def body(i): 
                    if i>=len(ls) or ls[i][1]<=ind: raise Wrong(f'line {no}: nothing stands inside')
                    b,i,f=block(i,ls[i][1]); acc.update(f); ahead[0]=mine_; return b,i
                def last(f):        # worked out when the inside is done, not before
                    ahead[0]=q=[]; v=f(); ahead[0]=mine_; return v,q
                def loop(c,i,first=(),step=()):
                    again=list(mine_) if not step else []; loops.append([None]); b,i=body(i); f=loops.pop()[0]; rest=again+list(step); go_on=c
                    if acc: go_on=J('AND',J('NE',c,J('NUM',0)),free(acc)); rest=[J('IF',free(acc),tie(rest),J('NOP'))] if rest else []
                    acc.discard(f); return list(first)+([J('SET',J('LOC',f),J('NUM',0))] if f is not None else [])+[J('AGAIN',go_on,tie([b]+rest))],i
                try:
                    if m:=re.fullmatch(r'while\s+(.*):',l): c=val(m[1],no); z,i=loop(c,i); out+=z
                    elif m:=re.fullmatch(r'if\s+(.*):',l):
                        c=val(m[1],no); b,i=body(i); z=J('NOP')
                        if i<len(ls) and ls[i][1]==ind and ls[i][2].startswith('elif '): ls[i]=(ls[i][0],ind,ls[i][2][2:]); z,i,f=block(i,ind,True); acc.update(f); ahead[0]=mine_
                        elif i<len(ls) and ls[i][1]==ind and ls[i][2]=='else:': no=ls[i][0]; i+=1; z,i=body(i)
                        out.append(J('IF',c,b,z))
                    elif m:=re.fullmatch(r'try(?:\s+(\S.*?)\s+ticks)?(?:\s+within\s+(.+))?:',l):
                        lim=J('BOUND',val(m[1] or '0',no),bound(m[2],no) if m[2] else NONE) if m[1] or m[2] else NONE; b,i=body(i)
                        if not(i<len(ls) and ls[i][1]==ind and ls[i][2].startswith('keep if ')): raise Wrong(f'line {no}: a try ends with `keep if ...`')
                        v,q=last(lambda: val(ls[i][2][8:],ls[i][0])); out.append(J('TRY',tie([b]+q),v,lim)); i+=1
                    elif m:=re.fullmatch(rf'each\s+({W})\s+(?:from\s+(.*)\s+)?below\s+(.*):',l):
                        if m[1] in loc:
                            if loc[m[1]][1] or loc[m[1]][2]: raise Wrong(f'line {no}: {m[1]} is taken')
                        else: new(m[1],no,loc); loc[m[1]]=(top[0],None,False); top[0]+=1
                        c=J('LOC',loc[m[1]][0]); a=val(m[2] or '0',no); w=J('LT',c,val(m[3],no)); z,i=loop(w,i,[J('SET',c,a)],[J('INC',c,J('NUM',1))]); out+=z
                    elif l=='leave':
                        if not loops: raise Wrong(f'line {no}: there is no loop to leave')
                        if loops[-1][0] is None: loops[-1][0]=own()
                        acc.add(loops[-1][0]); out.append(J('SET',J('LOC',loops[-1][0]),J('NUM',1)))
                    elif l=='give' or l.startswith('give '):
                        if l!='give': out.append(J('SET',place('_out',no),val(l[5:],no)))
                        if flag[0] is None: flag[0]=own()
                        acc.add(flag[0]); out.append(J('SET',J('LOC',flag[0]),J('NUM',1)))
                    elif m:=re.fullmatch(r'imagine(?:\s+(.*?)\s+ticks)?(?:\s+within\s+(.+))?:',l):
                        b,i=body(i); q=re.fullmatch(r'bring\s+(.*)\s+into\s+(.*)',ls[i][2]) if i<len(ls) and ls[i][1]==ind else None
                        if not q: raise Wrong(f'line {no}: an imagining ends with `bring VALUE into PLACE`')
                        i+=1; v,w=last(lambda: val(q[1],no)); out.append(J('TRY',tie([b]+w),v,J('BOUND',val(m[1] or '0',no),bound(m[2],no) if m[2] else NONE,place(q[2],no),k=1),k=1))
                    elif l.startswith('expect '): out.append(hope(parse(l[7:],no),l[7:],no))
                    elif m:=re.fullmatch(r'ask\s+(\S+|\(.*?\))(?:\s+with\s+(.+?))?(?:\s+into\s+(.+))?',l):
                        if not(m[2] or m[3]): raise Wrong(f'line {no}: it is written ask DOOR with ROW into ROW, or one of the two')
                        if m[3] and m[3].strip() in said: raise Wrong(f'line {no}: a text in quotes is not to be written on')
                        if m[3] and NAME[L.p[row(m[3],no)].op] in('ARR','LARR') and L.p[row(m[3],no)].c<2: raise Wrong(f'line {no}: an answer needs a row of two cells or more: how many came, then they')
                        out.append(J('ASK',row(m[2],no) if m[2] else NONE,val(m[1],no),row(m[3],no) if m[3] else NONE))
                    elif l=='rest': out.append(J('NOP'))
                    elif l.startswith('let ') and len(parts(l[4:]))>1:
                        for x in parts(l[4:]):
                            if not re.match(rf'({W})\s*(\[|=|$)',x): raise Wrong(f'line {no}: after a comma in `let` stands the next name; put a text of several things together on a line of its own')
                        ls[i:i]=[(no,ind,'let '+x) for x in parts(l[4:])]; continue
                    elif m:=re.fullmatch(rf'let\s+({W})(?:\[([^\]]+)\])?(?:\s*=\s*(.+))?',l):
                        new(m[1],no,loc); n=fold(m[2],no) if m[2] else None
                        if (n is not None and n<1) or top[0]+(n or 1)>256: raise Wrong(f'line {no}: a piece may have 256 cells of its own')
                        v=val(m[3] or '0',no) if not n else 0; some=(m[3] or '').split() if n and re.fullmatch(r'-?\w+(\s+-?\w+)+',m[3] or '') else []
                        if some and len(some)!=n: raise Wrong(f'line {no}: {len(some)} numbers for {n} cells')
                        a=top[0]; top[0]+=n or 1; loc[m[1]]=(a,n,False)
                        if n: 
                            for q in range(n): out.append(J('SET',J('LOC',a+q),J('NUM',fold(some[q],no) if some else 0)))
                            if m[3] and not some: out+=build(m[1],m[3],no,True)
                        else: out.append(J('SET',J('LOC',a),v))
                    elif (m:=re.fullmatch(r'hear\s+(.*)',l)) and ' from ' not in l: out.append(J('ASK',NONE,J('NUM',NUMS['TALK']),row(m[1],no)))
                    elif m:=re.fullmatch(r'hear\s+(.*)\s+from\s+(.*)',l): out.append(J('HEAR',place(m[1],no),val(m[2],no)))
                    elif m:=re.fullmatch(r'say\s+(.*)\s+to\s+(.*)',l): out.append(J('SAY',val(m[1],no),val(m[2],no)))
                    elif m:=re.fullmatch(r'say\s+(.*)',l):
                        for x in parse('_('+m[1]+')',no).args:
                            k=x.value if isinstance(x,ast.Subscript) and isinstance(x.slice,ast.Slice) else x; k=(loc.get(k.id) or where.get(k.id) or (0,0)) if isinstance(k,ast.Name) else (0,0)
                            if k[1]: 
                                out.append(J('ASK',row(ast.unparse(x),no),J('NUM',NUMS['TALK']),NONE))
                            else: out.append(J('SAY',e(x,no),J('NUM',doors.NUMBER)))
                        out.append(J('SAY',J('NUM',10),J('NUM',doors.LETTER)))
                    elif m:=re.fullmatch(r'do\s+(.*?)\s+with\s+(.*)',l): a,n=handed(None,m[2],no); out.append(J('CALL',val(m[1],no),a,256 if n<=16 else n))
                    elif m:=re.fullmatch(r'do\s+(.*)',l): out.append(J('DO',val(m[1],no)))
                    elif m:=re.fullmatch(r'look\s+(.*)\s+at\s+(.*)\s+part\s+(.*)',l): out.append(J('LOOK',place(m[1],no),val(m[2],no),val(m[3],no)))
                    elif m:=re.fullmatch(r'make\s+(.*)\s+of\s+(.*)',l): out.append(J('MAKE',place(m[1],no),row(m[2],no)))
                    elif m:=re.fullmatch(r"flow\s+(.+?)\s*\+=\s*(.+?)('?)\s*\x01\s*(.+?)\s*>>\s*(\w+)",times(l)):
                        sh=fold(m[5],no)
                        if not 0<=sh<=31: raise Wrong(f'line {no}: a shift is 0 to 31')
                        out.append(J('FLOW',row(m[1],no),row(m[2],no),row(m[4],no),k=sh+32*bool(m[3])))
                    elif m:=re.fullmatch(r'grow\s+(.+?)\s*\+=\s*(.+?)\s*\x01\s*(.+?)\s*>>\s*(\w+)(\s+by chance)?',times(l)):
                        sh=fold(m[4],no)
                        if not 0<=sh<=31: raise Wrong(f'line {no}: a shift is 0 to 31')
                        if m[5] and isfine(re.match(W,m[1])[0]): raise Wrong(f'line {no}: a fine row loses nothing; it needs no chance')
                        out.append(J('GROW',growing(m[1],no),row(m[2],no),row(m[3],no),k=sh+32*bool(m[5])))
                    elif m:=re.fullmatch(r'(.*?)\s*<->\s*(.*)',l): out.append(J('SWAP',place(m[1],no),place(m[2],no)))
                    elif (m:=re.fullmatch(rf'({W})\s*(?:\((.*)\))?',l)) and m[1] in heads:
                        out.append(call(m[1],m[2] or '',no))
                    elif (m:=gives(l)) and m[2]=='=' and (q:=re.fullmatch(rf'\s*({W})\s*\((.*)\)\s*',m[3])) and q[1] in heads and isinstance(bare(m[3],no),ast.Call):
                        if not heads[q[1]][1] or not heads[q[1]][1][-1][1]: raise Wrong(f'line {no}: {q[1]} has no place (&) last, so it gives no answer')
                        count(q[1],len(bare(m[3],no).args),no)
                        mine(parse(m[1],no),no); out.append(call(q[1],(q[2]+', ' if q[2].strip() else '')+m[1].strip(),no))
                    elif (m:=gives(l)) and m[2] in('=','+=') and re.fullmatch(W,m[1].strip()) and (loc.get(m[1].strip()) or where.get(m[1].strip()) or (0,0))[1]:
                        mine(bare(m[1],no),no); out+=build(m[1].strip(),m[3],no,m[2]=='=')
                    elif m:=gives(l):
                        out+=inside(m[1],no); t,o=place(m[1],no),m[2]; v=val(m[3],no); out.append(J({'+=':'INC','-=':'DEC','^=':'MIX'}[o],t,v) if o in('+=','-=','^=') else J('SET',t,v if o=='=' else J({'*=':'MUL','//=':'DIV','%=':'MOD','>>=':'SHR','<<=':'SHL','&=':'AND','|=':'OR'}[o],t,v)))
                    else: raise Wrong(f'line {no}: I do not know what this does: {l}')
                except Wrong as w:
                    errs.append(str(w) if str(w).startswith('line ') else f'line {no}: {w}')
                    if (q:=re.match(rf'let\s+({W})\s*(\[)?',l)) and q[1] not in loc: loc[q[1]]=(0,1 if q[2] else None,False)      # so that what follows is not blamed for it
                    while i<len(ls) and (ls[i][1]>ind or (ls[i][1]==ind and re.match(r'(else:|elif |keep if |bring )',ls[i][2]))): i+=1
                    out.append(J('NOP'))
                out[before:before]=mine_; total|=acc
                if acc and not one and i<len(ls) and ls[i][1]==ind: z,i,f=block(i,ind); total|=f; out.append(J('IF',free(acc),z,J('NOP'))); break
            if i<len(ls) and ls[i][1]>ind:
                errs.append(f'line {ls[i][0]}: it stands too far in')
                while i<len(ls) and ls[i][1]>ind: i+=1
            return tie(out or [J('NOP')]),i,total
        n,i,_=block(0,ls[0][1])
        if i<len(ls): raise Wrong(f'line {ls[i][0]}: it stands too far out')
        L.names[h]=n
        if top[0]: L.own[h]=(args,top[0])
        if h in slots: L.m[slots[h]]=n
    if errs: w=Wrong('\n'.join(dict.fromkeys(errs))); w.all=list(dict.fromkeys(errs)); raise w
    if short[0]: return read(raw_,near,watch,_wants={h:(L.own[h][1] if h in L.own else 0) for h in order},**kw)
    L.main='live' if 'live' in L.names else order[-1]; o=L.own.get(L.main)
    if not(o and o[0]): L.first=J('CALL',J('NUM',L.names[L.main]),NONE,o[1]) if o and o[1] else L.names[L.main]
    L.shelf.born=L.shelf.n; return L
# ---------------------------------------------------------------- pieces -> text
def show(L,n,indent=1):
    own={v:k for k,v in L.names.items() if v!=n}; cells={a+i:(k if c is None else f'{k}[{i}]') for k,(a,c) in L.where.items() for i in range(c or 1)}; rows={(a,c):k for k,(a,c) in L.where.items()}; rows|={(a,c):'"'+''.join({10:'\\n',9:'\\t',34:'\\"',92:'\\\\'}.get(x,chr(x)) for x in L.m[a+1:a+c])+'"' for k,(a,c) in L.where.items() if re.fullmatch(r'_s\d+_',k)}; slot={v:k for k,v in L.slot.items()}; SIGN=dict(ADD='+',SUB='-',MUL='*',DIV='//',MOD='%',SHL='<<',SHR='>>',AND='&',OR='|',XOR='^',LT='<',LE='<=',EQ='==',NE='!=')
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
    def R(n): p=L.p[n]; o=NAME[p.op]; return rows.get((p.a,p.c),rows.get((p.a,None)) if p.c==1 else None) or f'cells{p.a}[0:{p.c}]' if o=='ARR' else f'own{p.a}[0:{p.c}]' if o=='LARR' else f'there({v(p.a)})[0:{v(p.b) if p.k else p.c}]'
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
        elif o=='TRY': b=L.p[p.c] if p.c!=NONE else None; w(('imagine' if p.k else 'try')+(f' {v(b.a)} ticks' if b and v(b.a)!='0' else '')+(f' within {R(b.b)}' if b and b.b!=NONE else '')+':'); d(p.a,t+1); w(f'bring {v(p.b)} into {v(b.c)}' if p.k else f'keep if {v(p.b)}')
        elif o=='HEAR': w(f'hear {v(p.a)} from {v(p.b)}')
        elif o=='SAY': w(f'say {v(p.a)} to {v(p.b)}')
        elif o=='ASK': w(f'ask {v(p.b)}'+(f' with {R(p.a)}' if p.a!=NONE else '')+(f' into {R(p.c)}' if p.c!=NONE else ''))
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
        else: w(f'grow {R(p.a)} += {R(p.b)} * {R(p.c)} >> {p.k&31}{" by chance" if p.k&32 else ""}')
    d(n,indent); return '\n'.join(out)
class Past:
    """Everything a life was told, and everything it said, in order: one line each.  With it the same life can be lived again, or another in its place."""
    def __init__(s,path,L):
        s.f=open(path,'a',encoding='utf8'); s.L=L; d,ear,mouth=L.doors.ask,L.ears,L.mouth
        def ask(door,q,a,na): n=d(door,q,a,na); s.put('ask',door,list(q),n,[a[i] for i in range(na if n==-3 else max(n,0))]); return n
        def hear(port): v=ear(port); s.put('hear',port,v); return v
        def say(port,v): s.put('say',port,v); mouth(port,v)
        L.doors.ask,L.ears,L.mouth=ask,hear,say
    def put(s,*x): s.f.write(json.dumps([s.L.r.ticks,*x])+'\n'); s.f.flush()
def relive(L,path,out=print,most=10**9):
    """L, new born, lives through what was told to the life whose past this is.  Nothing reaches the world.  Gives back where it first asks or says something else, or None."""
    old=[json.loads(l) for l in open(path,encoding='utf8')]; at=[0]; part=[]
    def nxt(what,*mine):
        if part: return None
        if at[0]>=len(old): part.append((len(old),'the past ends here',None,[what,*mine])); return None
        x=old[at[0]]
        if x[1]!=what or x[2:2+len(mine)]!=list(mine): part.append((at[0],'here it goes another way',x[1:],[what,*mine])); return None
        at[0]+=1; return x
    def ask(door,q,a,na):
        x=nxt('ask',door,list(q))
        if x is None: return -1
        for i,v in enumerate(x[5][:na]): a[i]=v
        return min(x[4],na)
    def hear(port): x=nxt('hear',port); return x[3] if x else 0
    L.doors.ask=ask; L.ears=hear; L.mouth=lambda port,v: nxt('say',port,v); L.start(L.main); n=0
    while not part and n<most and L.go(1<<16): n+=1<<16
    if not part and at[0]<len(old): part.append((at[0],'it ends, and the other went on',old[at[0]][1:],None))
    return at[0],len(old),part[0] if part else None
def hopes(L,tell):
    """hears what an `expect` says when it is not so; gives back whether it was one"""
    side=[]; said={}
    def hear(port,v):
        if port==doors.SIDE: side.append(v); return True
        if port!=doors.EXPECT: return False
        no,t=L.hopes[v] if 0<=v<len(L.hopes) else ('0','?'); n,_,file=no.partition(' of '); said[v]=said.get(v,0)+1
        if said[v]>3: side.clear(); return True       # the same again and again: three times are enough
        tell(int(n),file,('expected, and it is not so: ' if 'outside its row' not in t else '')+t+(f'   (here: {", ".join(map(str,side))})' if side else '')); side.clear(); return True
    return hear
def given(a,word,many=False):
    if word not in a: return () if many else None
    i=a.index(word)
    if i+1>=len(a): raise Wrong(f'{word} what?')
    return tuple(x for x in a[i+1].split(',') if x) if many else a[i+1]
def main(a):
    if a[:1]==['phone']:
        import phone; out=given(a,'-o') or 'afrun'; phone.build([os.path.join(HERE,'core',x) for x in('alphaframer.c','native.c','run.c')],out); print(f'{out}: {os.path.getsize(out):,} bytes, for Android on 64-bit ARM'); return 0
    if len(a)<2 or a[0] not in('run','back','new','show','cells','check','test','relive','make'): print(__doc__); return 2
    what,f=a[:2]; kept=f+'.life'; raw=open(f,encoding='utf8').read(); near=os.path.dirname(os.path.abspath(f)); js='--json' in a
    if what=='new':
        if os.path.exists(kept): os.replace(kept,kept+'.old')
        for x in ('.before','.past'):
            if os.path.exists(kept+x): os.replace(kept+x,kept+x+'.old')
        print('a new life begins with the next run'); return 0
    if what in('check','test'):
        found=[]
        try: L=read(raw,near)
        except Wrong as w:
            L=None
            for t in getattr(w,'all',[str(w)]): m=re.match(r'line (\d+)(?: of (\S+))?: (.*)',t,re.S); found.append(dict(file=m[2] or os.path.basename(f),line=int(m[1]),what=m[3]) if m else dict(file=os.path.basename(f),line=0,what=t))
        tests=[k for k in L.names if k.startswith('test')] if L and what=='test' else []
        for k in tests:
            L=read(raw,near,watch=True); tell=hopes(L,lambda no,file,what,k=k: found.append(dict(file=file or os.path.basename(f),line=no,test=k,what=what))); L.mouth=lambda port,v,tell=tell: tell(port,v)
            L.start(k)
            if L.go(10**8): found.append(dict(file=os.path.basename(f),line=0,test=k,what='never ends (100,000,000 ticks)'))
            if L.r.slips: found.append(dict(file=os.path.basename(f),line=0,test=k,what=f'{L.r.slips} times something was left out (no such piece, or too many calls within calls)'))
        if js: print(json.dumps(dict(ok=not found,tests=len(tests),wrong=found),ensure_ascii=False))
        else:
            for x in found: print(f"{x['file']}:{x['line']}: {x['what']}"+(f" ({x['test']})" if 'test' in x else ''))
            if not found: print(f'well: {len(tests)} tests' if what=='test' else 'well')
        return 1 if found else 0
    if what=='make':
        import hard,shlex; L=read(raw,near); base=os.path.splitext(os.path.basename(f))[0]; ph='--phone' in a; out=given(a,'-o') or base; out+='.exe' if os.name=='nt' and '--cc' not in a and not ph and not out.lower().endswith('.exe') else ''; d=tempfile.mkdtemp(); allow=','.join(given(a,'--allow',True)); bad=set(given(a,'--allow',True))-set(doors.DOORS)
        if L.first==NONE: raise Wrong('live wants to be handed something; a program begins by itself')
        if bad: raise Wrong(f'there is no door {", ".join(sorted(bad))}')
        L.save(d+'/seed'); seed=open(d+'/seed','rb').read(); code,want=hard.harden(L,list(L.names),True); q=lambda t: '"'+''.join(c if 32<=ord(c)<127 and c not in '"\\?' else ''.join(f'\\{b:03o}' for b in c.encode()) for c in t)+'"'
        runs=[]; z=0        # a life is mostly empty rows: only what is not nothing is written down
        while z<len(seed):
            e=z
            while e<len(seed) and seed[e:e+64].strip(b'\0'): e+=64
            if e>z: runs.append((z,min(e,len(seed))))
            z=max(e,z)+64
        with open(d+'/made.c','w',encoding='utf8') as o:
            o.write('#define AF_MADE 1\n'+code+'\n#undef T\n#undef LAY\n#undef NOTE\n#include <stddef.h>\n'+f'const size_t af_seed_size={len(seed)}; unsigned char af_seed[{len(seed)}]; const char af_name[]={q(base+".life")},af_allow[]={q(allow)}; const uint32_t af_hard_born={L.shelf.born},af_hard_sum={zlib.crc32(C.string_at(L.p,20*L.shelf.born))}u;\n')
            o.write('static const unsigned char some[]={'+','.join(str(b) for x,y in runs for b in seed[x:y])+'};\nstatic const size_t part[][2]={'+','.join(f'{{{x},{y-x}}}' for x,y in runs)+'};\n')
            o.write('void af_unfold(void){ size_t k=0; for(size_t z=0;z<sizeof part/sizeof*part;z++) for(size_t j=0;j<part[z][1];j++) af_seed[part[z][0]+j]=some[k++]; }\nvoid af_hard_table(Hard*h,uint32_t cap){ (void)cap; '+' '.join(f'h[{n}]=h{n};' for n in want)+' }\n')
            o.write(open(os.path.join(HERE,'core','page.h'),encoding='utf8').read().replace('static const char af_page','const char af_page'))
        more=['-DAF_MADE=1','-I'+os.path.join(HERE,'core')]; files=[d+'/made.c',os.path.join(HERE,'core','native.c'),os.path.join(HERE,'core','run.c')]
        if ph:
            import phone; phone.build(files,out,more); print(f'{out}: {os.path.getsize(out):,} bytes, for Android; {len(want)} pieces as machine code; it keeps its life in {base}.life, where it is started'); return 0
        cc=shlex.split(given(a,'--cc')) if '--cc' in a else CC; r=subprocess.run(cc+['-O3','-w',*more,*files,'-o',out]+(WINLIBS if os.name=='nt' and '--cc' not in a else [] if '--cc' in a else ['-ldl','-pthread']),capture_output=True,text=True)
        if r.returncode: raise Wrong('the C compiler refused:\n'+r.stderr[:2000])
        print(f'{out}: {os.path.getsize(out):,} bytes; {len(want)} pieces as machine code; it keeps its life in {base}.life, where it is started'); return 0
    if what=='relive':
        if not os.path.exists(kept+'.past'): raise Wrong('there is no past: live with  run --remember  first')
        n,all_,p=relive(read(raw,near),kept+'.past')
        words_=lambda x: 'nothing' if x is None else x[0]+' '+(f'{doors.WHICH.get(x[1],x[1])} '+(repr(doors.letters(x[2])) if x[2] and 0<x[2][0]<len(x[2]) else str(x[2])) if x[0]=='ask' else f'{x[2]} to {x[1]}' if x[0]=='say' else f'from {x[1]}')
        if js: print(json.dumps(dict(same=p is None,lived=n,of=all_,parts=None if p is None else dict(at=p[0],why=p[1],then=p[2],now=p[3])),ensure_ascii=False))
        elif p is None: print(f'the same life: {n} things told and said, not one different')
        else: print(f'the same for {n} of {all_}; then {p[1]}\n  then: {words_(p[2])}\n  now:  {words_(p[3])}')
        return 0 if p is None else 1
    L=Life.rise(kept) if os.path.exists(kept) or os.path.exists(kept+'.before') else read(raw,near,watch='--watch' in a); text='\n'.join(gather(raw,near)[1]) if L.text!=raw else raw
    if L.text!=text:
        print(f'The text has changed since this life was born.  new {f}  begins again from the text;  --go-on  lets the life go on as it was')
        if what=='run' and '--go-on' not in a: return 1
    if what=='run':
        t=int(a[a.index('--ticks')+1]) if '--ticks' in a else None; say=lambda t: print(t,end='',flush=True)
        def line():
            l=sys.stdin.readline(); return l.rstrip('\r\n') if l else None
        wrong=[0]
        def tell(no,file,what): wrong[0]+=1; print(f'{file or os.path.basename(f)}:{no}: {what}',file=sys.stderr)
        told=hopes(L,tell)
        def mouth(port,v):
            if told(port,v): return
            if port==doors.NUMBER: say(str(v))
            elif port==doors.LETTER: say(chr(v) if 0<=v<0x110000 and not 0xd800<=v<0xe000 else '?')
            else: print(f'says to {port}: {v}',flush=True)
        L.mouth=mouth
        try: L.doors=doors.Doors(given(a,'--allow',True),given(a,'--in') or near,say,line,int(given(a,'--port') or 0),given(a,'--hosts',True),given(a,'--mail'),given(a,'--name'))
        except ValueError as w: raise Wrong(str(w)) from None
        def ear(port):
            try: return int(line() or 0)
            except ValueError: return 0
        L.ears=ear
        if '--remember' in a:
            if os.path.exists(kept) and not os.path.exists(kept+'.past'): raise Wrong('this life was lived without remembering; a past has to begin at birth: new FILE')
            Past(kept+'.past',L)
        every=float(given(a,'--every') or 10)
        if '--hard' in a: L.harden()
        if not L.r.top and not L.r.owe: L.start(L.main)
        more=True; last=time.time()
        try:
            while more and t!=0 and not L.r.slips:
                s=min(t,1<<20) if t is not None else 1<<20; more=L.go(s); t=None if t is None else t-s
                if time.time()-last>every: L.save(kept); last=time.time()
        except KeyboardInterrupt: pass
        if L.r.slips: print(f'{L.r.slips} times something was left out: a call to what is no piece, or too many calls within calls, or rows that lie over one another',file=sys.stderr)
        L.save(kept); print('still going, kept' if more else 'done',f'| {L.r.ticks} ticks',file=sys.stderr)
        return 3 if L.r.slips else 1 if wrong[0] else 0
    elif what=='back': ok=L.undo(); print('came back' if ok else 'cannot: nothing stands to be undone, or something was said, heard or asked since, or it is too long ago; nothing was touched'); L.save(kept); return 0 if ok else 1
    elif what=='cells': [print(k,'=',L[k]) for k in L.where if not re.fullmatch(r'_s\d+_',k)]
    else:
        for k in (a[2:] or L.names): print(f'to {k}:\n{show(L,L.names[k])}\n')
    return 0
if __name__=='__main__':
    try: sys.exit(main(sys.argv[1:]))
    except (Wrong,OSError) as w: print(w); sys.exit(1)
