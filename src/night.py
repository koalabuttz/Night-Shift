"""Native multicolor art for Night Shift. A 256-character budget is shared
by glass intervals, concrete edges, road highlights and the rotating sky."""
from math import floor
from random import Random
import numpy as np
from visuals import pack_tile
from edges import curb_tiles
from sunset import sky

def install_art(T):
    # Reuse the player car's silhouette at a distance. Vehicle colour is
    # selected independently in sprite registers. Keep the near police art.
    offsets = T['artoffs']
    i, j = offsets[48], offsets[80]
    T['art'] = T['art'][:i]+T['art'][j:]
    T['artoffs'] = offsets[:48]+offsets[:32]+[p-j+i for p in offsets[80:]]
    from coupe import turn
    def sprites(pose):
        pixels=np.asarray(turn(pose))
        return b''.join(pack_tile(pixels[:,x:x+12].reshape(-1,4))+bytes(1)
                        for x in range(0,48,12))
    T['nearcars']=b''.join(sprites(a) for a in (0,1,2,-2,-1))
    T['actorcolors'] = bytes([10,14,3,10,7,3])
    T['roadcolor'] = bytes([15,11,15,14,9,15,11,12])
    T['bgcolors'] = bytes([8,14,14,12,12,12,12,14,14]+[14]*16)
    T['facadeink'] = bytes([8,11,12,15,11,12,11,8,8])
    T['facadebank'] = bytes([0,0,11,11,0,11,0,0,0])
    T['plinthbank'] = bytes([0,0,4,4,0,4,0,4,4])
    T['flatpaint'] = bytes([14]*16)
    T['heights'] = bytes([0,8,13,18,6,10,8,13,8])
    T['elev'] = bytes(min(124,round(h*88/max(d,1))) for h in range(16) for d in range(128))
    # Character codes are consumed only once, including generated curb shapes.
    codes = [c for c in range(1,256) if c not in (29,30,59,60,80,84,88,89,90,93,94)]+[0]
    low,hi=bytearray(512),[bytes(8)]*192
    curb_tiles(T,codes,low,hi,pack_tile)
    glyphs=bytearray(low+b''.join(hi))
    def setcode(n,rows):
        if isinstance(rows,str):
            rows=rows.split()
        tile=bytes(int(r,4) for r in rows) if isinstance(rows[0],str) else pack_tile(rows)
        assert len(tile)==8
        glyphs[8*n:8*n+8]=tile
        return n
    claimed={}
    def take(rows):
        if isinstance(rows,str):rows=rows.split()
        tile=bytes(int(r,4) for r in rows) if isinstance(rows[0],str) else pack_tile(rows)
        if tile not in claimed:claimed[tile]=setcode(codes.pop(0),rows)
        return claimed[tile]
    # Pavement, curb and plinth. Avoid using the foreground bit on the
    # pavement so a displaced reflection cannot tint the sidewalk.
    T['paving']=bytes([take('1111 1111 1111 1111 0111 1111 1111 0000')])
    for k in ('curbupper','curbmiddle','curblower'):
        for code in set(T[k]):
            if not code:continue
            tile=glyphs[code*8:code*8+8]
            pts=np.array([[(b>>s)&3 for s in (6,4,2,0)] for b in tile])
            # The edge atlas uses 2 for sidewalk and 1 for road.
            setcode(code,np.choose(pts,[2,0,1,0]))
    roof=[];base=[]
    for side in range(2):
        for q in range(4):
            n=2*q
            roof.append(take((['3333']*n+['0000','2222' if side else '1111','0000','1111']+['0000']*8)[:8]))
            base.append(take((['0000']*max(n-1,0)+(['3333'] if n else [])+['0000','0000','1111','1111']+['1111']*8)[:8]))
    T['roofedge']=bytes(roof)
    T['baseedge']=bytes(base)
    T['revealchars']=bytes([take('0010 0010 0010 0010 0010 0010 0010 0010')])*16
    setcode(29,'0000 0000 1000 0330 0000 1100 0000 0000')
    setcode(30,'0000 1100 0000 0002 0000 0333 0000 0000')
    setcode(59,'3333 1111 2000 1200 0120 0012 1111 0000')
    setcode(60,'3333 1111 0120 0012 2000 1200 1111 0000')
    setcode(80,'0000 0000 0000 0000 0000 1000 0000 0000')
    setcode(90,'1111 0000 0000 0000 0000 0000 0010 0000')
    setcode(84,'0000 0000 0100 0000 0000 0000 0000 0000')
    setcode(88,'1111 1331 1331 1331 0000 0000 0000 0000')
    setcode(89,'0000 0000 0030 0030 0000 0000 0000 0000')
    setcode(93,'0000 0000 0030 0030 0030 0030 0000 0000')
    setcode(94,'0000 0000 0000 0333 0111 0000 0000 0000')
    T['lanetiles']=bytes(take(z) for z in [
        '0130 0130 0130 0130 0130 0130 0130 0130',
        '3000 3000 1300 0300 0030 0030 0013 0003',
        '0003 0003 0031 0030 0300 0300 3100 3000',
        '0000 0000 3333 1111 0000 0000 0000 0000'])
    T['zebratile']=bytes(take(z) for z in [
        '0000 0000 0330 0330 0110 0000 0000 0000',
        '0000 0033 0033 0333 0333 0333 3333 1111',
        '0000 3300 3300 3330 3330 3330 3333 1111'])
    panes(T,take)
    asphalt(T,take)
    from marquee import compile_signs
    compile_signs(T,codes,glyphs,take)
    print('Tiles available for sky',len(codes))
    sky(T,glyphs,codes)
    T['glyphs']=bytes(glyphs)

def panes(T,take):
    horizontal=[(l,r) for l in range(4) for r in range(l+1,5)]
    vertical=[(a,b) for a in (0,2,6) for b in (2,6,8) if a<b]
    masonry=take('0000 0000 0000 0000 0000 0000 0000 0000')
    beam=take('0000 0000 0000 1111 0000 0000 0000 0000')
    stripe=take('0000 1111 3333 0000 0000 0000 0000 0000')
    frames=[]
    for shape in [None]+horizontal:
        row=[masonry]*8
        row[7]=beam
        if shape:
            l,r=shape
            for idx,(a,b) in enumerate(vertical,1):
                wall=np.zeros((8,4),dtype=int)
                wall[a:b,l:r]=1
                # Illuminated blind and reflection in the dark half of the glass
                wall[a,l:r]=3
                if b-a>=4:
                    wall[a+1,l:r]=3
                    wall[b-1,l:r]=0
                    if l>0 and r-l>1:wall[a+2:b-1,l]=1
                    if r-l>1 and r<4:wall[a+2:b-1,r-1]=0
                if b-a>=6:
                    wall[a+3,l:r]=0
                    wall[b-2,l:r]=3
                if b<8:wall[b,l:r]=0
                row[idx]=take(wall)
        frames+=row+row[:7]+[stripe]
    # A second material uses a dentil course and split windows. Only
    # the common center and outer-edge shapes require additional slots.
    second=frames.copy()
    cornice=take('0010 0000 0000 0000 0010 0000 0000 0000')
    edging=take('0000 0000 0000 1111 2222 0000 0000 0000')
    for j,shape in enumerate([None]+horizontal):
        for flip in (0,8):
            ix=j*16+flip
            second[ix]=cornice
            second[ix+7]=edging if not flip else beam
            if not shape:continue
            l,r=shape
            if r-l<3:continue
            for k,(a,b) in enumerate(vertical,1):
                wall=np.zeros((8,4),dtype=int)
                wall[a:b,l:r]=1
                wall[a:b,l:r:2]=3
                if b-a>=4:
                    wall[b-1,l:r]=0
                    wall[a,l:r]=1
                if b-a>=6:
                    wall[a+3,l:r]=0
                    wall[a+4,l:r]=1
                second[ix+k]=take(wall)
    T['paneglyphs']=bytes(frames+second)
    T['leftinset']=bytes([0,1,1,2,1,2,1])
    T['rightinset']=bytes([0,6,7,6,7,6,7])
    T['xshape']=bytes(0 if a>=b else 1+horizontal.index((a,b)) for a in range(5) for b in range(5))
    # Colours are keyed to world floor parity, wall plane and bay. The row
    # lookup is reconstructed by the same vertical projection as the windows.
    pairs=[(6,6),(3,6),(3,3),(6,3),(7,6),(7,7),(6,7),(4,6),
           (4,4),(6,4),(1,3),(3,1),(7,4),(4,7),(3,4),(4,3)]
    pairs += [(b,a) for a,b in pairs]
    unique=list(dict.fromkeys(pairs))
    T['pcoffsets']=[16*unique.index(p) for p in pairs]
    T['panecolors']=bytes(v+8 for a,b in unique for v in [a]*8+[b]*8)
    styles=[(0,)*8,(1,2,3,1,10,14,11,12),(8,12,13,14,13,4,8,5),
            (1,3,0,4,5,4,6,0),(1,1,10,2,3,2,4,1),(13,7,6,4,5,12,4,9),(2,11,2,1,10,2,2,1)]
    T['baystyles']=bytes(v for seq in styles for v in seq)
    depths=[2,3,4,5,6,7,8,9,10,12,14,16,19,22,26,31,37,45,54,66,82]
    bands=[]
    for r in range(25):
        for eye in range(4):
            for d in depths:
                z=[eye+(76-(8*r+j))*d/176 for j in (1,4,7)]
                floors=[floor(v/4) if .8<=v%4<3.15 else None for v in z]
                groups=[(sum(w for v,w in zip(floors,(2,4,2)) if v==f),f) for f in set(floors) if f is not None]
                if not groups:
                    bands.append((7+8*(floor(z[1]/4)&1)) if min(z)<=round(z[1]/4)*4<=max(z) else 0)
                    continue
                _,story=max(groups)
                active=[i for i,v in enumerate(floors) if v==story]
                interval=(0,2,6)[min(active)],(2,6,8)[max(active)]
                bands.append(1+vertical.index(interval)+8*(story&1))
    T['wallbands']=bytes(bands)

def asphalt(T,take):
    rng=Random(661)
    ripples=[]
    for level in range(4):
        for k in range(8):
            tile=np.zeros((8,4),dtype=int)
            for _ in range([0,1,2,3][level]):
                y=rng.randrange(8);x=rng.randrange(4)
                tile[y,x:x+rng.choice((1,2,2,3,4))]=1
            for j in range([0,0,1,2][level]):
                y=(k*3+2+j*3)%8
                a=rng.randrange(3)
                tile[y,a:a+rng.randrange(1,5)]=3
                if level>2 and j==0:
                    tile[(y+1)%8,a:a+1]=3
            if not level and k<5:tile[rng.randrange(8),rng.randrange(4)]=1
            ripples.append(take(tile))
    # Five pools of streaks, moved down the screen with the wall foot.
    # Eight phases on plain columns and another eight beneath a pane.
    # The deck's eight unrolled probes can share the road textures.
    T['decklight']=bytes([7,21,18,2,11,30,4,25])
    T['wetdeck']=bytes(ripples[Random(316+i).choice((1,3,5,7,9,11,12,13,15,16,19))] for i in range(32))
    T['wetrow']=bytes(min(4,max(0,r-10))*16 for r in range(25))
    for r in range(10,25):
        rows=[]
        for b in [10,11,12,13,15]:
            for window in (0,1):
                for k in range(8):
                    p=r-b
                    energy=abs(p-(b-9)*.65)
                    if not window: level=rng.choice([0,0,1,1,1])
                    elif energy<2.4: level=rng.choice([2,3,3])
                    elif energy<6:level=rng.choice([1,2,2,3])
                    else:level=rng.choice([0,1,1,2,2])
                    rows.append(ripples[level*8+rng.randrange(8)])
        T[f'rain{r}']=bytes(rows)
