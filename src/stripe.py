"""Rasterize nearby road paint in a private set of 24 writable hires characters."""

def atlas(T,take):
    T.pop('lanetiles')
    T['paintbit']=bytes([192,96,48,24,12,6,3,3])
    T['stripeimage']=bytes(24*8)
    T['drain']=bytes(8)
    # Shared cross-street bars. Two adjacent scanlines select the same
    # shape. Keep the other tiles available for perspective dashes.
    T['bars']=bytes(take(['0000']*(2*i)+['3333']*2+['0000']*(6-2*i))
                    for i in range(4))

def emit(src,D):
    # Alias foreground work bytes after the wall pass, away from IRQ scratch.
    D.update(chalk=0xf9,dots=0xfa,startlo=0xb1,starthi=0xb2,startpy=0xb3,
             xpart=0xb4,ypart=0xb5,xerr=0xb6,yerr=0xb7,numsteps=0xb8,
             xstash=0xb9,ystash=0xba,penptr=0x10,requestsize=0xbb,shortened=0xbc,truncated=0xbd)
    src=src.replace('roadpaint:\n','roadpaint:\n lda #0\n sta chalk\n sta shortened\n sta truncated\n')
    src=src.replace(' cmp #35\n bcs singlestamp',' cmp #29\n bcs singlestamp')
    src=src[:src.index('dashsegment:')]+'''dashsegment:
 lda objd
 sta linedepth
 lda objcol
 sta linex
 lda objpx
 sta startlo
 and #7
 sta xpart
 lda objpxhi
 sta starthi
 jsr groundy
 sta startpy
 and #7
 sta ypart
 lda startpy
 lsr
 lsr
 lsr
 sta liney
'''+src[src.index(' ldx pointid',src.index('dashsegment:')):]
    i=src.index('dashprojected:')
    j=src.index('actors:',i)
    src=src[:i]+'''dashprojected:
 ; Keep nine-bit X until subtraction. Use a signed step per axis.
 sec
 lda objpx
 sbc startlo
 sta linedx
 lda objpxhi
 sbc starthi
 bmi reversex
 bne clippedspan
 lda linedx
 bmi clippedspan
 lda #$e8
 ldx #1
 bne pickx
reversex:
 cmp #255
 bne clippedspan
 lda linedx
 bpl clippedspan
 jsr absolute
 bmi clippedspan
 sta linedx
 lda #$ca
 ldx #255
 jmp pickx
clippedspan:
 sec
 rts
pickx:
 sta advancex
 stx linestepx
 jsr groundy
 cmp #200
 bcc rasterend
 ldx startpy
 cpx #200
 bcc rasterend
 clc
 rts
rasterend:
 sec
 sbc startpy
 bcc reversey
 bmi clippedspan
 sta linedy
 lda #$c8
 ldx #1
 bne picky
reversey:
 jsr absolute
 bmi clippedspan
 sta linedy
 lda #$88
 ldx #255
picky:
 sta advancey
 stx linestepy
 lda linedy
 bne slanting
 lda linedx
 cmp #8
 bcc slanting
 jmp crossline
slanting:
 ; A monotone line enters at most |delta column| + |delta row| + 1
 ; distinct characters. Reserve the whole stroke before touching it.
 ; A crowded intersection falls back to the standard distant paint stamp.
 lda objcol
 sec
 sbc linex
 jsr absolute
 sta requestsize
 lda startpy
 clc
 adc linedy
 ldx linestepy
 bpl haveend
 lda startpy
 sec
 sbc linedy
haveend:
 lsr
 lsr
 lsr
 sec
 sbc liney
 jsr absolute
 clc
 adc requestsize
 adc chalk
 cmp #24
 bcc admitstroke
 inc shortened
 sec
 rts
admitstroke:
 lda linedx
 cmp linedy
 bcs majorpicked
 lda linedy
majorpicked:
 sta numsteps
 sta dots
 lsr
 sta xerr
 sta yerr
 ldx xpart
 ldy ypart
 jsr paintcell
 bcc drawdot
 clc
 rts
drawdot:
 lda paintbit,x
 ora (penptr),y
 sta (penptr),y
 dec dots
 bmi linedone
 lda xerr
 clc
 adc linedx
 cmp numsteps
 bcc skipmoveX
 sbc numsteps
advancex: inx
skipmoveX:
 sta xerr
 lda yerr
 clc
 adc linedy
 cmp numsteps
 bcc skipmoveY
 sbc numsteps
advancey: iny
skipmoveY:
 sta yerr
 cpx #8
 bcs newcell
 cpy #8
 bcc drawdot
newcell:
 cpx #8
 bcc samelinecol
 txa
 and #7
 tax
 lda linex
 clc
 adc linestepx
 sta linex
samelinecol:
 cpy #8
 bcc samelinerow
 tya
 and #7
 tay
 lda liney
 clc
 adc linestepy
 sta liney
samelinerow:
 jsr paintcell
 bcc drawdot
linedone:
 clc
 rts
paintcell:
 stx xstash
 sty ystash
 ldx liney
 cpx #25
 bcs divert
 ldy linex
 cpy #40
 bcs divert
 lda wallz,y
 cmp linedepth
 bcc divert
 lda lanefloor,y
 cmp liney
 bcc paintstreet
 lda eye
 cmp #5
 bcc divert
 lda wallfoot,y
 cmp liney
 bcs divert
paintstreet:
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 lda (destptr),y
 cmp #192
 bcc allocate
 cmp #216
 bcs divert
 and #31
 jmp selectpen
allocate:
 lda chalk
 cmp #24
 bcc freeslot
 inc truncated
 sec
 rts
freeslot:
 ora #192
 sta (destptr),y
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 lda #7
 sta (destptr),y
 lda chalk
 inc chalk
selectpen:
 asl
 asl
 asl
 clc
 adc #<stripeimage
 sta penptr
 lda #>stripeimage
 adc #0
 jmp penhigh
divert:
 lda #<drain
 sta penptr
 lda #>drain
penhigh:
 sta penptr+1
 ldx xstash
 ldy ystash
 clc
 rts
crossline:
 ldx liney
 cpx #25
 bcs crossdone
 lda rowlo,x
 sta destptr
 sta penptr
 lda rowhi,x
 sta destptr+1
 and #3
 ora #$58
 sta penptr+1
 lda ypart
 lsr
 tax
 lda bars,x
 sta lineglyph
 ; Round the two extents to the nearest cell centers.
 ldy linex
 lda xpart
 cmp #4
 bcc skipfirst
 iny
skipfirst:
 lda objpx
 and #7
 cmp #4
 lda objcol
 adc #0
 sta endx
 cpy endx
 bcc drawacross
 tya
 ldy endx
 sta endx
drawacross:
 cpy endx
 beq crossdone
 lda wallz,y
 cmp linedepth
 bcc crossnext
 lda lanefloor,y
 cmp liney
 bcs crossnext
 lda lineglyph
 sta (destptr),y
 lda #7
 sta (penptr),y
crossnext:
 iny
 bne drawacross
crossdone:
 clc
 rts
'''+src[j:]
    # Zero only the previously used cells so the next dash can OR into them.
    # The loader initializes the entire staging area to zero before startup.
    code=['ldx chalk','beq paintdone','dex','txa','asl','asl','asl','tax','ldy #0','copydash:']
    for k in range(8):
        code+=['lda stripeimage+'+str(k)+',x','sta $%04x,x'%(0x4e00+k),'tya','sta stripeimage+'+str(k)+',x']
    code+=['txa','sec','sbc #8','tax','bcs copydash','paintdone:']
    src=src.replace('present:\n','present:\n'+'\n'.join(code)+'\n')
    return src
