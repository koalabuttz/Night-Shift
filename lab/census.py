"""Count every walking interval over a cyclic day. Independently check the short index."""
from population import *
from statistics import mean
def census(seed,pop,met=False):
    stride=32768//pop
    deltas=[0]*16385
    def mark(day,length):
        lo=day%16384
        hi=lo+length
        deltas[lo]+=1
        if hi>16384:
            deltas[0]+=1
            hi-=16384
        deltas[hi]-=1
    for line,(x,y,a,b,_) in enumerate(world['paths']):
        length=abs(x-a)+abs(y-b)+1
        for n in range(0,1024,stride):
            uid=encoded(seed,line,n)
            start=commute(seed,uid)//4
            if met:start+=5+((M[(uid+(uid>>8))%256]^(uid>>8))&3)
            mark(start,length);mark(start+8192,length)
    total=0;result=[]
    for j,change in enumerate(deltas[:-1]):
        total+=change;result.append(total)
    assert sum(result)==2*1380*(1024//stride)
    for t in [0,1,103,253,255,512,6108,8136,8192,9857,13542,16383]:
        slow={u for u in range(32768) if decode(seed,u)[1]%stride==0 and at(seed,t*4,u,met)[3]>=2}
        listed=set()
        for r in range(32):
            base=(t+(M[r^(seed%256)]>>2))>>4
            for offset in range(4):
                for back in (0,512):
                    n=(base-offset+back)%1024
                    if n%stride:continue
                    uid=encoded(seed,r,n)
                    if at(seed,t*4,uid,met)[3]>=2:listed.add(uid)
        assert slow==listed and len(listed)==result[t]
    return dict(seed=f'{seed:04X}',population=pop,known=met,minimum=min(result),mean=mean(result),maximum=max(result),start=result[0])
if __name__=='__main__':
    rows=[]
    for s,known in [(0x9358,False),(0x3a7c,True)]:
        for p in [16384,32768]:
            r=census(s,p,known);rows.append(r);print(r,flush=True)
    Path('results/census.json').write_text(json.dumps(rows,indent=2))
