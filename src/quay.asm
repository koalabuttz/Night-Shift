deckstart:
 ldx column
qreadx: lda $ffff,x
 sta qx
qready: lda $ffff,x
 sta qy
 ldy depth
 lda minscale,y
 sta qlimit
 lda #255
 sta qpeak
 sta qhit
 sta qdx
 ; Find the first longitudinal face in this ray's direction.
 lda camy
 cmp #92
 bcc qsouth
 cmp #109
 bcs qnorth
 lda stepy
 bmi qsmall
 lda #108
 sec
 sbc camy
 jmp qinside
qsmall:
 lda camy
 sec
 sbc #92
qinside:
 ldx #0
 stx qside
 jmp qtestgap
qsouth:
 ldx stepy
 bmi qskip
 lda #92
 sec
 sbc camy
 jmp qoutside
qnorth:
 ldx stepy
 bpl qskip
 lda camy
 sec
 sbc #108
qoutside:
 ldx #1
 stx qside
qtestgap:
 tay
 lda qy
 sec
 sbc loggap,y
 bcc qnoplane
 cmp qlimit
 bcc qnoplane
 sta qgain
 sta qscale
 lda qx
 sec
 sbc qgain
 bcs qdelta
 lda #0
 beq qfound
qdelta:
 tax
 lda pow2,x
 cmp #80
 bcs qnoplane
qfound:
 sta qdx
 ldx stepx
 bmi qminus
 clc
 adc camx
 jmp qgotx
qminus:
 lda camx
 sec
 sbc qdx
qgotx:
 cmp #48
 bcc qnoplane
 cmp #83
 bcs qnoplane
 sta qhit
 jmp qslope
qskip:
 rts
qnoplane:
 lda qside
 bne qskip
 jmp qsilhouette
 ; Elevation measured in thirds of one world unit. On an incline
 ; z(x)=z(camera)+slope*dx. In projection, dx*gain is just |rayX|.
 ; This prevents the visible steps caused by rounding a world x first.
qslope:
 ldx qgain
 lda qudistance,x
 clc
 adc #1
 ldx column
 sta qclip,x
 lda #76
 sta qedge
 lda qhit
 cmp #63
 bcc qwest
 cmp #68
 bcs qeast
 lda qht
 sec
 sbc #15
 jmp qhavegrade
qwest:
 lda qht
 clc
 adc #48
 sec
 sbc camx
 ldx stepx
 bpl qsubtract
 bmi qadd
qeast:
 lda qht
 clc
 adc camx
 sec
 sbc #82
 ldx stepx
 bmi qsubtract
qadd:
 pha
 ldx qx
 lda #76
 clc
 adc third,x
 sta qedge
 pla
 jmp qhavegrade
qsubtract:
 pha
 ldx qx
 lda #76
 sec
 sbc third,x
 bcs qpositive
 lda #0
qpositive:
 sta qedge
 pla
qhavegrade:
 sta qrise
 jsr qproject
 sta qybase
 lda qrise
 sec
 sbc #4
 jsr qproject
 sta qycap
 jmp qsilhouette
qproject:
 sta qtemp
 cmp #0
 beq qlevel
 jsr absolute
 tax
 lda loggap,x
 clc
 adc qgain
 bcs qhuge
 tax
 lda third,x
 jmp qoffset
qhuge:
 sec
 sbc #51
 bcs qbig
 tax
 lda pow2,x
 jmp qoffset
qbig:
 lda #255
qoffset:
 ldx qtemp
 bmi qdown
 clc
 adc qedge
 bcs qfull
 cmp #208
 bcc qret
qfull:
 lda #208
 rts
qdown:
 sta qtemp
 lda qedge
 sec
 sbc qtemp
 bcs qret
 lda #0
 rts
qlevel:
 lda qedge
qret:
 rts
 ; Test the crest before the wall or rail. At eye level or higher
 ; choose the far lip, otherwise the near lip hides it.
qsilhouette:
 lda qside
 beq qinsidegrade
 jmp qbarrier
qinsidegrade:
 lda stepx
 bmi qfall
 lda #63
 ldx eye
 cpx #5
 bcc qriseeast
 lda #67
qriseeast:
 sec
 sbc camx
 jmp qqtest
qfall:
 lda camx
 ldx eye
 cpx #5
 bcc qrisewest
 sec
 sbc #63
 jmp qqtest
qrisewest:
 sec
 sbc #67
qqtest:
 bcc qbarrier
 beq qbarrier
 cmp qdx
 bcc qnear
 bne qbarrier
qnear:
 tay
 ; Past the breakover angle the downhill lane is in plain view.
 sty qcrest
 lda qht
 sec
 sbc #15
 bcc qhidden
 cmp qcrest
 bcs qbarrier
qhidden:
 lda qx
 sec
 sbc loggap,y
 bcc qbarrier
 cmp qlimit
 bcc qbarrier
 sta qgain
 tax
 lda qudistance,x
 clc
 adc #2
 ldx column
 sta qclip,x
 lda #76
 sta qedge
 lda qht
 sec
 sbc #15
 jsr qproject
 sta qpeak
qbarrier:
 lda qhit
 bmi qsolitary
 ; The rising deck hides the far parapet on approach.
 lda qpeak
 cmp qybase
 bcs qnoclip
 sta qybase
 cmp qycap
 bcc qsolitary
qnoclip:
 lda qybase
 sec
 sbc qycap
 cmp #9
 bcs qnocut
 lda qybase
 sec
 sbc #9
 bcs qsubcap
 lda #0
qsubcap:
 sta qycap
qnocut:
 lda qybase
 jsr qfillroad
 jmp qyes
qsolitary:
 lda qpeak
qfillroad:
 lsr
 lsr
 lsr
 cmp #25
 bcs qempty
 tax
 ldy column
 sta wallfoot,y
 sta lanefloor,y
 cpx curbrow
 bcs qempty
 sta qlead
 lda column
 and #7
 tax
 lda decklight,x
 clc
 adc camx
 and #31
 clc
 adc qlead
 sta qtemp
 ldx curbrow
 sec
 sbc qlead
 clc
 adc curbrow
 tay
 lda qlo,x
 sta qrun+1
 lda qhi,x
 sta qrun+2
 ldx column
qrun:
 jmp $ffff
qempty:
 rts
@quayrows
qyes:
 ldx qhit
 lda reflector-48,x
 sta qkey
 lda #0
 sta qpost
 lda qycap
 clc
 adc #2
 lsr
 lsr
 sta qupper
 lda qybase
 clc
 adc #2
 lsr
 lsr
 sta qlower
 lda qprev
 cmp #255
 beq qrestart
 clc
 adc #1
 cmp column
 bne qrestart
 lda qkey
 cmp qlast
 beq qcohere
 inc qpost
 jmp qcohere
qrestart:
 lda qupper
 sta qpast
 lda qlower
 sta qold
qcohere:
 lda qkey
 sta qlast
 lda column
 sta qprev
 ldx qold
 lda qlower
 jsr qsegment
 sta qtemp
 lda qclamp
 sta qold
 lda qtemp
 adc railshift,y
 sta qlead
 cmp #25
 bcc qstoreline
 lda #24
qstoreline:
 ldx column
 sta lanefloor,x
 lda railheel,y
 sta qtile
 ldx qpast
 lda qupper
 jsr qsegment
 sta qtemp
 lda qclamp
 sta qpast
 lda qtemp
 cmp #25
 bcc qcapok
 rts
qcapok:
 sta qcap
 tax
 lda railjoin,y
 sta qface
 lda railtop,y
 ldy #11
 jsr qwrite
 lda qpost
 beq qsidefill
 ldx qcap
 ldy qscale
 lda pow2,y
 lsr
 lsr
 sta qcrest
qlamp:
 cpx #1
 bcc qsidefill
 dex
 dec qcrest
 bmi qlamphead
 lda revealchars
 ldy #14
 jsr qwrite
 jmp qlamp
qlamphead:
 lda #59
 ldy #15
 jsr qwrite
qsidefill:
 ldx qcap
 lda qface
 beq qfillblue
 inx
 cpx #25
 bcs qdone
 ldy #11
 jsr qwrite
qfillblue:
 inx
 cpx #25
 bcs qdone
 cpx qlead
 bcs qfinish
 lda paving
 ldy #14
 jsr qwrite
 jmp qfillblue
qfinish:
 ldx qlead
 cpx #25
 bcs qdone
 ldy qtile
 lda curbmiddle,y
 ldy #12
 jsr qwrite
 ldy qtile
 lda curbupper,y
 beq qfoot
 cpx #0
 beq qfoot
 dex
 cpx qcap
 bne qover
 inx
 jmp qfoot
qover:
 ldy #12
 jsr qwrite
 inx
qfoot:
 ldy qtile
 lda curblower,y
 beq qreflect
 inx
 cpx #25
 bcs qdone
 ldy #12
 jsr qwrite
qreflect:
 lda qpost
 beq qdone
 inx
 cpx #25
 bcs qdone
 lda qglints
 ldy #15
 jsr qwrite
 inx
 cpx #25
 bcs qdone
 lda qglints+1
 ldy #15
 jsr qwrite
 inx
 cpx #25
 bcs qdone
 lda qglints+2
 ldy #12
 jsr qwrite
qdone:
 rts
qwrite:
 sty qink
 pha
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 ldy column
 pla
 sta (destptr),y
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 lda qink
 sta (destptr),y
 rts

; A = right height in 4-pixel units. X = left height.
; Return the uppermost tile row and the segment index.
qsegment:
 sta qtemp
 stx qgap
 sec
 sbc qgap
 clc
 adc #2
 cmp #5
 bcc qwithin
 bmi qtooearly
 txa
 clc
 adc #2
 sta qtemp
 lda #4
 bne qwithin
qtooearly:
 txa
 sec
 sbc #2
 sta qtemp
 lda #0
qwithin:
 ldy qtemp
 sty qclamp
 asl
 sta qgrade
 cpx qtemp
 bcc qsmaller
 ldx qtemp
qsmaller:
 txa
 and #1
 ora qgrade
 tay
 txa
 lsr
 clc
 rts
