; Dodge away from moving traffic. Test the destination, so a pedestrian
; stays on the original route when a storefront blocks the step.
dodge:
 lda sdrive
 beq stillsafe
 lda sspd
 bmi stillsafe
 cmp #3
 bcc stillsafe
 lda objx
 sec
 sbc sx
 clc
 adc #8
 cmp #17
 bcs stillsafe
 lda objy
 sec
 sbc sy
 clc
 adc #8
 cmp #17
 bcs stillsafe
 lda syaw
 clc
 adc #32
 and #64
 bne evadey
 lda objx
 cmp sx
 lda #2
 bcs stepaside
 lda #$fe
stepaside:
 clc
 adc objx
 sta pushed
 ldx objy
 jsr cell_view
 bne stillsafe
 lda pushed
 sta objx
 inc passgate
 rts
evadey:
 lda objy
 cmp sy
 lda #2
 bcs stepback
 lda #$fe
stepback:
 clc
 adc objy
 sta pushed
 tax
 lda objx
 jsr cell_view
 bne stillsafe
 lda pushed
 sta objy
 inc passgate
stillsafe:
 rts
