; Processor port always in normal I/O mode at either edge of this call.
invokephysics:
 dec $01
 jsr driveworld
 inc $01
 lda driving
 beq cutmotor
 lda speed
 jsr mag
 tax
 lda rpmlow,x
 sta $d400
 lda rpmhi,x
 ldx ride
 clc
 adc enginekey,x
 sta $d401
 lda #$41
 bne setmotor
cutmotor:
 lda #$40
setmotor:
 sta $d404
 lda #$08
 sta $d40c
 sta $d413
 lda #$b4
 sta $d40d
 sta $d414
 lda impact
 beq quietimpact
 asl
 clc
 adc #5
 sta $d408
 lda #$81
 bne noisegate
quietimpact:
 lda #48
 sta $d408
 lda #$80
 ora slide
noisegate:
 sta $d40b
 lda ticks
 and #8
 clc
 adc #27
 sta $d40f
 lda #$10
 ldx wanted
 beq stopsiren
 ldx proximity
 cpx #48
 bcs stopsiren
 lda #$11
stopsiren:
 sta $d412
 lda statustime
 bne leavestatus
 lda #0
 ldx stall
 bne rededge
 ldx impact
 beq setedge
 cpx #6
 bcc setedge
rededge:
 lda #2
setedge:
 sta $d020
leavestatus:
 rts
mag:
 bpl magnitude
 eor #255
 clc
 adc #1
magnitude:
 rts
rpmlow: .byte 30,124,240,100,192,64,140,212
rpmhi: .byte 1,2,3,2,3,3,4,5
enginekey: .byte 1,0,0,2,1,0,0
