from math import floor
import numpy as np

def build_panes(t, charset):
    # A facade cell is the intersection of a projected horizontal interval and a
    # projected vertical interval. The same glyph works at any camera angle.
    slots=iter([96+m*32+8*u+v for m in range(5) for u in range(4) for v in range(6)])
    horiz=[(a,b) for a in range(4) for b in range(a+1,5)]
    vert=[(a,b) for a in (0,2,6) for b in (2,6,8) if a<b]
    assert len(horiz)==10 and len(vert)==6
    lookup=[]
    for base,blank in [(1,80),(2,t['paving'][0])]:
        for shape in [None]+horiz:
            row=[blank]*8
            if shape:
                left,right=shape
                for vid,(top,bottom) in enumerate(vert,1):
                    code=next(slots); row[vid]=code
                    pixels=np.full((8,4),base,dtype=np.uint8)
                    pixels[top:bottom,left:right]=3
                    # One scanline of trim under the glass where a sill falls inside the tile.
                    if bottom<8:
                        pixels[bottom,left:right]=1 if base==2 else 2
                    charset[code*8:code*8+8]=bytes(np.sum(pixels*np.array([64,16,4,1]),axis=1).astype(np.uint8))
            lookup.extend(row+row)
    t['paneglyphs']=bytes(lookup)
    t['xshape']=bytes(0 if a>=b else 1+horiz.index((a,b)) for a in range(5) for b in range(5))
    t['leftinset']=bytes([0,2,1,2,1,2]);t['rightinset']=bytes([0,6,6,5,7,6])
    # Floor spacing is four world units. Top and bottom project onto the same wall
    # plane as the jambs. Charge only for three vertical coverage samples per cell.
    depths=[2,3,4,5,6,7,8,9,10,12,14,16,19,22,26,31,37,45,54,66,82]
    t['zclass']=bytes(min(range(len(depths)),key=lambda i:abs(depths[i]-d)) for d in range(128))
    t['eyeclass']=bytes((e%4)*len(depths) for e in range(16))
    bands=[]
    for r in range(25):
        for eye in range(4):
            for d in depths:
                floors=[]
                for off in (1,4,7):
                    z=eye+(76-(8*r+off))*d/176
                    story=floor(z/4)
                    within=z-4*story
                    glass=.95<=within<3.05
                    if d<=20 and 2.32<=within<2.54:
                        glass=False
                    floors.append(story if glass else None)
                groups=[(sum(w for v,w in zip(floors,(2,4,2)) if v==f),f) for f in set(floors) if f is not None]
                if not groups:bands.append(0);continue
                _,f=max(groups)
                active=[i for i,v in enumerate(floors) if v==f]
                top=(0,2,6)[min(active)];bottom=(2,6,8)[max(active)]
                bands.append(1+vert.index((top,bottom))+8*(f&1))
    t['wallbands']=bytes(bands)
    # The pair is selected per physical bay. Bit 3 of the per-cell lookup alternates floors.
    pairs=[(0,0),(0,6),(6,0),(6,6),(7,6),(6,7),(3,0),(0,3),
           (6,0),(0,6),(7,0),(0,7),(3,6),(6,3),(6,0),(0,6)]
    ordered=pairs+[(b,a) for a,b in pairs]
    unique=list(dict.fromkeys(ordered))
    t['pcoffsets']=[16*unique.index(pair) for pair in ordered]
    t['panecolors']=bytes(c|8 for a,b in unique for c in [a]*8+[b]*8)
    styles=[(0,)*8,(1,4,1,2,3,11,2,3),(7,4,3,6,12,1,11,2),(1,2,6,3,1,0,2,13),
            (4,3,5,1,6,10,3,2),(0,4,1,10,8,3,2,11)]
    t['baystyles']=bytes(x for row in styles for x in row)
    return 4*len(depths)
