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
    T['roadcolor'] = bytes([7,11,15,14,9,7,11,12])
    T['roadglyph'] = bytes([93,80,88,94,88,94,29,30])
    T['bgcolors'] = bytes([8,14,14,12,12,12,12,14,14]+[14]*16)
    T['facadeink'] = bytes([8,11,12,15,11,12,11,8,8])
    T['facadebank'] = bytes([0,0,11,11,0,11,0,0,0])
    T['plinthbank'] = bytes([0,0,4,4,0,4,0,4,4])
    T['flatpaint'] = bytes([14]*16)
    T['heights'] = bytes([0,8,13,18,6,10,8,13,8])
    T['elev'] = bytes(min(124,round(h*88/max(d,1))) for h in range(16) for d in range(128))
    # Character codes are consumed only once, including generated curb shapes.
    codes = [c for c in range(1,192) if c not in (29,30,59,60,80,84,88,89,90,93,94)]+[0]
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
    claimed={bytes(glyphs[k*8:k*8+8]):k for k in range(1,36) if k not in (29,30)}
    def take(rows):
        if isinstance(rows,str):rows=rows.split()
        tile=bytes(int(r,4) for r in rows) if isinstance(rows[0],str) else pack_tile(rows)
        if tile not in claimed:claimed[tile]=setcode(codes.pop(0),rows)
        return claimed[tile]
    # Pavement, curb and plinth. Avoid using the foreground bit on the
    # pavement so a displaced reflection cannot tint the sidewalk.
    import ground
    ground.art(T,take)
    T['revealchars']=bytes([take('0010 0010 0010 0010 0010 0010 0010 0010')])*16
    setcode(29,'0000 0000 1000 0330 0000 1100 0000 0000')
    setcode(30,'0000 1100 0000 0002 0000 0333 0000 0000')
    setcode(80,'0000 0000 0000 0000 0000 1000 0000 0000')
    setcode(84,'0000 0000 0100 0000 0000 0000 0000 0000')
    # Centerlines use eight independent bits in a character.
    def hires(tile):
        return [[(v>>q)&3 for q in (6,4,2,0)] for v in tile]
    setcode(89,hires([0,0,8,8,0,0,0,0]))
    setcode(93,hires([0,0,24,24,24,24,0,0]))
    setcode(94,hires([0,0,0,126,0,0,0,0]))
    import stripe
    stripe.atlas(T,take)
    T['zebratile']=bytes(take(z) for z in [
        '0000 0000 0330 0330 0110 0000 0000 0000',
        '0000 0033 0033 0333 0333 0333 3333 1111',
        '0000 3300 3300 3330 3330 3330 3333 1111'])
    panes(T,take)
    asphalt(T,take)
    from marquee import compile_signs
    compile_signs(T,codes,glyphs,take)
    from light import lamps
    lamps(T,take)
    # Connect the two heights at the edges of a character. A steep
    # segment may straddle a row boundary, requiring a second tile.
    upper=[];lower=[];foot=[]
    for delta in (-2,-1,0,1,2):
        for parity in range(2):
            l=parity+max(-delta,0)
            r=parity+max(delta,0)
            line=[l*4+delta*(x+.5) for x in range(4)]
            def segment(v):
                return take([[0 if v+y<edge-1 else 3 if v+y<edge+1 else 1 for edge in line] for y in range(8)])
            upper.append(segment(0))
            lower.append(segment(8) if max(l,r)>2 else 0)
            foot.append(4*(delta+2)+(l+r)%4)
    T['railtop']=bytes(upper)
    T['railjoin']=bytes(lower)
    T['railheel']=bytes(foot)
    T['railshift']=bytes([1 if i in (1,9) else 0 for i in range(10)])
    # Old concrete, reflector and deck seam slots return to the panorama.
    codes.extend([60,88,90])
    print('Tiles available for sky',len(codes))
    T['hudcells']=bytes(codes[-5:])
    del codes[-5:]
    sky(T,glyphs,codes)
    for idx,data in zip(T['hudcells'],[
        [0,60,66,189,153,66,60,0],[0,0,30,62,60,124,120,0],[0,0,30,2,4,64,120,0],
        [0,16,56,254,124,56,108,68],[0,12,24,48,126,12,24,48]]):
        glyphs[8*idx:8*idx+8]=bytes(data)
    # The all-ink cell in the disk of the sun needs its own index so it
    # need never share its color with a patch of violet sky.
    for j in range(6):
        data=bytearray(T['pano'+str(j)])
        for x in range(17,23):
            k=data[x]
            if T['skycolor'+str(j)][x]==15 and glyphs[k*8:k*8+8]==b'\xff'*8:
                data[x]=84
        T['pano'+str(j)]=bytes(data)
    glyphs[84*8:85*8]=bytes([255]*8)
    T['glyphs']=bytes(glyphs)

def panes(T,take):
    horizontal=[(l,r) for l in range(4) for r in range(l+1,5)]
    vertical=[(a,b) for a in (0,2,6) for b in (2,6,8) if a<b]
    def mono(bits):
        # Convert pairs of high-resolution dots back into packed byte units.
        return take([[(b>>q)&3 for q in (6,4,2,0)] for b in bits])
    plain=mono([0]*8)
    line=mono([0,0,0,0xff,0,0,0,0])
    accent=mono([0,0,0xff,0,0x81,0,0,0])
    frames=[]
    bricks=mono([0x80,0x80,0x90,0x80,0,0x80,0x80,0])
    ribs=mono([0x80,0x80,0x80,0x80,0x80,0x80,0x80,0x80])
    for bank in range(2):
        for shape in [None]+horizontal:
            row=[plain]*8
            row[7]=accent if bank else line
            if not shape:row=[ribs if bank else bricks]*8
            if shape:
                l,r=shape
                for idx,(a,b) in enumerate(vertical,1):
                    u,v=2*l,2*r
                    # Recessed frames. Preserve the horizontal edges on
                    # partial panes and leave the glass itself dark.
                    mask=sum(1<<(7-x) for x in range(u,v)) & 0x7e
                    # Share partial-pane glyphs of similar widths.
                    mask={0x30:0x18,0x0c:0x18,0x3c:0x18,0x7c:0x70,0x3e:0x0e}.get(mask,mask)
                    bits=[0]*8
                    if b-a==2:
                        bits[a]=mask
                    elif mask==0x7e and bank:
                        for y in range(a,b):
                            bits[y]=0x66 if y%4!=3 else 0
                    else:
                        for y in range(a,b):
                            bits[y]=mask & 0x42
                        if a>0:bits[a]=mask
                        if b<8:bits[b-1]=mask
                        if mask==0x7e and b-a>=6:
                            bits[a+1]=0x46
                            bits[a+2]=0x4a
                            if a==0:bits[0]=0x7e
                    row[idx]=mono(bits)
            frames+=row+row[:7]+[accent if not bank else line]
    T['paneglyphs']=bytes(frames)
    T['leftinset']=bytes([0,1,1,1,1,1,1])
    T['rightinset']=bytes([0,7,7,6,7,6,7])
    T['xshape']=bytes(0 if a>=b else 1+horizontal.index((a,b)) for a in range(5) for b in range(5))
    # Colours are keyed to world floor parity, wall plane and bay. The row
    # lookup is reconstructed by the same vertical projection as the windows.
    pairs=[(6,6),(3,6),(3,3),(6,3),(7,6),(7,7),(6,7),(4,6),
           (4,4),(6,4),(1,3),(3,1),(7,4),(4,7),(3,4),(4,3)]
    pairs += [(b,a) for a,b in pairs]
    unique=list(dict.fromkeys(pairs))
    T['pcoffsets']=[16*unique.index(p) for p in pairs]
    T['panecolors']=bytes(v for a,b in unique for v in [6]+[a]*6+[6]+[6]+[b]*6+[4])
    T['blueink']=bytes([6]*16)
    styles=[(0,)*8,(1,3,4,1,10,14,3,12),(8,12,13,14,13,4,8,5),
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
    # Narrow vertical patches of reflected light break up in the near field.
    # The pattern is anchored to the projected window, never to a timer.
    rng=Random(661)
    ripples=[take(rows) for rows in [
        '0000 0000 0000 0000 0000 0000 0000 0000',
        '0000 0000 0000 0000 1100 0000 0000 0000',
        '0000 0001 0000 0000 0000 0000 0000 0000',
        '0000 0000 0000 0330 0000 0000 0000 0000',
        '0000 0033 0000 0000 0000 0110 0000 0000',
        '0000 0000 0030 0000 0000 0333 0000 0000',
        '0000 0000 3330 0000 0300 0000 0000 0030',
        '0000 0333 0000 0000 0000 3330 0000 0000']]
    T['qglints']=bytes(ripples[i] for i in [4,3,5])
    T['decklight']=bytes([7,21,18,2,11,30,4,25])
    T['wetdeck']=bytes(ripples[rng.choice((0,0,0,1,1,2,2,3))] for i in range(32))
    T['wetrow']=bytes(min(4,max(0,r-10))*16 for r in range(25))
    for r in range(10,25):
        rows=[]
        for b in [10,11,12,13,15]:
            for window in (0,1):
                for k in range(8):
                    d = r-b
                    if not window or k in (1,2):
                        level=rng.choice([0,0,0,0,1,2])
                    elif d<3:level=rng.choice([0,3,4,5,6])
                    elif d<7:level=rng.choice([0,1,3,4,5])
                    else:level=rng.choice([0,0,1,2,3,4])
                    rows.append(ripples[level])
        T[f'rain{r}']=bytes(rows)
