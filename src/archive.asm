; Press SPACE to wave. F1 pauses and opens the shift book.
; F3 advances twelve game hours. F5 saves, F7 restores.
controls:
 sei
 jsr readkeys
 cmp keylast
 beq keysdone
 sta keylast
 cmp #1
 bne testlist
 jsr greet
 jmp keysdone
testlist:
 cmp #16
 bne testjump
 jsr ledger
 jmp keysdone
testjump:
 cmp #32
 bne teststore
 lda clockH
 eor #128
 sta clockH
 lda #0
 sta waitsteps
 lda #6
 jsr feedback
 jmp keysdone
teststore:
 cmp #64
 beq storegame
 cmp #8
 bne keysdone
storegame:
 jsr diskjob
keysdone:
 cli
 rts
readkeys:
 lda #0
 sta $dc00
 lda #1
 sta $dc02
 lda $dc01
 eor #255
 and #120
 bne keyfound
 lda #128
 sta $dc02
 lda $dc01
 eor #255
 and #16
 beq keyfound
 lda #1
keyfound:
 pha
 lda #0
 sta $dc02
 lda #255
 sta $dc00
 pla
 rts

; Protect the live world until an entire, checked stream has arrived.
; Two 2K scratch spans replace both matrices, sprite caches and staged
; color RAM for the duration of the transfer. No writes to the charset.
diskjob:
 sta action
 lda #0
 sta $d01a
 sta $d015
 sta $d404
 lda #11
 sta $d011
 lda #6
 sta $d020
 ldx #0
bankbackup:
 lda $00,x
 sta $0500,x
 lda $0300,x
 sta $0600,x
 inx
 bne bankbackup
 lda #$37
 sta $01
 jsr $ff8a
 lda #0
 ; Clear the serial output buffer flag after the renderer borrowed ZP.
 sta $94
 ldx #255
 stx $91
 sta $98
 sta $99
 sta $90
 jsr $ff90
 lda #3
 sta $9a
 sta $dd00
 lda #$3f
 sta $dd02
 lda #$ff
 sta $dc02
 sta $dc00
 lda #0
 sta verL
 sta verH
 sta whichfile
 sta filevalid
 sta filevalid+1
 lda #2
 sta diskStatus
scanfiles:
 lda #0
 sta writing
 jsr transfer
 bcs nextfile
 ldx whichfile
 inc filevalid,x
 lda record+4
 cmp verL
 lda record+5
 sbc verH
 bcc nextfile
 lda record+4
 sta verL
 lda record+5
 sta verH
 stx newest
 lda action
 cmp #8
 bne nextfile
 jsr adopt
 lda #5
 sta diskStatus
nextfile:
 inc whichfile
 lda whichfile
 cmp #2
 bcc scanfiles
 lda action
 cmp #8
 beq finishjob
 lda verL
 ora verH
 beq usefirst
 lda newest
 eor #1
usefirst:
 sta whichfile
 tax
 lda filevalid,x
 beq blankfile
 jsr eraseold
blankfile:
 jsr capture
 lda #1
 sta writing
 jsr transfer
 bcs finishjob
 lda sumA
 sta verifyA
 lda sumB
 sta verifyB
 lda #0
 sta writing
 jsr transfer
 bcs finishjob
 lda sumA
 cmp verifyA
 bne finishjob
 lda sumB
 cmp verifyB
 bne finishjob
 lda record+4
 cmp verL
 bne finishjob
 lda record+5
 cmp verH
 bne finishjob
 lda #5
 sta diskStatus
finishjob:
 sei
 lda #$35
 sta $01
 ldx #2
bankrestore:
 lda $0500,x
 sta $00,x
 inx
 bne bankrestore
restorevec:
 lda $0600,x
 sta $0300,x
 inx
 bne restorevec
 lda action
 cmp #8
 bne diskresume
 lda diskStatus
 cmp #5
 bne diskresume
 ldx #13
unpackplayer:
 lda restoreplayer,x
 sta px,x
 dex
 bpl unpackplayer
 lda restoretick
 sta ticks
 lda #0
 sta timer
 sta pressed
 sta lastbutton
diskresume:
 lda #0
 sta $dc02
 sta $dc03
 lda #255
 sta $dc00
 sta cacheart
 sta cacheart+1
 lda #$7f
 sta $dc0d
 sta $dd0d
 lda $dc0d
 lda $dd0d
 lda $dd00
 and #$fc
 ora #2
 sta $dd00
 lda #1
 sta $d019
 sta $d01a
 lda diskStatus
 jsr feedback
 lda #50
 sta statustime
 rts

; Metadata and bitmap. Only the 14 mutable player/traffic bytes, world
; clock, seed, encounter state and greeting count are persisted.
capture:
 ldx #3
magiccopy:
 lda filemagic,x
 sta record,x
 dex
 bpl magiccopy
 inc verL
 bne versionready
 inc verH
versionready:
 lda verL
 sta record+4
 lda verH
 sta record+5
 ldx #13
saveplayer:
 lda $0600,x
 sta record+6,x
 dex
 bpl saveplayer
 lda $0610
 sta record+20
 ldx #11
saveseed:
 lda seedL,x
 sta record+21,x
 dex
 bpl saveseed
 php
 sei
 lda #$34
 sta $01
 ldx #0
stageworld:
@stage
 inx
 bne stageworld
 jmp bankdone
adopt:
 ldx #13
getplayer:
 lda record+6,x
 sta restoreplayer,x
 dex
 bpl getplayer
 lda record+20
 sta restoretick
 ldx #11
getseed:
 lda record+21,x
 sta seedL,x
 dex
 bpl getseed
 php
 sei
 lda #$34
 sta $01
 ldx #0
unstageworld:
@unstage
 inx
 bne unstageworld
bankdone:
 lda #$37
 sta $01
 plp
 rts

; Two sequential files on device 8. Only recycle the older recognized
; slot after the other slot has passed header and checksum validation.
eraseold:
 jsr setletter
 lda #13
 ldx #<scratchname
 ldy #>scratchname
 jsr $ffbd
 lda #15
 ldx #8
 ldy #15
 jsr $ffba
 jsr $ffc0
 lda #15
 jmp $ffc3
setletter:
 lda whichfile
 clc
 adc #65
 sta fileletter
 rts
transfer:
 tsx
 stx diskstack
 lda #0
 sta $90
 sta sumA
 sta sumB
 sta runzero
 jsr setletter
 lda #82
 ldx writing
 beq filemode
 lda #87
filemode:
 sta filetype
 lda #16
 ldx #<filename
 ldy #>filename
 jsr $ffbd
 lda #2
 ldx #8
 ldy #2
 jsr $ffba
 jsr $ffc0
 bcs ioerror
 ldx #2
 lda writing
 beq preparein
 jsr $ffc9
 jmp opened
preparein:
 jsr $ffc6
opened:
 bcs ioerror
 ldx #0
streamhead:
 lda record,x
 jsr exchange
 sta record,x
 inx
 cpx #33
 bcc streamhead
 ldx #3
checkmark:
 lda record,x
 cmp filemagic,x
 bne ioerror
 dex
 bpl checkmark
 lda #$40
 sta diskfrom+2
 sta diskto+2
pagecopy:
 ldx #0
diskfrom: lda $4000,x
 jsr exchange
diskto: sta $4000,x
 inx
 bne diskfrom
 inc diskfrom+2
 lda diskfrom+2
 cmp #$48
 bne copymore
 lda #$54
 sta diskfrom+2
copymore:
 sta diskto+2
 cmp #$5c
 bcc pagecopy
 jsr flushzeros
 lda sumA
 jsr rawbyte
 cmp sumA
 bne ioerror
 lda sumB
 jsr rawbyte
 cmp sumB
 bne ioerror
 lda $90
 and #191
 bne ioerror
 jsr shutdown
 clc
 rts
ioerror:
 ldx diskstack
 txs
 jsr shutdown
 sec
 rts
shutdown:
 jsr $ffcc
 lda #2
 jmp $ffc3

; Zero-run encoding keeps a lightly visited city small on a real drive.
exchange:
 ldy writing
 beq receive
 cmp #0
 beq morezeros
 pha
 jsr flushzeros
 pla
 jsr rawbyte
 jmp summing
morezeros:
 inc runzero
 ldy runzero
 cpy #255
 bne getzero
 jsr flushzeros
 jmp getzero
receive:
 lda runzero
 bne nextzero
 jsr rawbyte
 cmp #0
 bne summing
 jsr rawbyte
 cmp #0
 beq ioerror
 sta runzero
nextzero:
 dec runzero
getzero:
 lda #0
summing:
 pha
 clc
 adc sumA
 sta sumA
 clc
 adc sumB
 sta sumB
 pla
 rts
flushzeros:
 lda runzero
 beq flushed
 ldy writing
 beq ioerror
 lda #0
 jsr rawbyte
 lda runzero
 jsr rawbyte
 lda #0
 sta runzero
flushed:
 rts
rawbyte:
 stx savedcount
 ldx $90
 beq statusok
 jmp ioerror
statusok:
 ldx writing
 beq getvalue
 pha
 jsr $ffd2
 pla
 jmp afterbyte
getvalue:
 jsr $ffcf
afterbyte:
 ldx savedcount
 rts
filemagic: .byte 78,83,67,2
scratchname: .byte 83
filename: .byte 48,58,78,83,67,73,84,89,49,54,75
fileletter: .byte 65
.byte 44,83,44
filetype: .byte 82
archivecodeend:
