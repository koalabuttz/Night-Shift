; Only armed by postactors under SEI. Stop before entering the ledger or
; disk service. No shared scratch and no changes to actor positions or masks.
tempoBits: .byte 255,255,252,252,255
tempoArm:
 lda #1
 sta tempoEnabled+1
 lda stime
 lsr
 lsr
 sta tempoPrev+1
 lda sride
 sta tempoCarID+1
 lda fastpass
 bne tempoSample
 lda rowhi
 sta tempoStore+2
 lda #$80
 sta tempoSpeed+1
 ; A car change during geometry must still paint the outgoing meter.
 lda sride
 bmi tempoSample
 cmp ride
 bne tempoOld
 lda speed
 jmp tempoPaint
tempoOld:
 lda sspd
tempoPaint:
 jsr tempoMeter
 jmp tempoSample
tempoTick:
tempoEnabled: lda #0
 beq tempoReturn
 lda ride
 bmi tempoClock
tempoCarID: cmp #255
 bne tempoClock
 lda speed
 jsr tempoMeter
tempoClock:
 ; Gaits and patrol flashes can only cross a phase every fourth step.
 ; A fresh scene always enters tempoSample regardless of the phase.
 lda ticks
 and #3
 beq tempoSample
tempoReturn:
 rts
tempoSample:
 lda ticks
 lsr
 lsr
 tay
 sec
tempoPrev: sbc #0
 and #3
 sta tempoAdd+1
 sty tempoPrev+1
 ldx #7
tempoLoop:
 lda tempoRole,x
 beq tempoNext
 bmi tempoLamp
 cmp #64
 beq tempoFeet
 lda waitsteps
 bne tempoNext
 ; Advance the low one or two bits without carrying into a different
 ; pose bank. Route offsets are multiples of four simulation ticks.
tempoAdd: lda #0
 beq tempoNext
 clc
 adc $43f8,x
 eor $43f8,x
 and tempoRole,x
 eor $43f8,x
 jmp tempoWrite
tempoFeet:
 lda driving
 bne tempoNext
 lda speed
 beq tempoRest
 tya
 and #3
tempoRest:
 ora #$48
tempoWrite:
 sta $43f8,x
 sta $47f8,x
 jmp tempoNext
tempoLamp:
 lda wanted
 beq tempoBlue
 lda ticks
 and #4
 beq tempoBlue
 lda #2
 bne tempoInk
tempoBlue:
 lda #14
tempoInk:
 sta $d027,x
 sta $d028,x
tempoNext:
 dex
 bpl tempoLoop
tempoEnd:
 rts

tempoMeter:
tempoSpeed: cmp #$80
 beq tempoMeterDone
 sta tempoSpeed+1
 cmp #128
 bcc tempoAbs
 eor #255
 clc
 adc #1
tempoAbs:
 sta tempoDial+1
 ldy #8
tempoBar:
 tya
 sec
 sbc #1
tempoDial: cmp #0
 bcc tempoLit
 beq tempoLit
 lda #dashempty
 ldx #6
 bne tempoStore
tempoLit:
 lda #dashrev
 ldx #3
 cpy #7
 bcc tempoStore
 ldx #7
tempoStore: sta $4000,y
 txa
 sta $d800,y
 dey
 cpy #1
 bne tempoBar
tempoMeterDone:
 rts
