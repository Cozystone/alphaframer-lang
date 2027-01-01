# shortest path in 40x40 mazes, breadth first
from collections import deque
page=open("mazes.txt").read().split("\n")
def shortest(k):
    m=page[k*40:k*40+40]
    d={(0,0):0}; q=deque(d)
    while q:
        x,y=q.popleft()
        for a,b in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if 0<=a<40 and 0<=b<40 and m[b][a]=='.' and (a,b) not in d: d[a,b]=d[x,y]+1; q.append((a,b))
    return d.get((39,39),-1)
for k in range(20): print(shortest(k))
