; Top row is written to the current back buffer via the row pointers.
dashboard:
 lda rowlo
 sta destptr
 lda rowhi
 sta destptr+1
 ldx sride
 bmi showheat
 ldy #1
 lda #dashwheel
 sta (destptr),y
 lda cardash,x
 sta $5801
 lda sspd
 jsr mag
 sta huddial
 ldy #8
revbar:
 tya
 sec
 sbc #1
 cmp huddial
 bcc litbar
 beq litbar
 lda #dashempty
 sta (destptr),y
 lda #6
 bne writebar
litbar:
 lda #dashrev
 sta (destptr),y
 lda #3
 cpy #7
 bcc writebar
 lda #7
writebar:
 sta $5800,y
 dey
 cpy #1
 bne revbar
 lda sdents,x
 beq showheat
 ldy #10
 lda #dashcrack
 sta (destptr),y
 lda #7
 ldx sride
 cpx #7
 bcs showheat
 lda sdents,x
 cmp #3
 lda #7
 bcc wear
 lda #2
wear:
 sta $5800,y
showheat:
 ldx swanted
 bne stars
 lda sstall
 beq finishhud
 ldx #3
stars:
 ldy #38
starlight:
 lda #dashstar
 sta (destptr),y
 lda #2
 pha
 lda sstall
 beq checkheat
 pla
 bne starok
checkheat:
 pla
 lda sescape
 cmp #180
 bcc cooling
 lda #7
 bne starok
cooling:
 lda #3
starok:
 sta $5800,y
 dey
 dex
 bne starlight
finishhud:
 rts
cardash: .byte 2,7,3,5,4,7,6
carink: .byte 10,7,3,13,4,8,14
