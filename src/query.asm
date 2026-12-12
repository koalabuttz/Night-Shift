; Inverse identity function for the directory and the single-ID query.
; Inputs identityL/H, seedL/H. Result includes route, slot and profile.
identify:
 lda seedL
 sta $b1
 lda seedH
 sta $b2
bookid:
 ldx identityL
 lda mix,x
 eor identityH
 eor $b2
 and #127
 sta whichpath
 lsr
 lsr
 sta route
 lda whichpath
 and #3
 sta slotH
 lda whichpath
 eor $b2
 tax
 lda mix,x
 eor $b1
 eor identityL
 sta slotL
 lda identityH
 clc
 adc identityL
 tax
 lda mix,x
 sta appearance
 rts
; Independent of camera. Stime + dayTick hold a coherent snapshot.
; activity 0=home, 1=work, 2=walking out, 3=walking home.
lookup:
 jsr identify
 lda #1
 sta inquiry
 lda route
 eor seedL
 tax
 lda mix,x
 and #252
 clc
 adc stime
 sta timeA
 lda dayTick
 adc #0
 sta timeB
 lda slotH
 lsr
 ror
 ror
 and #192
 sta firststep
 lda slotL
 lsr
 lsr
 ora firststep
 sta secondstep
 lda slotL
 lsr
 ror
 ror
 and #192
 sta firststep
 lda timeA
 sec
 sbc firststep
 lsr
 lsr
 sta age
 lda timeA
 cmp firststep
 lda timeB
 sbc secondstep
 sta timeB
 asl
 lda #0
 rol
 sta direction
 lda timeB
 and #127
 bne journeyover
 lda age
 cmp #16
 bcs outofbed
 lda direction
 sta activity
 jmp testmove
outofbed:
 lda direction
 eor #1
 sta activity
testmove:
 jsr traveler
 lda activity
 cmp #2
 bcs lookedup
 jmp doorway
journeyover:
 lda direction
 eor #1
 sta activity
doorway:
 ldx route
 lda activity
 beq outdoor
 lda length,x
outdoor:
 jsr applybend
lookedup:
 lda #0
 sta inquiry
 rts
