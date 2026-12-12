from math import cos, sin, pi
from collections import Counter
from PIL import Image, ImageDraw
import numpy as np

def pack_tile(tile):
    return bytes(sum(int(p) << (6-2*i) for i,p in enumerate(row)) for row in np.asarray(tile))

def install(T):
    chars=list(T['glyphs'][i:i+8] for i in range(0,len(T['glyphs']),8))
    def put(n,img):chars[n-64]=pack_tile(img)
    # One tile of each facade spans two world units. Lower levels have their own shopfronts.
    for material in range(5):
        for band in range(6):
            im=Image.new('P',(16,8),1);d=ImageDraw.Draw(im)
            def rect(x,y,xx,yy,col):d.rectangle((x,y,xx,yy),fill=col)
            def line(x,y,xx,yy,col):d.line((x,y,xx,yy),fill=col)
            if material==0: # Brick bonded warehouse, steel arch and inset loading doors.
                if band<2:
                    rect(2,0,12,7,0);rect(3,0,11,7,1)
                    for y in (1,4):line(3,y,11,y,2)
                    line(7,0,7,7,0);rect(13,1,14,3,3)
                    if band==1:rect(1,0,13,1,3);line(2,2,12,2,0)
                else:
                    for y,offset in ((1,0),(5,3)):
                        for x in range(offset,16,7):line(x,y,min(15,x+2),y,2)
                    if band in (2,3,5):
                        for x in (2,9):
                            rect(x,1,x+3,6,0);rect(x+1,2,x+2,4,3 if (x==2 and band==3) else 2)
                            line(x,6,x+3,6,1)
            elif material==1: # Cast iron office bays, with windows left dark between lit offices.
                for x in (0,8):
                    rect(x,0,x+5,6,0);rect(x+1,1,x+4,4,3 if (x==0 and band in (0,3,4)) else 2)
                    line(x+3,1,x+3,5,1);line(x+6,0,x+6,7,2)
                if band==1:rect(0,0,15,2,3);line(0,3,15,3,0)
                if band==4:rect(0,6,15,6,2)
            elif material==2: # Harbor cold store. Deep blue saw bays and a vertically ribbed shell.
                for x in (1,5,9,13):line(x,0,x,7,2)
                if band in (0,1):
                    rect(1,0,11,7,0);rect(2,1,10,7,1)
                    for y in (2,5):line(2,y,10,y,2)
                    if band==1:rect(0,0,12,1,3)
                elif band in (3,5):
                    rect(0,2,12,5,0)
                    for x in (1,5,9):rect(x,2,x+1,3,3)
            elif material==3: # Small garage. Lit canopy and generous unbroken areas.
                if band<2:
                    rect(1,0,10,7,0);rect(3,1,8,7,1);rect(12,0,14,7,0)
                    if band==1:rect(0,0,15,2,3);line(0,3,15,3,2)
                    else:line(3,2,8,2,2);line(3,5,8,5,2);rect(13,2,13,4,2)
                elif band in (2,4):rect(1,2,4,5,0);rect(2,2,3,4,2);rect(10,2,12,5,0)
                else:line(0,6,5,6,2)
            else: # Residential block. Paired windows and staggered fire-escape landings.
                for x in (2,10):
                    rect(x,0,x+3,6,0);rect(x+1,2,x+2,4,3 if (x==10 and band in (1,2,5)) else 2)
                if band in (0,1):rect(6,0,8,7,0)
                if band in (3,4):line(0,6,9,6,2);line(2,7,5,2,0)
            # Wide colored panels distinguish individual blocks on a composite monitor.
            if material==0 and band>=2:im=im.point([0,3,1,2]+list(range(4,256)))
            if material==2:im=im.point([0,3,1,2]+list(range(4,256)))
            if material==4 and band in (2,4):im=im.point([0,3,1,2]+list(range(4,256)))
            if material==2 and band==1:
                d=ImageDraw.Draw(im);d.rectangle((0,0,15,7),fill=3)
                for yy,row in enumerate(['111.111','101.101','101.111','101...1','111.111'],1):
                    for xx,ch in enumerate(row,4):
                        if ch=='1':d.point((xx,yy),fill=2)
            for u in range(4):put(96+32*material+8*u+band,im.crop((u*4,0,u*4+4,8)))
    # Amber and cyan office bays use the VIC's one-bit, eight-dot character mode.
    for band in range(6):
        bay=Image.new('1',(32,8),0);d=ImageDraw.Draw(bay)
        if band<=1:
            # Long recessed street windows separated by a single structural pier.
            for x in (3,19):
                d.line((x,1,x,7),fill=1);d.line((x+9,2,x+9,7),fill=1)
                d.line((x+1,2,x+8,2),fill=1);d.point((x+7,5),fill=1)
            if band==1:d.line((1,0,24,0),fill=1)
        else:
            for j,x in enumerate((3,19)):
                if (band+j)%3==0:
                    d.line((x+1,2,x+7,2),fill=1);d.point((x+1,3),fill=1)
                else:
                    d.rectangle((x+1,1,x+7,4),fill=1)
                    d.line((x+4,1,x+4,4),fill=0)
                if band in (2,5):d.line((x,6,x+9,6),fill=1)
        for u in range(4):
            raw=np.asarray(bay.crop((8*u,0,8*u+8,8)))
            chars[128+8*u+band-64]=bytes(np.packbits(raw,axis=1).flatten())
    reserved=[96+m*32+u*8+v for m in range(5) for u in range(4) for v in (6,7)]
    def claim(im):
        n=reserved.pop(0);put(n,im);return n
    def tile(rows):return Image.fromarray(np.array([[int(v) for v in row] for row in rows],dtype=np.uint8))
    T['roofedge']=bytes(claim(tile(['3333']*(q*2)+['2222']+['1111']*(7-q*2))) for q in range(4))
    T['baseedge']=bytes(claim(tile(['1111']*(q*2)+['2222','2222']+['2222']*(6-q*2))) for q in range(4))
    T['curbedge']=bytes(claim(tile(['2222']*(q*2)+['2222','0000']+['1111']*(6-q*2))) for q in range(4))
    T['paving']=bytes([claim(tile(['2222','2222','2222','2222','2222','2222','2222','2222'])),
                        claim(tile(['2222','2222','2222','2222','2222','2222','2222','2122']))])
    T['walkgap']=bytes(min(18,round(2.4*15/max(a,1))) for a in range(16))
    T['zebratile']=bytes([claim(tile(['1111','1111','1331','1331','1331','1331','1111','1111'])),
                          claim(tile(['1111','1133','1133','1333','1333','1333','3333','1111'])),
                          claim(tile(['1111','3311','3311','3331','3331','3331','3333','1111']))])
    T['lanetiles']=bytes(claim(tile(pattern)) for pattern in [
        ['1331']*8,['3111','3111','3311','1311','1331','1131','1133','1113'],
        ['1113','1113','1133','1131','1331','1311','3311','3111'],
        ['1111','1111','3333','3333','1111','1111','1111','1111']])
    from panorama import panoramic_tiles
    low=bytearray(512)
    fixed={29,30,33,34,35,36,41,42,43,44,59,60}
    skyids=[n for n in range(64) if n not in fixed]+list(range(64,80))+[81,82,83,85,86,87,92,95]+reserved
    from edges import curb_tiles
    curb_tiles(T,skyids,low,chars,pack_tile)
    for n,data in panoramic_tiles(T,skyids).items():
        if n<64:low[n*8:n*8+8]=data
        else:chars[n-64]=data
    put(80,tile(['1111']*8))
    put(84,tile(['1111','1111','0111','0111','1111','1111','1111','1111']))
    put(88,tile(['1111','1331','1331','1331','1111','1111','1111','1111']))
    put(89,tile(['1111','1111','1131','1131','1111','1111','1111','1111']))
    put(90,tile(['2222','1111','1111','1111','1111','1111','1111','1111']))
    put(91,tile(['1111']*8))
    put(93,tile(['1111','1111','1131','1131','1131','1131','1111','1111']))
    put(94,tile(['1111','1111','1111','1333','1333','1111','1111','1111']))

    # Texture height, indexed by camera elevation, quantized depth and screen row.
    levels=[3,4,5,6,7,8,9];depths=[3,6,9,13,18,25,34,48,68,94]
    T['zclass']=bytes(min(range(len(depths)),key=lambda j:abs(depths[j]-z)) for z in range(128))
    T['eyeclass']=bytes(10*(min(max(z,3),9)-3) for z in range(16))
    shades=[]
    for row in range(25):
        for eye in levels:
            for depth in depths:
                z=eye+(9.5-row-.5)*depth/22
                if depth>=48:
                    shades.append(1+(int(max(z,0)/3)%4));continue
                shades.append(0 if z<1.5 else 1 if z<3.5 else 2+int((z-3.5)/1.6)%4)
    silhouettes=[
        ['1111','2331','1111','1111','1311','1111','1111','0000'],
        ['1111','1301','1111','1111','1201','1111','1111','1111'],
        ['0111','0121','0111','0111','0121','0111','0111','0111'],
        ['1111','1012','1111','1111','1211','1111','1111','1111'],
        ['0000','1201','1101','0000','1001','1101','0000','1111'],
        ['1111','1120','1110','1111','1120','1110','1111','1111'],
        ['1111','1211','1111','1111','1013','1111','1111','1111'],
        ['1111','1121','1111','1111','1101','1111','1111','1111']]
    T['minifont']=b''.join(pack_tile(tile(rows)) for rows in silhouettes)
    T['railfont']=b''.join(pack_tile(tile(rows)) for rows in [
        ['2222','2222','0122','2012','2201','2220','1111','1111'],
        ['2222','2222','2201','2220','0222','2012','1111','1111']])
    T['glintfont']=b''.join(pack_tile(tile(rows)) for rows in [
        ['1111','1121','1111','1331','1111','1221','1111','1111'],
        ['1111','1111','1111','1112','1111','1231','1111','1111']])
    low[29*8:31*8]=T.pop('glintfont')
    low[59*8:61*8]=T.pop('railfont')
    far=T.pop('minifont')
    low[33*8:37*8]=far[:32];low[41*8:45*8]=far[32:]
    T['glyphs']=bytes(low)+b''.join(chars)
    T['wallbands']=bytes(shades)
    T['heights']=bytes([0,8,13,18,6,10])
    T['elev']=bytes(min(124,round(h*88/max(d,1))) for h in range(16) for d in range(128))
