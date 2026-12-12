"""Native projection of the two North Quay parapets and the road between.
All coordinates in this pass belong to the world. A column can touch a
side plane, a crest, both, or neither. The old discrete floor probes and
their map tables are completely retired.
"""
from math import log2
from pathlib import Path
def emit(T,D,src):
    for k in ('floorx','floory','fdist','groundrow'):
        del T[k]
    for i,k in enumerate(('qx qy qgap qgain qdx qhit qedge qcap qybase qycap qprev qold qpost '
                          'qside qscale qtemp qlimit qkey qtile qlower qupper qgrade qlast '
                          'qpeak qht qrise qcrest qclamp qink qlead qpast qface').split()):
        D[k]=0x90+i
    # Derive the rail faces from the same two inner boundaries used by
    # the v5 map. Reject silent changes to its three-plane profile.
    assert all(T['ramp'][x] == max(0,min(5,(x-47)//3,(82-x)//3)) for x in range(128))
    T['third']=bytes(round(2**(i/32)/3) for i in range(256))
    T['wetdeck']+=T['wetdeck'][:25]
    T['minscale']=bytes(min(255,round(log2(176/max(1,d))*32)) for d in range(128))
    T['qudistance']=bytes(round(176/2**(i/32)) for i in range(256))
    T['qclip']=bytes([255]*40)
    T['reflector']=bytes((i+6)//10 for i in range(48,83))
    # Retire the diagonal warning tile. Its slot becomes a lamp head.
    g=bytearray(T['glyphs'])
    def glyph(n,rows):
        g[8*n:8*n+8]=bytes(int(r,4) for r in rows.split())
    glyph(59,'0110 1331 3333 3333 2222 0110 0010 0010')
    T['glyphs']=bytes(g)
    src=src.replace('@quay',(Path(__file__).with_name('quay.asm')).read_text())
    # The column index stays in X. The same Y register indexes wet
    # asphalt and limits a descending chain of screen writes.
    rows=[]
    for j in reversed(range(25)):
        rows.extend([f'qr{j}:','lda wetdeck,y',f'sta ${0x4400+40*j:04x},x','lda #11',f'sta ${0x5800+40*j:04x},x','dey','cpy qtemp',f'bcc qout{j//6}'])
        if j%6==0:rows.extend([f'bcs qmore{j}',f'qout{j//6}: rts',f'qmore{j}:'])
    rows.append('rts')
    for key,c in [('qlo','<'),('qhi','>')]:
        rows.append(key+': .byte '+','.join(c+'qr'+str(j) for j in range(25)))
    src=src.replace('@quayrows','\n'.join(rows))
    # The wall and rail routines use the same signed camera basis.
    src=src.replace('geometry:\n','''geometry:
 lda xnorm+1
 sta qreadx+1
 lda xnorm+2
 sta qreadx+2
 lda ynorm+1
 sta qready+1
 lda ynorm+2
 sta qready+2
 lda eye
 asl
 adc eye
 sta qht
 lda #255
 sta qprev
 sta qlast
''')
    src=src.replace('dashend:\n jsr project','''dashend:
 ldx objx
 ldy objy
 jsr elevation
 sta objz
 jsr project''')
    src=src.replace('singlestamp:\n jsr groundy','''singlestamp:
 ldx pointid
 lda pzs,x
 sta objz
 jsr groundy''')
    src=src.replace(' lda pzs,x\n sta objz\n lda objd',''' lda pzs,x
 sta objz
 ldy objcol
 lda objd
 cmp qclip,y
 bcc qshowmark
 rts
qshowmark:
 lda objd''')
    return src

def finish(src):
    # Reuse the rotation pages at double or quadruple scale for the lane
    # approaching the grade. The original wall and distance tests remain.
    src=src.replace(' sta objectview+1',' sta objectview+1\n sta qrotate+1').replace(' sta objectview+2',' sta objectview+2\n sta qrotate+2')
    src=src.replace('dashsegment:\n','dashsegment:\n jsr qrefine\n bcc qfineok\n rts\nqfineok:\n')
    src=src.replace('dashprojected:\n','dashprojected:\n jsr qrefine\n bcc qfineend\n rts\nqfineend:\n')
    src=src.replace(' lda lanefloor,y\n cmp liney\n bcc paintstreet',""" lda lanefloor,y
 cmp liney
 bcc paintstreet
 bne qotherlane
 lda qclip,y
 cmp #255
 beq qotherlane
 lda objy
 cmp #100
 beq paintstreet
qotherlane:""")
    src=src.replace(' lda xplo-1,x\n sta tabptr\n lda xphi-1,x\n sta tabptr+1\n lda (tabptr),y\n sta ptemp','qprojectpoint: lda xplo-1,x\n sta tabptr\n lda xphi-1,x\n sta tabptr+1\n lda (tabptr),y\n sta ptemp')
    assert src.count("qprojectpoint:")==1 and "sta qrotate+2" in src
    return src+"""
qrefine:
 lda objy
 cmp #100
 bne qunchanged
 lda objx
 cmp #48
 bcc qunchanged
 cmp #84
 bcs qunchanged
 lda objd
 cmp #29
 bcs qunchanged
 lda angle
 and #63
 beq qunchanged
 lda objx
 sec
 sbc camx
 clc
 adc #16
 cmp #33
 bcs qdouble
 lda objd
 cmp #17
 bcs qdouble
 lda objy
 sec
 sbc camy
 clc
 adc #32
 cmp #65
 bcs qdouble
 lda #2
 bne qrescale
qdouble:
 lda #1
qrescale:
 tax
 lda objx
 pha
 lda objy
 pha
 lda objd
 pha
qgrow:
 lda objx
 sec
 sbc camx
 clc
 adc objx
 sta objx
 lda objy
 sec
 sbc camy
 clc
 adc objy
 sta objy
 asl objd
 dex
 bne qgrow
 lda objd
 sta qtemp
qrotate: jsr rotate0
 pla
 sta objd
 pla
 sta objy
 pla
 sta objx
 lda lateral
 jsr absolute
 cmp #48
 bcs qunchanged
 tay
 ldx qtemp
 jmp qprojectpoint
qunchanged:
 clc
 rts
"""

