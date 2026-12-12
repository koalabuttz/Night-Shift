"""The near car uses four consecutive sprites in a permanent five-view atlas.
Switch only a verified whole quartet. All dynamic silhouette masks stay native."""
def inject(src,T,D):
    # A 6-bit signed value suffices for the bounded +/-28 chase lag.
    pose=[];drift=[]
    for n in range(64):
        d=n if n<32 else n-64
        mag=abs(d)
        side=(1 if d>0 else -1)
        step=side*((mag>=7)+(mag>=22))
        pose.append(128+4*(step%5))
        drift.append((side*min(6,max(0,(mag-3)//4)))%256)
    T['steerart']=bytes(pose)
    T['steersway']=bytes(drift)
    def replace(old,new):
        nonlocal src
        assert src.count(old)==1,old
        src=src.replace(old,new)
    # Keep the old snapshot for wall clipping and the nearest-car pose.
    # The display interrupt owns only the four verified car slots, wherever the depth sort placed them.
    replace(' lda yaw\n jmp carangle',' lda syaw\n jmp carangle')
    replace(' jsr physics\n jmp irqdone',' jsr physics\n jsr pulseTick\n jmp irqdone')
    replace(' beq regularpair\n lda #1',' beq regularpair\n ldy outcount\n sty pulseArmSlot+1\n lda #1')
    replace('postactors:\n ldx #7','postactors:\n php\n sei\n ldx #7')
    replace(' sta $d015\n lda fastpass',' sta $d015\n jsr pulseArm\n lda fastpass')
    replace('keeppage:\n lda spritepage','keeppage:\n plp\n lda spritepage')
    replace(' jsr ledger\n',' jsr pulseOff\n jsr ledger\n')
    replace('diskjob:\n sta action','diskjob:\n sta action\n jsr pulseOff')
    replace('archiveend:', '''pulseOff:
 lda #255
 sta pulseRide+1
 rts
pulseArm:
 jsr pulseOff
 lda finepage
 beq pulseExit
pulseArmSlot: ldx #0
 cpx #5
 bcs pulseExit
 stx pulseSlot+1
 lda fxpos,x
 cmp #6
 bcc pulseExit
 cmp #178
 bcs pulseExit
 sta pulseBase+1
 ; Only the near car owns pointers $80..$93. If either pair
 ; requires wall clipping its pointer instead names a scratch slot.
 lda fptr,x
 sec
 sbc #128
 cmp #20
 bcs pulseExit
 and #3
 bne pulseExit
 lda fptr,x
 clc
 adc #2
 cmp fptr+2,x
 bne pulseExit
 lda sride
 sta pulseRide+1
 lda #255
 sta pulseLast+1
 jmp pulseTick
pulseExit:
 rts
archiveend:''')
    replace('bookend:', '''pulseTick:
 lda ride
 bmi pulseSkip
pulseRide: cmp #255
 bne pulseSkip
 lda yaw
 sec
 sbc cyaw
 and #63
pulseLast: cmp #255
 beq pulseSkip
 sta pulseLast+1
 tax
pulseSlot: ldy #0
 lda steerart,x
 sta $43f8,y
 sta $47f8,y
 clc
 adc #1
 sta $43f9,y
 sta $47f9,y
 adc #1
 sta $43fa,y
 sta $47fa,y
 adc #1
 sta $43fb,y
 sta $47fb,y
 tya
 asl
 tay
 lda steersway,x
 clc
pulseBase: adc #0
 sta $d000,y
 clc
 adc #24
 sta $d002,y
 adc #24
 sta $d004,y
 adc #24
 sta $d006,y
pulseSkip:
 rts
bookend:''')
    return src
