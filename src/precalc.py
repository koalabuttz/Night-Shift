from math import *
from art import blob
import numpy as np
def extra(T,g):
    T['rotprod']=blob(round(sin(a*pi/32)*(v if v<128 else v-256)) for a in range(17) for v in range(256))
    T['basis']=blob(abs(round(asin(sin(a*pi/32))*32/pi)) for a in range(64))
    T['xproj']=blob(min(210,round(176*l/max(d,1))) for d in range(1,97) for l in range(48))
    T['ypix']=blob(min(150,round(h*176/max(1,d))) for h in range(12) for d in range(128))
    steps=[2,3,4,5,6,7,8,10,12,15,19,24,31,40,52,68]
    T['fdist']=blob(steps)
    T['floorx']=blob(round(d*sin(2*pi*j/64)) for j in range(64) for d in steps)
    T['floory']=blob(round(d*cos(2*pi*j/64)) for j in range(64) for d in steps)
    T['along']=blob(round(d*a/15) for a in range(16) for d in range(128))
    # Conservative cache. Test all 64 integer camera origins and all 16 ray directions per bin.
    ids={};table=np.zeros((16,256),dtype='uint8')
    for cell in range(256):
        x,y=cell%16,cell//16
        if g[y,x]:continue
        for sector in range(16):
            result=None;good=True
            for a in range(sector*16,sector*16+16):
                ax,ay=T['absXX'][a],T['absYY'][a]
                sx=1 if T['stepXX'][a]==1 else -1;sy=1 if T['stepYY'][a]==16 else -1
                for fx in range(8):
                    for fy in range(8):
                        cx,cy=x,y
                        e=(8-fx if sx>0 else fx)*ay-(8-fy if sy>0 else fy)*ax
                        while True:
                            if not ax or (ay and e>=0):
                                cy+=sy;e-=8*ax; axis=1;edge=(cy+(sy<0))*8
                            else:
                                cx+=sx;e+=8*ay;axis=0;edge=(cx+(sx<0))*8
                            if g[cy,cx]:break
                        # The setback uses an exact half-cell intersection at runtime.
                        if (cx==15 and 5<=cy<8) or (axis==1 and cx==14 and cy in (4,8)):
                            good=False
                            break
                        now=(axis,edge,int(g[cy,cx]))
                        if result is None:result=now
                        if now!=result:good=False;break
                    if not good:break
                if not good:break
            if good:
                if result not in ids:ids[result]=len(ids)+1
                table[sector,cell]=ids[result]
    T['wallcache']=table.tobytes()
    for k,name in enumerate(('faceaxis','faceedge','facemat')):T[name]=blob([0]+[s[k] for s in ids])
    print('visibility cache:',len(ids),'faces,',np.count_nonzero(table),'stable entries /',sum(g.flat==0)*16)
    points=[]
    for y in range(12,109,6):
        for x in (34,100):points.append((x,y,0,0))
    for x in range(12,118,6):
        for y in (23,100):points.append((x,y,0,5))
    for x in range(90,112,3):points.append((x,83,0,4))
    for x in range(42,91,4):points.append((x,68,0,1))
    for x,y in [(91,52),(104,34),(103,94),(48,106),(34,81)]:
        points.extend([(x,y,0,6),(x+1,y-2,0,7)])
    # Deck seams and rails climb and fall in world Z.
    for x in range(48,82,6):
        for y in (90,109):
            points.append((x,y,2,2))

    T['pxs']=blob(p[0] for p in points);T['pys']=blob(p[1] for p in points)
    T['pzs']=blob((terrain(p[0],p[1])+p[2]) for p in points)
    T['pstyle']=blob(p[3] for p in points)
    T['ramp']=blob(terrain(x,100) for x in range(128))
    # Per 4x4-cell zone and heading quadrant, conservative point lists; include a heading margin.
    lists=[];off=[]
    # Local visibility for decorative markings. Test integer camera locations including a margin
    # around long painted dashes. The runtime still depth-tests before drawing into the view.
    for ry in range(4):
        for rx in range(4):
            ys,xs=np.mgrid[ry*32:(ry+1)*32:2,rx*32:(rx+1)*32:2]
            walk=g[ys//8,xs//8]==0;xs=xs[walk];ys=ys[walk]
            headings=[[] for _ in range(4)]
            for idx,(x,y,_,style) in enumerate(points):
                dx=x-xs;dy=y-ys;close=(np.maximum(abs(dx),abs(dy))<=85)
                visible=np.zeros(len(xs),dtype=bool)
                for ex,ey in [(x,y),(x+(3 if style==5 else 0),y+(3 if style==0 else 0))][:2 if style in (0,5) else 1]:
                    clear=close.copy()
                    for j in range(1,20):
                        cx=(xs*(20-j)+ex*j)//20;cy=(ys*(20-j)+ey*j)//20
                        clear &= g[cy//8,cx//8]==0
                    visible |= clear
                for direction,h in enumerate([dy,dx,-dy,-dx]):
                    if np.any(visible & (h>=-5)):headings[direction].append(idx)
            for group in headings:
                off.append(len(lists));lists.extend(group);lists.append(255)
    T['pointlist']=blob(lists);T['pointoffs']=off
    T['skypat']=blob(72+((i//4*31+i//9*7)%8) for i in range(256))
    a=T['art'];packed=bytearray();offsets=[]
    for i in range(0,len(a),128):
        offsets.append(len(packed));data=a[i:i+128];j=0
        while j<128:
            k=j+1
            while k<128 and data[k]==data[j] and k-j<127:k+=1
            if k-j>=3:
                packed.extend([128+k-j,data[j]]);j=k
            else:
                k=j+1
                while k<128 and k-j<127 and not (k+2<128 and data[k]==data[k+1]==data[k+2]):k+=1
                packed.append(k-j);packed.extend(data[j:k]);j=k
    T['art']=bytes(packed);T['artoffs']=offsets
def terrain(x,y):
    return max(0, min(5,(x-47)//3,(82-x)//3)) if 88<=y<=111 else 0
