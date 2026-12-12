"""Compile lane paint for every possible connection through a dash cell."""

def atlas(T,take):
    # A Bresenham step is either straight or diagonal along its major axis.
    # Bits 1 and 0 describe the incoming and outgoing steps respectively.
    # The edges meet at a cell midpoint or corner, the center stays fixed.
    def tile(state):
        v,mirror,reverse=state&16,state&8,state&4
        left,right=state&2,state&1
        if reverse:left,right=right,left
        data=[0]*8
        for x in range(8):
            edge = x if (left if x<4 else right) else 3 if x<4 else 4
            for y in (edge, edge+1 if x<4 else edge-1):
                if mirror:y=7-y
                a,b=(y,x) if v else (x,y)
                data[b] |= 128>>a
        return take([[(v>>q)&3 for q in (6,4,2,0)] for v in data])
    T['lanetiles']=bytes(tile(v) for v in range(32))

def emit(src,D):
    D.update(laneaxis=0xf9,transition=0xfa)
    start=src.index(' ldy #3',src.index('dashdyok:'))
    end=src.index(' lda linedx\n sec\n sbc linedy',start)
    src=src[:start]+''' cmp linedx
 bcc majorx
 ldx #16
 lda linestepy
 jmp majordir
majorx:
 ldx #0
 lda linestepx
majordir:
 bpl checktilt
 txa
 ora #4
 tax
checktilt:
 lda linestepx
 eor linestepy
 bpl gottilt
 txa
 ora #8
 tax
gottilt:
 stx laneaxis
 stx transition
'''+src[end:]
    src=src.replace('dashdraw:\n ldx liney','''dashdraw:
 ; Determine the entry and exit points even when this tile is occluded.
 lda lineerr
 asl
 sta lineerr2
 jsr joinstripe
 ldx liney''').replace('dashstep:\n lda lineerr\n asl\n sta lineerr2','dashstep:\n lda lineerr2')
    src+='''
joinstripe:
 lda laneaxis
 and #16
 bne steepslope
 lda linedx
 sec
 sbc lineerr2
 jmp linkdash
steepslope:
 lda lineerr2
 clc
 adc linedy
linkdash:
 bmi straightline
 inc transition
straightline:
 ldx transition
 lda lanetiles,x
 sta lineglyph
 txa
 and #1
 asl
 ora laneaxis
 sta transition
 rts
'''
    return src
