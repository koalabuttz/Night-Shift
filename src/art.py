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
    def car(angle,size,cop):
        w,h=24,21; img=Image.new('P',(w,h)); d=ImageDraw.Draw(img);ca,sa=cos(angle),sin(angle)
        def vv(p):
            x,y,z=p
            return (x*ca+y*sa,-x*sa+y*ca,z)
        def proj(p):
            x,y,z=vv(p);return (round(11.5+x*size),round(17.5-y*size*.35-z*size*1.5))
        faces=[]
        def face(pts,color):
            faces.append((sum(vv(p)[1]-.28*p[2] for p in pts)/len(pts),pts,color))
        def box(x1,x2,y1,y2,z1,z2,top,front,back,side):
            def ring(z):return [(x1,y1,z),(x2,y1,z),(x2,y2,z),(x1,y2,z)]
            p,q=ring(z1),ring(z2)
            for i,color in enumerate([back,side,front,side]):face([p[i],p[(i+1)%4],q[(i+1)%4],q[i]],color)
            face(q,top)
        # Tires, body shell, glazing and distinct rear/front lamps.
        for x in (-2.1,1.55):
            for cy in (-2.35,2.05):box(x,x+.55,cy-.65,cy+.65,0,.86,1,1,1,1)
        box(-1.95,1.95,-3.6,3.35,.55,1.65,3,2,2,3)
        box(-1.55,1.55,-1.95,1.5,1.65,2.8,3,2,1,1)
        if cop:box(-1.25,1.25,-.6,.1,2.8,3.14,2,2,2,2)
        for x1,x2 in [(-1.8,-.85),(.85,1.8)]:
            face([(x1,-3.66,.97),(x2,-3.66,.97),(x2,-3.66,1.48),(x1,-3.66,1.48)],3 if cop else 2)
            face([(x1,3.4,.98),(x2,3.4,.98),(x2,3.4,1.48),(x1,3.4,1.48)],2)
        for dep,pts,cl in sorted(faces,key=lambda a:-a[0]):d.polygon([proj(p) for p in pts],fill=cl)
        # Rear view parked or under throttle. Hand-pixelled tires, glazing, bumper, lamps and plate.
        if min(angle%(2*pi),2*pi-angle%(2*pi))<.01:
            rows=[
                '000000000000000000000000','000000000000000000000000',
                '000000000000000000000000','000000000000000000000000',
                '000000000000000000000000','000000003333333300000000',
                '000000031222222130000000','000000312221122213000000',
                '000003122211122221300000','000003111111111111300000',
                '000133333333333333331000','000333333333333333333000',
                '000332211111111112233000','000133311122221113331000',
                '000133333311113333331000','000122222222222222221000',
                '000111111111111111111000','000011100000000001110000',
                '000011100000000001110000','000000000000000000000000','000000000000000000000000']
            if cop:rows[4]='000000000332233000000000'
            raw=Image.new('P',(24,21));raw.putdata([int(v) for row in rows for v in row])
            fac=size/2.7; scaled=raw.resize((round(24*fac),round(21*fac)),Image.Resampling.NEAREST)
            img=Image.new('P',(24,21));img.paste(scaled,((24-scaled.width)//2,round(18*(1-fac))))
        return img
    def encode(img):
        a=np.array(img);out=[]
        for half in range(2):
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
        img=Image.new('P',(24,21));d=ImageDraw.Draw(img)
        s=phase%2
        d.rectangle((10,2,13,5),fill=2);d.rectangle((10,2,13,3),fill=1)
        d.polygon([(10,6),(13,6),(14,12),(9,12)],fill=3)
        d.line((9,7,8-s,12+s),fill=2,width=1);d.line((14,7,15+s,13-s),fill=2,width=1)
        d.polygon([(10,12),(12,12),(11-s,19),(9-s,19)],fill=1)
        d.polygon([(12,12),(13,12),(14+s,18+s),(12+s,18+s)],fill=1)
        factor=[.42,.7,1,1][phase//2]
        if factor<1:
            scaled=img.resize((round(24*factor),round(21*factor)),Image.Resampling.NEAREST)
            tmp=Image.new('P',(24,21));tmp.paste(scaled,((24-scaled.width)//2,round(18*(1-factor))));img=tmp
        spritebanks.append(encode(img))
    T['art']=b''.join(spritebanks)
    return T,g
