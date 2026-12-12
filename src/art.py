from math import sin,cos,atan,atan2,pi,hypot
from PIL import Image, ImageDraw
import numpy as np
def blob(vals): return bytes(int(v)&255 for v in vals)
def make():
    T={}
    g=np.zeros((16,16),dtype=int)
    for y in range(16):
        for x in range(16):
            if (x in (0,15) or y in (0,15)): g[y,x]=[1,2,3,5][(x//3+y//3)%4]
            elif (x in (1,2,14) and 3<y<12): g[y,x]=[2,1,5][y//3%3]
            elif 5<=x<=10 and 4<=y<=10 and y!=8: g[y,x]=[1,2,3,4,5][(x//2+y//3)%5]
            elif y in (1,14) and 4<=x<=10: g[y,x]=[2,3,1][x//2%3]
    # Two shopfronts share the first block on the left. The green shop opposite
    # has a three-bay frontage and is recessed half a grid cell from the street.
    g[4:6,9:11]=1
    g[6:8,9:11]=2
    g[9:11,9:11]=5
    g[4,14]=2
    g[5:8,14]=0
    g[5:8,15]=6
    g[8:10,14]=1
    g[10:12,14]=2
    T['city']=blob(g.flat)
    H=[0,11,17,23,8,14]
    T['heights']=blob(H)
    dirs=[2*pi*i/256 for i in range(256)]
    for name,vec in [('XX',np.sin(dirs)),('YY',np.cos(dirs))]:
        amp=[round(abs(v)*15) for v in vec]
        T['abs'+name]=blob(amp)
        T['step'+name]=blob((1 if v>=-1e-9 else -1)*(1 if name=='XX' else 16) for v in vec)
    T['gapmul']=blob(i*j for i in range(16) for j in range(9))
    T['muloff']=blob(i*9 for i in range(16))
    T['rayoff']=blob(round(atan((i-19.5)/22)*256/(2*pi)) for i in range(40))
    T['fisheye']=blob(min(127,round(d*cos(atan((i-19.5)/22)))) for i in range(20) for d in range(128))
    T['rangeaxis']=blob(min(127,round(d*15/max(a,1))) for a in range(16) for d in range(128))
    T['elev']=blob(min(79,round(h*22/max(d,1))) for h in range(25) for d in range(128))
    T['sinecam']=blob(round(10*sin(a)) for a in dirs)
    T['sinefoot']=blob(round(7*sin(a)) for a in dirs)
    T['sidestep']=blob(round(4*sin(a)) for a in dirs)
    for name,shift in [('walklo',0),('walkhi',8)]:
        T[name]=blob((round(sin(2*pi*a/64)*v)>>shift) for v in [0,44,74,103,136,170,207,233] for a in range(64))
    # Signed camera basis products. [-127,127] world deltas, one byte per result.
    T['rotprod']=blob(round(sin(2*pi*a/32)*(v if v<128 else v-256)) for a in range(32) for v in range(256))
    # Screen column projection of lateral distance for objects/road paint.
    T['xproj']=blob(min(127,round(22*l/max(d,1))) for d in range(1,97) for l in range(40))
    # Character graphics; 0..63 are copied from character ROM at startup.
    chars=[bytes(8) for _ in range(256)]
    def mc(n,lines):
        assert len(lines)==8
        chars[n]=bytes(sum(int(v)<<(6-2*i) for i,v in enumerate(row)) for row in lines)
    mc(64,['3333']*8);mc(65,['1111']*8);mc(66,['2222']*8);mc(67,['0000']*8)
    # Sky, blue into violet haze and a pale horizon.
    mc(68,['3333','3333','3333','3333','3333','3333','3333','2333'])
    mc(69,['3333','3333','3333','3333','3333','3333','3333','3333'])
    mc(70,['3333','3333','3333','3333','3333','3333','3233','3333'])
    mc(71,['3333','3333','3333','3333','3333','3333','3333','3333'])
    for k in range(8):
        tops=[(k*3+2)%7,(k*3+2)%7,(k*5+4)%8,(k*5+4)%8]
        mc(72+k,[''.join('3' if j<tops[i] else ('2' if (j+i+k)%9==0 else '1') for i in range(4)) for j in range(8)])
    # Asphalt paving, lane marks, raised concrete and red/white barriers.
    mc(80,['1111']*8);mc(81,['1111','1111','1111','1111','1111','1111','1111','1110'])
    mc(82,['1111','1111','1111','1111','1111','1111','1111','0111'])
    mc(83,['1111','1111','1111','1111','1111','1111','1111','1111'])
    mc(84,['1111','1111','1111','1111','1221','1221','1111','1111'])
    mc(85,['1111','1111','1221','1221','1221','1221','1111','1111'])
    mc(86,['2222','2222','2222','2222','2222','2222','2222','2212'])
    mc(87,['2222','2222','2222','2222','2222','2222','2222','2222'])
    mc(88,['3333','3333','2222','1111','1111','1111','1111','1111'])
    mc(89,['1111','1111','1111','1111','2222','2222','3333','3333'])
    # Each material has front and shaded side. 8 patterns: 2 horizontal phases x 4 elevation slices.
    mc(90,['2222','2222','2222','2222','1111','1111','1111','1111'])
    mc(91,['2222','2222','2222','2222','2222','2222','2222','2222'])
    mc(92,['1111','1111','1111','1111','3333','3333','3333','3333'])
    mc(93,['1111','1111','1331','1331','1331','1331','1111','1111'])
    mc(94,['2222','2222','2232','2232','2232','2232','2222','2222'])
    mc(95,['2222','2222','2332','2332','2332','2332','2222','2222'])
    for m in range(5):
        for side in range(2):
            for p in range(2):
                for r in range(4):
                    ma='1' if side else '2';win='3';dark='0'
                    if m==0: pat=['MMMM','M00M','MWWM','MWWM','M00M','MMMM','DDDD','MMMM']
                    elif m==1: pat=['DDDD','MMMM','M00M','MWWM','MWWM','MWWM','MMMM','MMMM']
                    elif m==2: pat=['M00M','MWWM','MWWM','M00M','M00M','MWWM','MWWM','M00M']
                    elif m==3: pat=['MMMM','MDDM','MDDM','MMMM','DDDD','MMMM','MMMM','MMMM']
                    else: pat=['MMMM','DDDD','MWWM','MWWM','MDDM','MMMM','MMMM','DDDD']
                    lines=[]
                    for yy in range(8):
                        a=pat[yy]
                        if r==0 and m!=2: a='MMMM' if yy!=7 else 'DDDD'
                        if r==3 and m==3:a='DMDM'
                        if p==1:a=a[2:]+a[:2]
                        lines.append(a.replace('M',ma).replace('W',win).replace('D',dark))
                    mc(96+m*16+side*8+p*4+r,lines)
    for i in range(4):
        mc(176+i,['2222']*(i*2)+['3333']*(8-i*2))
        mc(180+i,['3333']*(i*2)+['1111']*(8-i*2))
    T['glyphs']=b''.join(chars[64:])
    # Sprite graphics are renders of original low-poly models. Coordinates x/y/z = right/forward/up.
    spritebanks=[];meta=[]
    from vehicles import car,person,street_prop
    def encode(img):
        a=np.array(img);out=[]
        for half in range(img.width//12):
            data=bytearray()
            for row in a:
                for j in range(3):
                    pix=row[half*12+j*4:half*12+j*4+4]
                    data.append(sum(int(q)<<(6-2*k) for k,q in enumerate(pix)))
            data.append(0);out+=data
        return bytes(out)
    for cop in range(2):
        for scale in [1.05,1.8,2.7]:
            for ang in range(16):
                spritebanks.append(encode(car(ang*pi/8,scale,cop)))
    for phase in range(8):
        spritebanks.append(encode(person([.42,.7,1,1][phase//2],phase%2)))
    T['nearcars']=b''.join(encode(car(a*pi/8,2.7,False,wide=True)) for a in (0,1,2,14,15))
    T['props']=b''.join(encode(street_prop(k,far)) for k in (4,5) for far in (True,False))
    # Narrow silhouettes for the pedestrian and street furniture share the unused
    # ends of the four fixed prop frames and two reserved native sprites.
    def narrow(img,left=6):
        arr=np.array(img.crop((left,0,left+12,21)));data=bytearray()
        for row in arr:
            for i in range(0,12,4):data.append(sum(int(q)<<(6-2*j) for j,q in enumerate(row[i:i+4])))
        return bytes(data)+bytes(1)
    pedposes=b''.join(narrow(person(scale,phase)) for scale in (.42,.7,1) for phase in (0,1))
    T['smallpeds']=pedposes
    T['smallprops']=b''.join(narrow(street_prop(k,far).resize((20,21),Image.Resampling.NEAREST),5) for k in (4,5) for far in (True,False))
    T['art']=b''.join(spritebanks)
    return T,g
