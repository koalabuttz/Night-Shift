"""Compose one 1024-dot panorama, dictionary-compress the distant buildings
and retain the exact silhouette of the sun. Each tile uses a single local ink."""
import numpy as np
from random import Random
from collections import Counter

def sky(T,glyphs,codes):
    rng=Random(1576)
    tiles=np.zeros((9,128,8,4),dtype=int)
    ink=np.full((9,128),4,dtype=int)
    special=set()
    def put(j,col,x):
        k=col%128
        tiles[j,k]=np.array([[int(p) for p in row] for row in x.split()])
    # A stepped indigo, violet and coral sky. The little bands of cloud cross
    # the tile boundaries. The stars are drawn with single-dot characters.
    for col in range(128):
        put(0,col,"0000 0000 0000 0000 0000 0000 0000 0000")
        put(1,col,"0000 0000 0000 1010 0000 0101 1111 1111")
        put(2,col,"1111 1111 1111 1111 1111 1111 1111 1111")
        put(3,col,"1111 1313 1111 3131 1313 3333 3131 3333")
        put(4,col,"3333 3333 3333 3333 3333 3333 3333 3333")
        put(5,col,"3333 3333 2323 3333 3232 2222 3232 2222")
        put(6,col,"2222 2222 2222 2222 2222 2222 2222 2222")
        put(7,col,"2222 2222 2222 2222 2222 2222 2222 2222")
        put(8,col,"2222 2222 2222 2222 2222 2222 2222 2222")
        for j in range(2):
            if rng.random()<.26:
                tiles[j,col,rng.choice((1,2,3)),rng.choice((1,3))]=3
                ink[j,col]=rng.choice((7,3,4,4))
    for j,y in [(2,1),(2,4),(3,2),(4,2),(4,6),(5,1)]:
        for _ in range(5):
            start=rng.randrange(128)
            for dx in range(rng.randrange(2,10)):
                tiles[j,(start+dx)%128,y,:]=3 if j<4 else 2
    # A single low striped disk. In cells sharing the limb use plain blue
    # outside its top and rose around its foot, leaving ink 3 for the sun.
    for j in range(6):
        for k in range(17,23):
            y,x=np.indices((8,4))
            h=j*8+y
            area=((k*4+x-79.5)*2)**2+(h-23.5)**2<20.2**2
            if not area.any():continue
            special.add((j,k))
            cel=tiles[j,k]
            cel[cel==3]=1
            # A smooth transition beneath the lower rim uses the shared
            # rose channel. No colour-cell rectangle around the sun.
            if j==4:
                cel[:,:]=1
                cel[1,::2]=2
                cel[2,1::2]=2
                cel[3::2]=2
                cel[5:]=2
            if j==5:cel[:,:]=2
            cel[area]=3
            ink[j,k]=7
            for row in (21,26,30,33,36,38,40,41,43,44,45):
                cel[area&(h==row)]=2 if row<=30 else 1
    for j in (3,4):
        for k in [14,15,16,23,24,25]:
            if (j,k) in special:continue
            if j==3:
                tiles[j,k]=1
                tiles[j,k,6,::2]=3
                tiles[j,k,7,1::2]=3
            else:
                tiles[j,k,:]=3
                tiles[j,k,1,::2]=2
                tiles[j,k,2,1::2]=2
                tiles[j,k,3::2]=2
                tiles[j,k,5:]=2
    # Skyline, towers and antennas. Repeated motifs keep the atlas small.
    for k in range(128):
        for j in (6,7,8):
            ink[j,k]=rng.choice((7,4,4,3))
            tiles[j,k]=0
            if j==6:
                tiles[j,k,:rng.choice((0,2,4,7,8))]=2
                continue
            if rng.random()<.5:
                tiles[j,k,2,1:3]=1
                tiles[j,k,5,1:3]=3
    x=-2
    while x<126:
        width=rng.choice([1,1,2,2,3,4])
        roof=rng.choice([3,4,4,5,5])
        if x<25 and x+width>15:roof=6
        for i in range(width):
            k=(x+i)%128
            for j in range(roof,8):
                tiles[j,k]=0
                ink[j,k]=4
                if i==0:tiles[j,k,:,0]=1
                if j==roof:
                    if width>1:tiles[j,k,1,:]=2
                    if width==1:tiles[j,k,1:3,2]=2
                if j>roof:
                    if i==0 or rng.random()<.4:
                        tiles[j,k,2,2]=2
                        tiles[j,k,5,2]=1
                    else:
                        tiles[j,k,3,1:]=1
        x+=width+rng.choice((0,1,1,2))
    for col in (12,30,49,73,99,122):
        for j in (3,4,5,6):
            put(j,col,"0100 0100 0100 0100 0100 0100 0100 0100")
            tiles[j,col,2,2]=2
            tiles[j,col,5,2]=2
        put(2,col,"1131 1101 1101 1101 1101 1000 1000 0000")
        ink[2,col]=7
        for j in range(2,5):special.add((j,col))
    # Preserve designated motifs and frequent patterns first. Fill the
    # remaining slots by farthest-first sampling in the tile's pixel space.
    patterns=[bytes(int(sum(p<<q for p,q in zip(r,(6,4,2,0)) )) for r in c) for c in tiles.reshape(-1,8,4)]
    counts=Counter(patterns)
    items=sorted(counts,key=lambda a:(-counts[a],a))
    chosen=sorted(set(items.index(patterns[a*128+b]) for a,b in special)|set(range(13)))
    digits=np.array([[(v>>q)&3 for v in tile for q in (6,4,2,0)] for tile in items])
    dif=(digits[:,None,:]!=digits[None,:,:]).sum(axis=2)
    while len(chosen)<min(len(items),len(codes)):
        chosen.append(int(np.argmax(np.min(dif[:,chosen],axis=1)*np.sqrt([counts[a] for a in items]))))
    # Share exact bitmaps with the pavement, reserving the lamp and sun.
    have={bytes(glyphs[k*8:k*8+8]):k for k in range(1,192) if k not in codes and k not in T["hudcells"] and k not in (59,84)}
    while sum(items[t] not in have for t in chosen)>len(codes):
        keep=set(items.index(patterns[y*128+x]) for y in range(6) for x in range(17,23))
        remove=min((i for i in chosen if i not in keep and items[i] not in have),
             key=lambda i:counts[items[i]]*min(dif[i,k] for k in chosen if i!=k))
        chosen.remove(remove)
    print('Sky dictionary' ,len(chosen),'with',sum(items[t] in have for t in chosen),'shared tiles')
    assert sum(items[t] not in have for t in chosen)<=len(codes)
    ids=[have[t] if t in have else codes.pop(0) for t in (items[u] for u in chosen)]
    for i,n in zip(chosen,ids):glyphs[n*8:n*8+8]=items[i]
    mapping={v:ids[np.argmin(dif[idx,chosen])] for idx,v in enumerate(items)}
    for j in range(9):
        T['pano'+str(j)]=bytes(mapping[patterns[j*128+x%128]] for x in range(128))
        T['skycolor'+str(j)]=bytes(int(ink[j,x%128])+8 for x in range(128))
