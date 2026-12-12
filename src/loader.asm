.org $0801
.byte $0b,$08,$0a,$00,$9e,$32,$30,$36,$31,0,0,0
boot:
 sei
 cld
 lda #$7f
 sta $dc0d
 sta $dd0d
 lda #0
 sta $d01a
 sta $d015
 sta $d020
 lda #$0b
 sta $d011
 lda #$34
 sta $01
 lda #<packedend
 sta $02
 lda #>packedend
 sta $03
 lda #<last
 sta $04
 lda #>last
 sta $05
 ldy #0
token:
 jsr get
 beq launch
 bmi match
 cmp #64
 bcs nearby
 tax
literal:
 jsr get
 jsr put
 dex
 bne literal
 jmp token
nearby:
 ; Six payload bits. Eight lengths and eight high distance values.
 tax
 and #7
 sta $09
 txa
 lsr
 lsr
 lsr
 sec
 sbc #5
 tax
 jsr get
 sta $08
 jmp copymatch
match:
 and #127
 clc
 adc #3
 tax
 jsr get
 sta $08
 jsr get
 sta $09
copymatch:
 lda $04
 clc
 adc $08
 sta $06
 lda $05
 adc $09
 sta $07
matchloop:
 lda ($06),y
 jsr put
 lda $06
 bne matchdec
 dec $07
matchdec: dec $06
 dex
 bne matchloop
 jmp token
get:
 lda ($02),y
 pha
 lda $02
 bne getdec
 dec $03
getdec: dec $02
 pla
 rts
put:
 sta ($04),y
 lda $04
 bne putdec
 dec $05
putdec: dec $04
 rts
launch:
 lda #$35
 sta $01
 jmp $1000
