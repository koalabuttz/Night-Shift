"""Express the storefront foot and kerb as parallel world planes."""
def art(T,take):
    T['paving']=bytes([take(['1111']*8)]+[
        take(['1111']*i+['0000']+['1111']*(7-i)) for i in (2,4,6)])
    T['roofedge']=bytes(8)
    def foot(y,slope):
        # Four multicolor samples along a world-space plinth.
        starts=[y+round(slope*(j-1.5)/4) for j in range(4)]
        return take([[0 if i<h-1 else 3 if i==h-1 else 1 for h in starts] for i in range(8)])
    T['baseedge']=bytes(foot(n,d) for d in (0,-3,3) for n in (0,2,4,6))

    T['flush']=bytes(take((['0000']*max(0,n-2)+['1111']*min(n,2)+['2222']+['0000']*8)[:8]) for n in (0,2,4,6))

def emit(src,T,D,ptr):
    # The two lower edges share the normal used for the roof projection.
    # Let r be its projected gain, e the eye and d the gap to the wall.
    # The two elevations are 76+e*r/d and 76+e*r/(d-w), respectively.
    for k in ('elev','elevlo','elevhi','walkgap','roofedge','plinthbank'):
        del T[k]
        ptr.pop(k,None)
    D.update(groundlog=0x08, basegain=0x09,seamgain=0x0a,gridptr=0x24,oldbase=0xfc,grade=0xfd)
    T['groundrise']=bytes(v if v<100 else 255 for v in
                  (round(38+2**(g/32-1)) for g in range(256)))
    T['curbshift']=bytes([2,2,2,2,2,2,6,2,2])
    from math import log2
    T['levelband']=bytes([0]*10+[round(32*log2(8*(r-9))) for r in range(10,25)])
    # For each of four possible camera positions in a paving slab, find
    # the distance to the nearest transverse joint in log depth. The slope
    # comes from the ray normal, keeping the rows in the world as we turn.
    joint=[]
    for phase in range(4):
        for q in range(64,192):
            d=2**(q/32)
            z=4*round((d+phase)/4)-phase
            delta=q-round(32*log2(max(z,1)))
            joint.append(T['paving'][0 if abs(delta)>2 else 1 if delta<0 else 3 if delta>0 else 2])
    T['joints']=bytes(joint)
    ptr['jointlo']=('joints',[128*i for i in range(4)],0)
    ptr['jointhi']=('joints',[128*i for i in range(4)],8)
    T['jointlo']=T['jointhi']=bytes(4)
    i=src.index(' ldx eye\n lda elevlo,x')
    j=src.index(' lda xnorm+1\n sta qreadx+1',i)
    src=src[:i]+''' ldx eye
 lda logheight+12,x
 sta groundlog
 lda #0
 sta oldbase
 lda angle
 clc
 adc #32
 and #192
 sta temp
 and #64
 bne alongavenue
 lda ynorm+1
 sta roadnormal+1
 lda ynorm+2
 sta roadnormal+2
 lda camy
 jmp havephase
alongavenue:
 lda xnorm+1
 sta roadnormal+1
 lda xnorm+2
 sta roadnormal+2
 lda camx
havephase:
 ldx temp
 bpl positiveview
 eor #255
 clc
 adc #1
positiveview:
 and #3
 tax
 lda jointlo,x
 sta gridptr
 lda jointhi,x
 sta gridptr+1
'''+src[j:]
    i=src.index(' lda side\n cmp prevside',src.index('havewallbay:'))
    j=src.index(' jsr drawcolumn',i)
    src=src[:i]+''' jsr projectface
 ldx column
 lda #255
 sta qclip,x
 lda curbrow
 sta lanefloor,x
 lda bot
 sta wallfoot,x
'''+src[j:]
    src=src[:src.index('elevlookup:')]+src[src.index('absolute:'):]
    src=src.replace('gainready:\n sec','gainready:\n sta basegain\n sec')
    src=src.replace('knownscale:\n sta gain\n tax','''knownscale:
 sta gain
 jsr projectground
 ldx gain''')
    src+="""
projectground:
 clc
 adc groundlog
 bcs lostbase
 tax
 lda groundrise,x
 bpl stillbase
lostbase:
 jmp nobase
stillbase:
 tax
 ldy #0
 cmp oldbase
 beq levelbase
 bcs uphill
 ldy #4
 bne levelbase
uphill:
 ldy #8
levelbase:
 sty grade
 sta oldbase
 and #3
 sta basecut
 txa
 lsr
 lsr
 sta bot
 ldx mat
 lda wallgap
 sec
 sbc curbshift,x
 bcc endwalk
 beq endwalk
 tay
 lda basegain
 sec
 sbc loggap,y
 bcs gotground
 lda #0
gotground:
 clc
 adc groundlog
 bcs endwalk
 tax
 lda groundrise,x
 bmi endwalk
 sta curbvalue
 and #3
 sta curbcut
 lda curbvalue
 lsr
 lsr
 sta curbrow
 ldx #8
 lda side
 cmp prevside
 bne blockend
 lda wallgap
 cmp prevdepth
 bne blockend
 lda curbvalue
 sec
 sbc prevcurb
 clc
 adc #8
 cmp #17
 bcs blockend
 tax
 jmp squared
blockend:
 lda #0
 sta grade
squared:
 lda edgeclass,x
 clc
 adc curbcut
 sta curbindex
 lda curbvalue
 sta prevcurb
 lda wallgap
 sta prevdepth
 lda side
 sta prevside
 rts
nobase:
 lda #255
 sta basecut
 lda #24
 sta bot
endwalk:
 lda #255
 sta curbcut
 sta prevside
 lda #8
 sta curbindex
 lda #24
 sta curbrow
 rts
"""
    i=src.index(' ldy mat\n lda plinthbank,y')
    j=src.index('nextpaver:',i)
    src=src[:i]+''' lda grade
 ora basecut
 tay
 lda baseedge,y
 cpx curbrow
 bne floorstyleok
 ldy curbcut
 bmi floorstyleok
 lda flush,y
floorstyleok:
 ldy column
 sta (destptr),y
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 ldy mat
 lda facadeink,y
 ldy column
 sta (destptr),y
 cpx curbrow
 bcc startpaving
 rts
startpaving:
 ldy column
roadnormal: lda $ffff,y
 clc
 adc groundlog
 sta seamgain
nextpaver:
 inx
 cpx curbrow
 bne laystone
 lda curbcut
 bpl lastpaver
laystone:
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 lda seamgain
 sec
 sbc levelband,x
 sec
 sbc #64
 bmi unbroken
 tay
 lda (gridptr),y
 bne putstone
unbroken:
 lda paving
putstone:
 ldy column
 sta (destptr),y
 cpx curbrow
 bcc nextpaver
 rts
'''+src[src.index('lastpaver:'):]
    # Multicolor curb band gets a dedicated local ink.
    src=src.replace(' sta (destptr),y\n ldy curbindex\n lda curbupper,y',""" sta (destptr),y
 jsr finishcurb
 ldy curbindex
 lda curbupper,y""")
    src=src.replace(' sta (destptr),y\nnoabove:', ' sta (destptr),y\n jsr finishcurb\nnoabove:')
    src=src.replace(' sta (destptr),y\nwallend:rts',''' sta (destptr),y
finishcurb:
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 lda #12
 sta (destptr),y
wallend:rts''')
    return src
