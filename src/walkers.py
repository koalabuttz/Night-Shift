"""One multicolor sprite per walker. Each cell is a 2 by 1 VIC dot pair.
All the silhouettes below are authored at the size at which they are used.
For the close tiers use contact, passing, opposite contact, opposite passing.
"""
import numpy as np
from PIL import Image
def blank():return np.zeros((21,12),dtype='uint8')
def stamp(a,x,y,rows):
    for j,row in enumerate(rows):
        for i,p in enumerate(row):
            if p!='.':a[y+j,x+i]='.kwl'.index(p)
def front(p,back):
    a=blank()
    h=p%2
    # Angular jacket, bare neck, alternating heel lifts. The shoulders
    # keep a strip of dark outline against the brighter shop windows.
    head=['..ww..','.kwwk.','.kwwk.','..wk..','..kw..'] if back else [
         '..ww..','.kwwk.','.klwk.','..ll..','..kw..']
    stamp(a,3,1-h,head)
    body=['..kwwk..','.kwllwk.','.wwwwww.','.wwwwwk.','..wwww..','..wwkw..','..wwww..','..kwkk..'] if back else [
          '..wllw..','.kwllwk.','.wwlwww.','.wwlwwk.','..wlww..','..wlww..','..wkkw..','..kwkw..']
    stamp(a,2,5-h,body)
    if p==0:
        stamp(a,2,7,['.w....w.','.w....w.','.w....k.','kl....l.'])
    elif p==2:
        stamp(a,2,7,['.w....w.','.w....w.','.k....w.','.l....lk'])
    else:
        stamp(a,2,7,['.w....w.','.w....w.','.w....k.','.k....l.','.l......'])
    feet=[
    ['..wwkw...', '..wwkw...', '..wk.kw..', '..wk.kw..', '..wk.kw..', '..wk.kw..', '..wk.kl..', '..ll.....'],
    ['..wwww...', '..wwkw...', '...wkw...', '...wk....', '...ww....', '...wk....', '...wk....', '...ll....'],
    ['..wwww...', '..wkwk...', '..wkww...', '..wk.ww..', '..wk.ww..', '..wk.ww..', '..lk.ww..', '.....ll..'],
    ['...wwww..', '...wkwk..', '...wkwk..', '....wk...', '....ww...', '....kw...', '....kw...', '....ll...']]
    stamp(a,1,12,feet[p])
    return a

def side(p):
    a=blank()
    h=p%2
    stamp(a,4,1-h,['.ww..','kwwk.','kwll.','kklk.','.kl..'])
    stamp(a,3,5-h,['..kwl..','.kwww..','.wwwwk.','.wwwk..','.wwww..','.wwww..','.wwkw..','.kwkk..'])
    if p==0:stamp(a,2,7,['..w..w..','.ww..kw.','.wk...l.','lk......'])
    elif p==2:stamp(a,2,7,['...wk...','..kww...','..kkwwl.','..wwk...'])
    else:stamp(a,2,7,['...wk...','...wk...','...wk...','...lk...','...l....'])
    legs=[
    ['...wwk....','...wkw....','...wkww...','..wk..w...','..w...kw..','.wk....w..','.lk....wl.','.......ll.'],
    ['...wwk....','...wkw....','...wkw....','..ww.kw...','.ll..wk...','.....wk...','.....wk...','.....ll...'],
    ['...www....','...wkwk...','..wk.kw...','..w...w...','.wk...wk..','.wk....w..','.lw....wl.','.......ll.'],
    ['...www....','...kwwk...','...wkww...','...wkwk...','..lw.wk...','.....wk...','.....wk...','.....ll...']]
    stamp(a,1,12,legs[p])
    return a
def medium(p,profile=False):
    a=blank()
    stamp(a,3,5,['..ww..','..kwk.','..kl..','.kwlw.','.wwkw.','.kwkw.','.wwww.','.lkkl.'] if not profile else
          ['..ww..','..kwk.','..kll.','..kw..','.www..','.kwkwl','.www..','.kww..'])
    legs=[['.wwkw.','.wk.w.','.wk.w.','.wk.w.','.lk.w.','....l.'],
          ['..www.','..wkw.','..wkw.','..ww..','..lw..','...ll.']]
    if not profile:stamp(a,3,13,legs[p])
    if profile:
        stamp(a,3,13,[['..ww..','.wkw..','.w.kw.','.w..w.','lk..w.','....ll'],['..ww..','..ww..','..ww..','.lkw..','...w..','...ll.']][p])
    return a
def far(p):
    a=blank()
    stamp(a,4,10,['.wk.','.kl.','kwwk','lwwl','.ww.','.kw.','.kw.','lw.l','...l'] if p==0 else
          ['.wk.','.kl.','kwwk','lwwl','.ww.','.ww.','.wk.','.wl.','.l..'])
    return a
def frames():
    return [front(i,False) for i in range(4)]+[front(i,True) for i in range(4)]+[side(i) for i in range(4)]+[side(i)[:,::-1] for i in range(4)]+[far(i) for i in range(2)]+[medium(i) for i in range(2)]+[medium(i,True) for i in range(2)]+[medium(i,True)[:,::-1] for i in range(2)]
def encode(a):
    assert a.shape==(21,12) and a.max()<4
    return (a.reshape(-1,4)@[64,16,4,1]).astype('uint8').tobytes()+bytes(1)
def install(T):
    data=[encode(p) for p in frames()]
    T['courier']=b''.join(encode(courier(p)) for p in range(4))
    T['closepeds']=b''.join(data[:16])
    T['smallpeds']=b''.join(data[16:])

def courier(p):
    # The player's silhouette is seen from behind. A pale ponytail,
    # diagonal strap and twin stripe make the driver easy to find.
    a=blank()
    h=p%2
    feet=[['..wwwkw..','..wwkwk..','..wk.ww..','..wk.ww..','..wk..w..','.kwk..w..','.kwk..l..','.ll......'],
          ['..wwww...','..wwkw...','..kwww...','...wk....','...kw....','...kw....','...ww....','...ll....'],
          ['..wkwkw..','..wkwkw..','..wk.ww..','..ww.kw..','..w..kw..','..w..kw..','..l..kw..','.....ll..'],
          ['...wwww..','...wkwk..','...wwkw..','....kw...','....wk...','....wk...','....ww...','....ll...']]
    stamp(a,1,12,feet[p])
    stamp(a,2,5-h,['..kwwk..','.kwwwlk.','.wwwkww.','.wwkwwk.','..kwww..','..wwww..','..kkwk..','..wwww..'])
    if p==0:stamp(a,2,7,['.w....w.','.w....w.','.w....w.','.l....lk'])
    elif p==2:stamp(a,2,7,['.w....w.','.w....w.','.w....w.','kl....l.'])
    else:stamp(a,2,7,['.w....w.','.w....w.','.w....w.','.l....k.','......l.'])
    stamp(a,3,1-h,['..ll..','.lllk.','.lwlk.','..ll..','..wk..'])
    stamp(a,3 if p!=2 else 4,4-h,['.l.','kl.','lk.','.k.'])
    return a
