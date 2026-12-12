; Render traffic into spare sprite pairs. Keep masks and cache identities
; independent of police/player type so two different cars can coexist.
noavatar:
 lda #1
 sta atype
 lda #3
 ldx finepage
 beq readycars
 lda #2
readycars:
 sta trafficlimit
 lda sdrive
 bne noextra
 inc trafficlimit
noextra:
 lda #0
 sta drawcar
tryfleet:
 ldx drawcar
 cpx sride
 beq skipride
 lda sfleetX,x
 sec
 sbc camx
 clc
 adc #44
 cmp #89
 bcs skipride
 lda sfleetY,x
 sec
 sbc camy
 clc
 adc #44
 cmp #89
 bcs skipride
 lda sfleetX,x
 sta objx
 lda sfleetY,x
 sta objy
 lda sfleetDir,x
 sta adir
 ldy acount
 lda carink,x
 sta outfit,y
 jsr offer
skipride:
 inc drawcar
 lda drawcar
 cmp #7
 bcs fleetok
 lda acount
 cmp trafficlimit
 bcc tryfleet
fleetok:
 jsr residents
