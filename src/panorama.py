from collections import Counter
from PIL import Image, ImageDraw
import numpy as np

def panoramic_tiles(T, codes):
    # One revolution occupies 1024 actual VIC dots. A grayscale mask describes objects in the sky.
    w,h=1024,72
    image=Image.new('L',(w,h),1);d=ImageDraw.Draw(image)
    # The far waterfront is intentionally simple enough to survive character deduplication.
    rng=np.random.default_rng(24)
    x=-9
    while x<w:
        span=int(rng.integers(12,37));roof=int(rng.integers(51,65))
        d.rectangle((x,roof,x+span,71),fill=0)
        if span>24:d.rectangle((x+4,roof-3,x+span-4,roof),fill=0)
        for wx in range(x+3,x+span-2,6):
            for wy in range(roof+3,69,5):
                if rng.integers(4)==0:d.line((wx,wy,wx+1,wy),fill=1)
        x+=span
    for x in (4,295,630,840):
        d.line((x-2,70,x+4,30,x+8,25,x+15,70),fill=0,width=2)
        d.line((x-18,35,x+8,20,x+53,34,x-18,35),fill=0)
        d.line((x-18,36,x+53,35),fill=0)
        for j in range(-14,49,7):
            yy=round(33-max(0,14-abs(j-8)*.47))
            d.line((x+j,34,x+j+3,yy+1,x+j+7,34),fill=0)
        d.line((x+44,35,x+44,47,x+41,47),fill=0)
    for x in (129,485,973):
        d.polygon([(x-11,43),(x-8,39),(x,36),(x+10,40),(x+13,43)],fill=0)
        d.rectangle((x-10,43,x+11,51),fill=0)
        d.line((x-7,52,x-10,68),fill=0,width=2);d.line((x+7,52,x+10,68),fill=0,width=2)
        d.line((x-7,54,x+8,62),fill=0);d.line((x+7,54,x-8,62),fill=0)
    for x in (198,211,559):d.rectangle((x,37,x+4,64),fill=0);d.line((x,41,x+4,41),fill=1)
    # Multicolor tiles provide moonlight against the blue sky. Other sky tiles use single-dot outlines.
    d.ellipse((32,10,47,25),fill=2)
    for x,y in ((37,15),(41,19),(40,21)):d.point((x,y),fill=0)
    for x,y in [(557,12),(1000,19),(286,20),(379,15),(73,17),(830,23),(950,10),(173,18)]:d.point((x,y),fill=2)
    cells=[np.asarray(image.crop((x,y,x+8,y+8))) for y in range(0,h,8) for x in range(0,w,8)]
    def encode(cell,multi):
        if multi:
            row=cell.reshape(8,4,2).max(axis=2)
            vals=np.choose(row,[0,3,2]);return bytes(np.sum(vals*np.array([64,16,4,1]),axis=1).astype('uint8'))
        return bytes(np.packbits(cell>0,axis=1).flatten())
    flags=[bool(np.any(c==2)) for c in cells]
    encoded=[encode(c,m) for c,m in zip(cells,flags)]
    content={};mapping={}
    for m in [True,False]:
        counter=Counter(v for v,f in zip(encoded,flags) if m==f);patterns=sorted(counter,key=counter.get,reverse=True)
        if m:
            selected=list(range(len(patterns)))
        else:
            use=min(len(codes),len(patterns));selected=[0]
            vectors=np.unpackbits(np.array([list(v) for v in patterns],dtype='uint8'),axis=1).astype('float32')
            freq=np.sqrt([counter[v] for v in patterns]);dist=np.sum((vectors-vectors[0])**2,axis=1)
            for _ in range(1,use):
                nxt=int(np.argmax(dist*freq));selected.append(nxt);dist=np.minimum(dist,np.sum((vectors-vectors[nxt])**2,axis=1))
        chosen=[codes.pop(0) for _ in selected]
        for idx,code in zip(selected,chosen):content[code]=patterns[idx]
        for i,p in enumerate(patterns):
            idx=i if m else int(np.argmin(np.sum((vectors[selected]-vectors[i])**2,axis=1)))
            mapping[m,p]=chosen[idx]
    for row in range(9):
        indices=[row*128+(x-20)%128 for x in range(128)]
        T['pano'+str(row)]=bytes(mapping[flags[i],encoded[i]] for i in indices)
        if any(flags[i] for i in indices):
            T['skycolor'+str(row)]=bytes((6 if row<5 else 4)+(8 if flags[i] else 0) for i in indices)
    return content
