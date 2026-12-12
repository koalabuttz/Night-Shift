"""Low-beam ground projection, wall spill and animated practical lights."""
from math import cos,sin,pi
from random import Random

def lamps(T, take):
    # Twin hot spots under the front of the car. This falloff is sampled in
    # screen space. The C64 clips it against the projected curb of each ray.
    def mono(rows):return take([[(v>>q)&3 for q in (6,4,2,0)] for v in rows])
    shine=[mono(bits) for bits in [
        [0,0,0,0,4,0,0,0],
        [0,0,32,0,0,0,3,0],
        [0,17,0,0,48,0,2,0],
        [0,0,0,60,0,0,3,0],
        [0,0,120,0,0,15,0,0],
        [0,96,0,0,0,124,0,0],
        [0,60,0,0,199,0,0,3],
        [0,0,63,0,0,240,0,7],
    ]]
    rng=Random(528)
    rows=[]
    for j,w in enumerate((6,9,8,6)):
        line=[]
        for x in range(-9,9):
            d=abs(x+.5)
            if d>=w:line.append((0,6));continue
            k=abs(d-(4.1-.46*j))
            strong=1.0-(k/4.6)**2-((j-1.4)/2.15)**2
            value=round(6*strong)+rng.randint(-1,1)
            level=max(1,min(7,value))
            line.append((shine[level],1 if level>=6 else 3 if level>=3 else 6))
        rows.extend(line)
    T['beamshape']=bytes(i for i,c in rows)
    T['beamink']=bytes(c for i,c in rows)
    # The chase camera sits ten units behind the car in open space.
    # Project a point twelve world units along its true steering angle.
    centers=[]
    for i in range(64):
        t=2*pi*i/64
        u=10+12*cos(t)
        centers.append(20+round(22*12*sin(t)/u) if u>13 else 100)
    T['headcenter']=bytes(centers)
    T['throw12']=bytes(round(12*sin(i*pi/32))&255 for i in range(80))

def cast(src,T,D):
    T['wallfoot']=bytes(40)
    D.update(lampx=0xf4,lanefloor=0x53c0,beamline=0xf5,lightptr=0x12,
             lightno=0xf7,signbeat=0xf8)
    src=src.replace('geometry:\n','''geometry:
 lda stime
 lsr
 lsr
 and #15
 sta signbeat
 lda #100
 sta lampx
 lda sdrive
 beq lightsset
 lda syaw
 sec
 sbc angle
 lsr
 lsr
 tax
 lda headcenter,x
 sta lampx
lightsset:
''')
    src=src.replace('profileok:\n','''profileok:
 ldx column
 lda curbrow
 sta lanefloor,x
 lda bot
 sta wallfoot,x
''')
    src=src.replace(' lda signink,x\n sta (destptr),y',''' txa
 clc
 adc signbeat
 and #15
 bne normalsign
 lda #1
 bne luminous
normalsign:
 lda signink,x
luminous:
 sta (destptr),y''')
    src=src.replace('roadpaint:\n','roadpaint:\n jsr headlight\n')
    src+='''
headlight:
 lda lampx
 cmp #40
 bcc havebeam
 rts
havebeam:
 ; Project the pool onto the surface twelve units ahead, including the ramp.
 lda syaw
 lsr
 lsr
 tax
 lda throw12+16,x
 clc
 adc sy
 tay
 lda throw12,x
 clc
 adc sx
 tax
 cpx #128
 bcc safex
 ldx sx
safex:
 jsr elevation
 sta objz
 lda #22
 sta objd
 jsr groundy
 lsr
 lsr
 lsr
 sec
 sbc #2
 cmp #21
 bcc startline
 lda #11
startline:
 sta beamline
 lda #0
 sta lightno
beamrow:
 ldx beamline
 lda rowlo,x
 sta destptr
 sta lightptr
 lda rowhi,x
 sta destptr+1
 and #3
 ora #$58
 sta lightptr+1
 lda lampx
 sec
 sbc #9
 tay
 ldx lightno
 txa
 clc
 adc #18
 sta lightno
beamcell:
 cpy #40
 bcs unlitcell
 lda beamshape,x
 beq unlitcell
 lda lanefloor,y
 cmp beamline
 bcs spill
 lda beamshape,x
 sta (destptr),y
 lda beamink,x
 sta (lightptr),y
unlitcell:
 iny
 inx
 cpx lightno
 bne beamcell
 inc beamline
 lda lightno
 cmp #72
 bne beamrow
nolit:
 rts
spill:
 ; Keep a wall's form. Tint glass above the plinth and the plinth itself.
 lda wallfoot,y
 sec
 sbc beamline
 bcc unlitcell
 beq plinth
 cmp #3
 bcs unlitcell
 lda (lightptr),y
 cmp #6
 bne unlitcell
 lda #3
 bne litink
plinth:
 lda (lightptr),y
 cmp #8
 bcc unlitcell
 lda #15
litink:
 sta (lightptr),y
 jmp unlitcell
'''
    return src
