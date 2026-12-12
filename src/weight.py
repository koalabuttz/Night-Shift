"""A five-state steering cue for normal turns when the camera follows perfectly."""
def attach(src):
    # The table uses (previous state * 4) + (joy steering bits >> 2).
    nxt=[]
    for prior in range(-2,3):
        for direction in (0,-1,1,0):
            target=direction*2
            new=prior+int(target>prior)-int(target<prior)
            nxt.append(4*(new+2))
    src=src.replace(' jsr driveworld\n inc $01',' jsr driveworld\n jsr steerweight\n inc $01')
    src=src.replace(' sbc cyaw\n and #63\npulseLast:', ' sbc cyaw\n clc\nlean: adc #0\n and #63\npulseLast:')
    src=src.replace('driveend:', '''steerweight:
 lda driving
 beq unweight
 lda slide
 bne unweight
 lda speed
 beq unweight
 bmi unweight
 lda joy
 and #12
 lsr
 lsr
steerphase: ora #8
 tax
 lda steertrans,x
 sta steerphase+1
 ; Keep the six-bit index in range during a sustained skid.
 lda yaw
 sec
 sbc cyaw
 clc
 adc #23
 cmp #47
 bcs zeroassist
 lda steerphase+1
 sec
 sbc #8
 sta lean+1
 rts
unweight:
 lda #8
 sta steerphase+1
zeroassist:
 lda #0
 sta lean+1
 rts
steertrans: .byte '''+','.join(map(str,nxt))+'''
driveend:''')
    assert src.count('lean: adc #0')==1
    return src
