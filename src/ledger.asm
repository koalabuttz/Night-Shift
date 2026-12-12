; F1. Use the ROM character screen while the city clock is stopped.
; Copy the live actor page before borrowing $0400. All codes on this
; page are hexadecimal to keep identities and positions lossless.
ledger:
 lda #0
 sta $d015
 sta $d404
 lda #11
 sta $d011
 ldx #0
rosterblank:
 lda $0400,x
 sta $5000,x
 lda #32
 sta $0400,x
 sta $0500,x
 sta $0600,x
 sta $0700,x
 lda #3
 sta $d800,x
 sta $d900,x
 sta $da00,x
 sta $db00,x
 inx
 bne rosterblank
 lda $dd00
 ora #3
 sta $dd00
 lda #$14
 sta $d018
 lda #8
 sta $d016
 lda #<booktext
 sta bookread+1
 lda #>booktext
 sta bookread+2
nexttitle:
 jsr bookread
 beq endtitles
 sta destptr
 jsr bookread
 sta destptr+1
 ldy #0
printtitle:
 jsr bookread
 cmp #255
 beq nexttitle
 sta (destptr),y
 iny
 bne printtitle
bookread:
 lda booktext
 inc bookread+1
 bne readcomplete
 inc bookread+2
readcomplete:
 cmp #0
 rts
endtitles:
 lda #<$0478
 sta recordrow+1
 lda #>$0478
 sta recordrow+2
 lda seedH+$4c00
 sta $b2
 lda seedL+$4c00
 sta $b1
 ldx #7
 lda seedH+$4c00
 jsr digits
 lda seedL+$4c00
 jsr digits
 ldx #19
 lda dayTick+$4c00
 jsr digits
 lda stime
 jsr digits
 ldx #31
 lda greetsH+$4c00
 jsr digits
 lda greetsL+$4c00
 jsr digits
 ldx #0
 stx traffic
 lda #<($0400+7*40)
 sta recordrow+1
 lda #>($0400+7*40)
 sta recordrow+2
bookrow:
 ldx traffic
 cpx acount
 bcc nextperson
 jmp bookready
nextperson:
 inc traffic
 lda akind+$4c00,x
 cmp #3
 bne bookrow
 lda whoL+$4c00,x
 sta identityL
 lda whoH+$4c00,x
 sta identityH
 jsr bookid
 jsr recalled
 ldx #2
 lda identityH
 jsr digits
 lda identityL
 jsr digits
 ldx #9
 lda route
 jsr digits
 ldx #14
 ldy traffic
 lda addressL+$4bff,y
 jsr digits
 inx
 lda addressH+$4bff,y
 jsr digits
 ldx #22
 lda slotH
 jsr digits
 lda slotL
 jsr digits
 ldx #28
 lda appearance
 jsr digits
 ldx #32
 lda appearance
 lsr
 lsr
 lsr
 lsr
 lsr
 lsr
 tay
 lda transport,y
 jsr recordrow
 ldx #37
 lda known
 beq unmet
 lda #42
 jsr recordrow
unmet:
 ldx traffic
 dex
 cpx nearID+$4c00
 bne bookadvance
 ldx #0
 lda #62
 jsr recordrow
bookadvance:
 clc
 lda recordrow+1
 adc #40
 sta recordrow+1
 bcc bookreturn
 inc recordrow+2
bookreturn:
 jmp bookrow
bookready:
 lda #27
 sta $d011
releasef1:
 jsr readkeys
 bne releasef1
exitf1:
 jsr readkeys
 cmp #16
 bne exitf1
 lda #11
 sta $d011
 ldx #0
bookrestore:
 lda $5000,x
 sta $0400,x
 inx
 bne bookrestore
 lda $dd00
 and #254
 sta $dd00
 lda #24
 sta $d016
 lda #1
 sta $d019
 rts
digits:
 pha
 lsr
 lsr
 lsr
 lsr
 jsr digit
 pla
 and #15
digit:
 cmp #10
 bcs letterdigit
 ora #48
 bne recordrow
letterdigit:
 sec
 sbc #9
recordrow:
 sta $0478,x
 inx
 rts

transport: .byte 2,3,22,20
