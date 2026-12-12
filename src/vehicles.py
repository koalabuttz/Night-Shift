from math import cos,sin
from PIL import Image,ImageDraw
import numpy as np

def car(angle,scale,cop,wide=False):
    # Shape is built at twice the native sampling rate, then sampled on the actual sprite pixel grid.
    S=4;width=48 if wide else 24;im=Image.new('P',(width*S,21*S));d=ImageDraw.Draw(im);ca,sa=cos(angle),sin(angle)
    def world(p):
        x,y,z=p
        return (x*ca+y*sa,-x*sa+y*ca,z)
    def project(p):
        x,y,z=world(p)
        return (round(S*(11.8+x*scale)*(2 if wide else 1)),round(S*(17.0-y*scale*.48-z*scale*1.45)))
    faces=[]
    def face(pts,c,bias=0):
        faces.append((sum(world(p)[1]-.48*p[2] for p in pts)/len(pts)+bias,pts,c))
    def plate(x1,x2,y,z1,z2,c):
        face([(x1,y,z1),(x2,y,z1),(x2,y,z2),(x1,y,z2)],c,-.10)
    def ring(x,y0,y1,z):
        return [(-x+.38,y0,z),(x-.38,y0,z),(x,y0+.48,z),(x,y1-.42,z),(x-.35,y1,z),(-x+.35,y1,z),(-x,y1-.42,z),(-x,y0+.48,z)]
    def shell(r,q,cols):
        for j in range(8):
            k=(j+1)%8;face([r[j],r[k],q[k],q[j]],cols[j])
    shadow=[(-2.84,-3.15,0),(-1.95,-3.92,0),(1.95,-3.92,0),(2.7,-3.1,0),(2.7,2.6,0),(1.6,3.4,0),(-1.9,3.4,0),(-2.8,2.7,0)]
    d.polygon([project(v) for v in shadow],fill=1)
    lo=ring(2.72,-3.72,3.48,.40);belt=ring(2.81,-3.8,3.6,1.33);sill=ring(2.63,-3.62,3.40,1.69)
    shell(lo,belt,[1,2,2,2,1,2,2,2]);shell(belt,sill,[2,2,2,2,2,2,2,2]);face(sill,3 if cop else 2)
    # A sloped rear screen and a longer hood make the parked coupe readable from the side.
    low=[(-2.25,-2.08,1.73),(2.25,-2.08,1.73),(2.16,1.70,1.73),(-2.16,1.70,1.73)]
    high=[(-1.60,-1.25,3.06),(1.60,-1.25,3.06),(1.57,.52,2.99),(-1.57,.52,2.99)]
    for j in range(4):
        k=(j+1)%4;face([low[j],low[k],high[k],high[j]],1,-.16)
    face(high,3 if cop else 2,-.22)
    def glass(xa,xb,near,far,z0,z1):
        face([(xa,near,z0),(xb,near,z0),(xb*.74,far,z1),(xa*.74,far,z1)],3,-.28)
    glass(-1.88,-.78,-2.11,-1.30,1.9,2.89)
    glass(-1.94,-.32,1.73,.60,1.9,2.87)
    for sign in (-1,1):
        face([(2.29*sign,-1.88,1.86),(2.25*sign,-.18,1.84),(1.65*sign,-.22,2.88),(1.69*sign,-1.20,2.88)],3 if cop else 1,-.25)
        face([(2.23*sign,.08,1.86),(2.18*sign,1.43,1.86),(1.66*sign,.43,2.84),(1.66*sign,.07,2.85)],3,-.24)
        for cy in (-2.29,2.12):
            x=2.85*sign
            shape=[(x,cy-.65,.45),(x,cy-.63,1.0),(x,cy-.38,1.21),(x,cy+.40,1.21),(x,cy+.63,.95),(x,cy+.62,.40)]
            face(shape,1,-.31)
            face([(x,cy-.22,.62),(x,cy+.24,.62),(x,cy+.22,.92),(x,cy-.21,.92)],3,-.36)
    # Chrome bumper, dark lamp housing and separated tail lamps.
    plate(-2.36,2.36,-3.84,.55,.70,3);plate(-2.33,2.33,-3.85,1.00,1.44,1)
    for a,b in ((-2.19,-1.29),(1.29,2.19)):
        plate(a,b,-3.91,1.09,1.36,2);plate(a,b,3.66,.92,1.43,3)
    plate(-.46,.46,-3.92,.80,1.11,3);plate(-1.05,1.05,3.68,.68,1.04,1)
    if cop:
        face([(-1.32,-.4,3.12),(1.32,-.4,3.12),(1.32,.15,3.12),(-1.32,.15,3.12)],2,-2)
        face([(-1.32,-.4,3.58),(-.10,-.4,3.58),(-.10,.15,3.58),(-1.32,.15,3.58)],3,-2.1)
    for _,p,c in sorted(faces,key=lambda f:-f[0]):d.polygon([project(v) for v in p],fill=c)
    img=im.resize((width,21),Image.Resampling.NEAREST)
    if wide and abs(ca-1)<.001:
        img=Image.new('P',(48,21));d=ImageDraw.Draw(img)
        # 48 independently colored samples across the near car. The outline, glass
        # and tail panel are drawn directly on this grid, including the plate recess.
        d.ellipse((4,16,43,20),fill=1)
        d.rounded_rectangle((4,13,10,19),radius=2,fill=1)
        d.rounded_rectangle((36,13,42,19),radius=2,fill=1)
        d.polygon([(3,15),(3,11),(6,9),(10,8),(15,3),(31,3),(37,8),(42,9),(44,12),(44,16),(41,18),(6,18)],fill=1)
        d.polygon([(4,14),(4,11),(9,9),(12,8),(16,3),(30,3),(35,7),(38,9),(42,10),(43,12),(42,16),(6,16)],fill=2)
        d.line((17,3,29,3),fill=3)
        d.polygon([(12,8),(16,4),(30,4),(35,8)],fill=1)
        d.polygon([(15,7),(18,4),(23,4),(20,7)],fill=3)
        d.line((27,4,24,7),fill=3);d.line((12,8,35,8),fill=3)
        d.line((5,10,12,9,34,9,41,10),fill=1)
        d.rectangle((5,12,42,14),fill=1)
        for a in (7,11,33,37):
            d.rectangle((a,12,a+2,13),fill=2);d.point((a,12),fill=3)
        d.rectangle((21,13,26,14),fill=3);d.line((23,13,24,13),fill=1)
        d.line((6,15,13,15),fill=3);d.line((34,15,41,15),fill=3)
        d.line((8,17,40,17),fill=1);d.line((13,16,32,16),fill=2)
        return img
    if abs(ca-1)<.001 and scale>2:
        rows=['......aaaaaaaaaa......','.....abbkbbbbkkba.....','....abbkkbbbbkkkba....','...akkkkkkkkkkkkkka...','..aaaaaaaaaaaaaaaaaa..',
              '.aaabaaaaaaaaaaaabaaa.','.akkkkkkkkkkkkkkkkkka.','.abaakkkkbbkkkkaaabba.','.aaaaaaaabbaaaaaaaaaa.','.kkbbbbbbbbbbbbbbbbkk.','..kkkaaaaaaaaaaaakkk..','..kkk............kkk..']
        for y,row in enumerate(rows,6):
            for x,v in enumerate(row,1):
                img.putpixel((x,y),{'.':0,'a':2,'b':3,'k':1}[v])
        if cop:ImageDraw.Draw(img).rectangle((8,4,15,5),fill=3)
    return img

def person(scale,step):
    im=Image.new('P',(24,21));d=ImageDraw.Draw(im)
    # Rear view of a short jacket, contrasting collar, trousers and shoes.
    rows=['....KKK.....','...KKKKK....','...KKKCW....','...KCCWK....',
          '....KKK.....','..KKWWKKK...','..KCCCCCWK..','..KCKCCKCK..',
          '..WCWCCKCK..','..KCKCCKWW..','..KKWCCKKK..','..WKCCCCK...','...KKKKK....',
          '...KCKCK....','...KCKCK....','...KWKKCK...','...KKKKWK...','..KWWKKKK...','......KWWK..']
    for y,line in enumerate(rows,1):
        for x,c in enumerate(line,6):
            if c!='.':
                dx=(1 if x<11 else -1) if step and y>15 else 0
                im.putpixel((x+dx,y),'.KCW'.index(c))
    if scale==1:return im
    size=(round(24*scale),round(21*scale));small=im.resize(size,Image.Resampling.NEAREST)
    out=Image.new('P',(24,21));out.paste(small,((24-size[0])//2,round(18*(1-scale))));return out

def street_prop(kind,far):
    im=Image.new('P',(24,21));d=ImageDraw.Draw(im)
    if kind==4:
        d.line((11,20,11,5),fill=1,width=3);d.line((12,5,12,19),fill=2);d.line((12,6,15,2),fill=3);d.line((15,2,19,2),fill=3)
        d.line((15,3,19,3),fill=2);d.line((17,1,17,5),fill=3);d.point((20,3),fill=3);d.line((10,20,14,20),fill=1)
    else:
        d.rectangle((11,10,12,20),fill=1);d.line((12,12,12,20),fill=3)
        d.polygon([(5,5),(7,3),(17,3),(19,5),(19,11),(17,13),(6,13),(4,10)],fill=1)
        d.rectangle((6,5,17,11),fill=2)
        d.polygon([(6,8),(10,5),(10,7),(16,7),(16,9),(10,9),(10,11)],fill=1)
    if far:
        sm=im.resize((15,13),Image.Resampling.NEAREST);im=Image.new('P',(24,21));im.paste(sm,(4,8))
    return im
