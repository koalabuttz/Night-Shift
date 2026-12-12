"""Compile model-specific profile changes on the four-sprite rear view."""
from PIL import ImageDraw
from coupe import tail
def pack(img):
    px=img.load()
    return bytes(sum(px[12*h+4*b+x,y]<<(6-2*x) for x in range(4)) if y<21 else 0
         for h in range(4) for y in range(22) for b in range(3 if y<21 else 1))
def trim():
    cars=[tail() for _ in range(4)]
    d=ImageDraw.Draw(cars[1])
    d.rectangle((18,0,29,3),1);d.rectangle((19,1,28,2),2)
    for x in range(19,28,2):d.point((x,1),3)
    for x in range(14,35,2): d.point((x,10),1)
    d=ImageDraw.Draw(cars[2])
    d.rectangle((6,0,41,12),1)
    d.rectangle((7,1,40,11),2)
    d.line((8,1,39,1),3)
    for x in [9,25]:
        d.rectangle((x,3,x+13,8),1)
        d.polygon([(x+1,6),(x+3,4),(x+6,4),(x+3,7),(x+1,7)],3)
        d.point((x+12,4),2)
        d.line((x+3,10,x+6,10),1)
    d.line((23,2,23,11),1)
    d=ImageDraw.Draw(cars[3])
    d.rectangle((2,7,45,9),1)
    d.line((3,7,44,7),3)
    d.line((3,8,44,8),2)
    for x in [9,36]:d.line((x,9,x,11),1)
    cars=[pack(c) for c in cars]
    pos=[i for i in range(256) if len(set(c[i] for c in cars))>1]
    print('Rear treatment bytes',len(pos)*5)
    table=[('trimIndex',pos)]+[('trim'+str(i),[c[k] for k in pos]) for i,c in enumerate(cars)]
    return '''restyle:
 ldx ride
 bmi trimreturn
 lda models,x
 cmp painted
 beq trimreturn
 sta painted
 tax
 lda trimlow,x
 sta fetchtrim+1
 lda trimhigh,x
 sta fetchtrim+2
 ldx #'''+str(len(pos)-1)+'''
trimloop:
 ldy trimIndex,x
fetchtrim: lda trim0,x
 sta nearcars,y
 dex
 bpl trimloop
trimreturn:
 rts
trimlow: .byte <trim0,<trim1,<trim2,<trim3
trimhigh: .byte >trim0,>trim1,>trim2,>trim3
'''+''.join(k+': .byte '+','.join(map(str,v))+'\n' for k,v in table)
