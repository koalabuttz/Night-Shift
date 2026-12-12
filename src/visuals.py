from math import cos, sin, pi
from collections import Counter
from PIL import Image, ImageDraw
import numpy as np

def pack_tile(tile):
    return bytes(sum(int(p) << (6-2*i) for i,p in enumerate(row)) for row in np.asarray(tile))

def install(T):
    chars=list(T['glyphs'][i:i+8] for i in range(0,len(T['glyphs']),8))
    def put(n,img):chars[n-64]=pack_tile(img)
    reserved=[96+m*32+u*8+v for m in range(5) for u in range(4) for v in (6,7)]
    def claim(im):
        n=reserved.pop(0);put(n,im);return n
    def tile(rows):return Image.fromarray(np.array([[int(v) for v in row] for row in rows],dtype=np.uint8))
    T['roofedge']=bytes(claim(tile(['3333']*(q*2)+['2222']+['1111']*(7-q*2))) for q in range(4))
    T['baseedge']=bytes(claim(tile(['3333']*(q*2)+['1111']+['2222']*(7-q*2))) for q in range(4))
    T['revealedge']=bytes(claim(tile(['1111']*(q*2)+['0000']+['2222']*(7-q*2))) for q in range(4))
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
    put(91,tile(['3333']*8))
    put(93,tile(['1111','1111','1131','1131','1131','1131','1111','1111']))
    put(94,tile(['1111','1111','1111','1333','1333','1111','1111','1111']))

    T['railfont']=b''.join(pack_tile(tile(rows)) for rows in [
        ['2222','2222','0122','2012','2201','2220','1111','1111'],
        ['2222','2222','2201','2220','0222','2012','1111','1111']])
    T['glintfont']=b''.join(pack_tile(tile(rows)) for rows in [
        ['1111','1121','1111','1331','1111','1221','1111','1111'],
        ['1111','1111','1111','1112','1111','1231','1111','1111']])
    low[29*8:31*8]=T.pop('glintfont')
    low[59*8:61*8]=T.pop('railfont')
    # Match the wall colour above the plinth and below the cornice on both faces.
    # Previously these eight codes held the far facade tiles.
    for q in range(4):
        low[(33+q)*8:(34+q)*8]=pack_tile(tile(['3333']*(q*2)+['1111']+['2222']*(7-q*2)))
        low[(41+q)*8:(42+q)*8]=pack_tile(tile(['2222']*(q*2)+['1111']+['2222']*(7-q*2)))
    T['roofedge']=bytes(range(33,37))+T['roofedge']
    T['baseedge']=bytes(range(41,45))+T['baseedge']+T.pop('revealedge')
    from facades import build_panes
    charset=low+bytearray(b''.join(chars))
    build_panes(T,charset)
    T['glyphs']=bytes(charset)
    T['heights']=bytes([0,8,13,18,6,10,8,13,8])
    T['elev']=bytes(min(124,round(h*88/max(d,1))) for h in range(16) for d in range(128))
