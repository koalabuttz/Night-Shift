"""Independent forward timetable, for differential testing of the native inverse index."""
import json,sys
from pathlib import Path
world=json.loads(Path('fine/block/.build/city.json').read_text())
M=world['mix']
def encoded(seed,line,n):
    key=line*4+(n>>8)
    lo=M[key^(seed>>8)]^(n&255)^(seed&255)
    return lo+256*((key^M[lo]^(seed>>8))&127)
def decode(seed,uid):
    lo,hi=uid%256,uid>>8
    key=(hi^M[lo]^(seed>>8))&127
    n=(key%4)*256+(M[key^(seed>>8)]^lo^(seed&255))
    return key//4,n
def coords(route,p):
    x,y,a,b,vertical=world['paths'][route]
    dx,dy=abs(x-a),abs(y-b)
    ex,ey=(1 if x<a else -1),(1 if y<b else -1)
    return x+ex*min(dx,max(0,p-(dy if vertical else 0))),y+ey*min(dy,max(0,p-(dx if not vertical else 0)))
def at(seed,t,uid,met=False,frozen=None):
    route,n=decode(seed,uid)
    x,y,a,b,vertical=world['paths'][route]
    length=abs(x-a)+abs(b-y)
    trait=M[((uid>>8)+uid)%256]
    departure=(n*16+(trait%8)-M[route^(seed&255)]//4)%16384
    delay=5+((trait^(uid>>8))&3)
    elapsed=(t//4-departure)%16384
    back=elapsed>=8192
    j=elapsed%8192
    if met:
        j-=delay
        if frozen is not None and frozen[0] and frozen[1]==uid:j=max(frozen[2],j)
    if j<0:return (route,n,trait,int(back),*( (a,b) if back else (x,y) ))
    if j>length:return (route,n,trait,int(not back),*( (x,y) if back else (a,b) ))
    return route,n,trait,2+int(back),*coords(route,length-j if back else j)
def commute(seed,uid):
    r,n=decode(seed,uid)
    return 4*((16*n+M[(uid+uid//256)&255]%8-M[r^(seed&255)]//4)%16384)
def indexcoverage():
    r=world['ranks']
    for count in [4,6,8]:
        origins=set()
        for i,v in enumerate(world['grid']):
            if v:continue
            origins.update(r[i%16//2+8*(i//32)][:count])
        print(count,'paths per cell. Distinct routes reachable',len(origins))
        valid=hidden=0
        for j,(x,y,a,b,_) in enumerate(world['paths']):
            for p in range(1+abs(x-a)+abs(y-b)):
                u,v=coords(j,p)
                valid+=1
                if j not in r[u//16+8*(v//16)][:count]:hidden+=1
        print('Same-cell walking samples missing:',hidden,'/',valid)
if __name__=='__main__':indexcoverage()
