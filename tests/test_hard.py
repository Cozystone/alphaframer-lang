"""The hard form against the core, on programs made by lot, cut at the same and at other moments."""
import os,sys,random,zlib; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from af import *
def value(r,d=0,own=False):
    k=r.random()
    if d>2 or k<.3: return r.choice(['a','b','c','i','n']+(['u','w','p'] if own else []))
    if k<.5: return str(r.randint(-5,40))
    if k<.65: return f'row[0 + {value(r,d+1,own)}]'
    if k<.7 and own: return r.choice([f'mine[0 + {value(r,d+1,own)}]',f'q[0 + {value(r,d+1,own)}]'])
    return r.choice(['({} + {})','({} - {})','({} * {})','({} // {})','({} % {})','({} ^ {})','({} & {})','({} < {})','({} == {})','min({}, {})','max({}, {})','({} >> {})','({} << {})']).format(value(r,d+1,own),value(r,d+1,own))
def block(r,t,d,own):
    s='    '*t; o=[]
    for _ in range(r.randint(1,4)):
        k=r.random(); pl=lambda: r.choice(['a','b','c','row[0 + %s]'%value(r,2,own)]+(['u','w','p','mine[0 + %s]'%value(r,2,own),'q[0 + %s]'%value(r,2,own)] if own else []))
        if k<.5: o.append(f'{s}{pl()} {r.choice(["=","+=","-=","^=","="])} {value(r,0,own)}')
        elif k<.58: o.append(f'{s}{pl()} <-> {pl()}')
        elif k<.64: o.append(s+r.choice(["flow y += M * x >> 3","flow x += M' * y >> 4","grow M += y * x >> 5"]))
        elif k<.8 and d<4: o+=[f'{s}if {value(r,0,own)}:',*block(r,t+1,d+1,own)]+([f'{s}else:',*block(r,t+1,d+1,own)] if r.random()<.5 else [])
        elif k<.93 and d<3: z=f'z{d}{"o" if own else ""}'; o+=[f'{s}{z} = 0',f'{s}while {z} < {r.randint(1,9)}:',*block(r,t+1,d+1,own),f'{s}    {z} += 1']
        elif not own and d<3: o+=r.choice([[f'{s}try {r.randint(5,300)} ticks:',*block(r,t+1,d+1,own),f'{s}keep if {value(r)}'],[f'{s}part({value(r)}, b, row)']])
        else: o.append(s+'rest')
    return o
bad=0; hard=0; N=int(sys.argv[1]) if len(sys.argv)>1 else 60
for seed in range(N):
    r=random.Random(seed); head='cell a = 3\ncell b = 7\ncell c\ncell i\ncell n = 4\ncell row[7] = 1 2 3 4 5 6 7\ncell x[3] = 9 -4 30\ncell y[2] = 5 60\ncell M[6] = 1 2 3 4 5 6\ncell z0\ncell z1\ncell z2\ncell z0o\ncell z1o\ncell z2o\n'
    text=head+'to part(u, &p, &q[7]):\n    let w = 2\n    let mine[5]\n'+'\n'.join(block(r,1,0,True))+'\nto live:\n'+'\n'.join(block(r,1,0,False))+'\n'
    A,B=(read(text,trail=1<<r.randint(0,0)+12) for _ in '12'); hard+=B.harden(); born=list(A.m); state=lambda L: (zlib.crc32(C.string_at(L.m,4*L.cells)),L.r.tr,L.r.low,L.r.ticks,L.r.owe,L.r.top,L.r.base,L.r.trial,L.r.slips,L.shelf.n)
    A.start('live'); B.start('live'); more=True; spent=0
    while more and spent<400000:
        g=r.choice([1,2,7,50,1000,30000]); more=A.go(g); q=g
        while q>0: h=r.randint(1,q); mb=B.go(h); q-=h
        spent+=g
        if state(A)!=state(B) or more!=mb: bad+=1; print('differs, seed',seed,state(A),state(B)); break
    a,b=A.undo(),B.undo()
    if a!=b or (a and (list(A.m)!=born or list(B.m)!=born)): bad+=1; print('does not come home, seed',seed)
print(f'hard against core: {N} programs, {hard} hard pieces, wrong {bad}'); sys.exit(bad>0)
