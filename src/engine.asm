.org $1000
start:
 sei
 cld
 lda #$35
 sta $01
 lda #$7f
 sta $dc0d
 sta $dd0d
 lda $dc0d
 lda $dd0d
 lda #0
 sta $d01a
 sta $d015
 sta $d020
 sta $d021
 lda #$0b
 sta $d011
 lda $dd02
 ora #3
 sta $dd02
 lda $dd00
 and #$fc
 ora #2
 sta $dd00
 lda #$33
 sta $01
 ldx #0
copyfont:
 lda $d000,x
 sta $4800,x
 lda $d100,x
 sta $4900,x
 inx
 bne copyfont
 lda #$35
 sta $01
 lda #$02
 sta $d018
 lda #$18
 sta $d016
 lda #11
 sta $d022
 lda #12
 sta $d023
 lda #0
 sta $dc02
 sta $dc03
 lda #$ff
 sta $dc00
 ldx #0
clearstates:
 lda #0
 sta $0300,x
 sta $5300,x
 inx
 bne clearstates
 jsr boothud
 lda #255
 sta hudmode
 ldx #3
initcache:
 sta cacheart,x
 dex
 bpl initcache
 lda #$12
 sta backflag
 lda #97
 sta px
 lda #34
 sta py
 lda #1
 sta driving
 lda #92
 sta copx
 lda #83
 sta copyy
 lda #128
 sta copdir
 lda #50
 sta rate
 lda $02a6
 bne paltv
 lda #60
 sta rate
paltv:
 lda #<irq
 sta $fffe
 lda #>irq
 sta $ffff
 lda #<nmi
 sta $fffa
 lda #>nmi
 sta $fffb
 lda #250
 sta $d012
 lda #1
 sta $d019
 sta $d01a
 lda #$0f
 sta $d418
 lda #$08
 sta $d403
 lda #$04
 sta $d405
 lda #$98
 sta $d406
 lda #$41
 sta $d404
 lda #0
 sta $d025
 lda #15
 sta $d026
 lda #$ff
 sta $d01c
 lda #0
 sta $d01b
 cli
mainloop:
 jsr snapshot
 jsr camera
 jsr geometry
 jsr roadpaint
 jsr actors
 jsr hud
 jsr present
 jmp mainloop
nmi:
 rti
irq:
 pha
 txa
 pha
 tya
 pha
 lda #1
 sta $d019
 inc vframes
 lda $dc00
 eor #$ff
 and #31
 sta joy
 and #16
 beq releasebutton
 lda lastbutton
 bne irqtime
 lda #1
 sta pressed
 sta lastbutton
 bne irqtime
releasebutton:
 sta lastbutton
irqtime:
 clc
 lda timer
 adc #25
 cmp rate
 bcc irqsave
 sbc rate
 sta timer
 jsr physics
 jmp irqdone
irqsave:
 sta timer
irqdone:
 pla
 tay
 pla
 tax
 pla
 rti
; Simulation has its own scratch locations and never touches the renderer.
cell_sim:
 ; A = x, X = y. Returns material, zero for a street.
 lsr
 lsr
 lsr
 sta i_cell
 txa
 and #$78
 asl
 ora i_cell
 tax
 lda city,x
 rts
physics:
 inc ticks
 lda pressed
 beq steer
 lda #0
 sta pressed
 jsr usecar
steer:
 lda joy
 and #4
 beq tryright
 lda yaw
 sec
 sbc #5
 sta yaw
tryright:
 lda joy
 and #8
 beq camturn
 lda yaw
 clc
 adc #5
 sta yaw
camturn:
 lda yaw
 sec
 sbc cyaw
 beq camok
 bmi camminus
 cmp #4
 bcc camadd
 lda #3
 bne camadd
camminus:
 cmp #$fd
 bcs camadd
 lda #$fd
camadd:
 clc
 adc cyaw
 sta cyaw
camok:
 lda driving
 bne accelcar
 lda #0
 sta speed
 lda joy
 and #1
 beq walkback
 lda #2
 sta speed
 bne motion
walkback:
 lda joy
 and #2
 beq motion
 lda #$fe
 sta speed
 jmp motion
accelcar:
 lda ticks
 and #3
 bne motion
 lda joy
 and #1
 beq decel
 lda speed
 cmp #7
 beq motion
 inc speed
 jmp motion
decel:
 lda joy
 and #2
 beq coast
 lda speed
 cmp #$fe
 beq motion
 dec speed
 jmp motion
coast:
 lda ticks
 and #7
 bne motion
 lda speed
 beq motion
 bmi upzero
 dec speed
 jmp motion
upzero: inc speed
motion:
 lda speed
 bne longskip0
 jmp simtraffic
longskip0:
 lda yaw
 lsr
 lsr
 tax
 lda speed
 bpl forward
 eor #$ff
 clc
 adc #1
 sta i_tmp
 txa
 eor #32
 tax
 lda i_tmp
forward:
 sta i_tmp
 and #3
 ror
 ror
 ror
 and #$c0
 sta i_off
 lda i_tmp
 lsr
 lsr
 sta i_page
 txa
 ora i_off
 tax
 lda i_page
 beq lowx
 lda walklo+256,x
 sta i_dx
 lda walkhi+256,x
 jmp havex
lowx:
 lda walklo,x
 sta i_dx
 lda walkhi,x
havex: sta i_dxh
 txa
 and #63
 clc
 adc #16
 and #63
 ora i_off
 tax
 lda i_page
 beq lowy
 lda walklo+256,x
 sta i_dy
 lda walkhi+256,x
 jmp havey
lowy:
 lda walklo,x
 sta i_dy
 lda walkhi,x
havey: sta i_dyh
 clc
 lda pfx
 adc i_dx
 sta i_frac
 lda px
 adc i_dxh
 sta i_new
 ldx i_dxh
 bmi xneg
 clc
 adc #1
 bne xcheck
xneg: sec
 sbc #1
xcheck:
 ldx py
 jsr cell_sim
 bne tryymove
 lda i_new
 sta px
 lda i_frac
 sta pfx
tryymove:
 clc
 lda pfy
 adc i_dy
 sta i_frac
 lda py
 adc i_dyh
 sta i_new
 ldx i_dyh
 bmi yneg
 clc
 adc #1
 bne ycheck
yneg: sec
 sbc #1
ycheck: tax
 lda px
 jsr cell_sim
 bne simtraffic
 lda i_new
 sta py
 lda i_frac
 sta pfy
simtraffic:
 lda ticks
 and #1
 bne sounds
 lda copdir
 beq copnorth
 cmp #64
 beq copeast
 cmp #128
 beq copsouth
 dec copx
 lda copx
 cmp #34
 bne sounds
 lda #0
 sta copdir
 jmp sounds
copnorth: inc copyy
 lda copyy
 cmp #99
 bne sounds
 lda #64
 sta copdir
 jmp sounds
copeast: inc copx
 lda copx
 cmp #92
 bne sounds
 lda #128
 sta copdir
 jmp sounds
copsouth: dec copyy
 lda copyy
 cmp #22
 bne sounds
 lda #192
 sta copdir
sounds:
 lda driving
 beq footnoise
 lda speed
 bpl pitchpos
 eor #$ff
pitchpos:
 asl
 asl
 clc
 adc #10
 sta $d400
 lda speed
 and #7
 lsr
 adc #1
 sta $d401
 lda #$41
 sta $d404
 rts
footnoise:
 lda #$40
 sta $d404
 rts
usecar:
 lda driving
 beq reenter
 lda px
 sta parkedx
 lda py
 sta parkedy
 lda yaw
 sta parkdir
 ; Step clear to either side if a wall blocks the driver's door.
 ldy yaw
 lda sidestep,y
 sta i_tmp
 tya
 clc
 adc #64
 tay
 lda sidestep,y
 sta i_dy
 lda px
 sec
 sbc i_dy
 sta i_new
 lda py
 clc
 adc i_tmp
 sta i_frac
 tax
 lda i_new
 jsr cell_sim
 beq acceptdoor
 lda px
 clc
 adc i_dy
 sta i_new
 lda py
 sec
 sbc i_tmp
 sta i_frac
 tax
 lda i_new
 jsr cell_sim
 bne leavemode
acceptdoor:
 lda i_new
 sta px
 lda i_frac
 sta py
leavemode:
 lda #0
 sta driving
 sta speed
 sta pfx
 sta pfy
 rts
reenter:
 lda px
 sec
 sbc parkedx
 clc
 adc #7
 cmp #15
 bcs usedone
 lda py
 sec
 sbc parkedy
 clc
 adc #7
 cmp #15
 bcs usedone
 lda parkedx
 sta px
 lda parkedy
 sta py
 lda parkdir
 sta yaw
 lda #1
 sta driving
 lda #0
 sta speed
 sta pfx
 sta pfy
usedone: rts
snapshot:
 sei
 ldx #13
snapcopy:
 lda px,x
 sta sx,x
 dex
 bpl snapcopy
 lda ticks
 sta stime
 cli
 rts
; Camera ray is shortened against world solids.
cell_view:
 lsr
 lsr
 lsr
 sta tmpcell
 txa
 and #$78
 asl
 ora tmpcell
 tax
 lda city,x
 rts
camera:
 lda sycam
 and #$fc
 sta angle
 tay
 lda sdrive
 beq footboom
 lda sinecam,y
 sta offx
 tya
 clc
 adc #64
 tay
 lda sinecam,y
 jmp boomy
footboom:
 lda sinefoot,y
 sta offx
 tya
 clc
 adc #64
 tay
 lda sinefoot,y
boomy: sta offy
 ; Half-boom test catches a camera crossing a corner.
 jsr halfboom
 jsr boomtest
 beq fulllength
 jmp chosen
fulllength:
 lda offx
 asl
 sta offx
 lda offy
 asl
 sta offy
chosen:
 jsr boomtest
 beq camfound
 jsr halfboom
 jsr boomtest
 beq camfound
 lda sx
 sta camx
 lda sy
 sta camy
camfound:
 ldx sx
 ldy sy
 jsr elevation
 clc
 adc #3
 ldx sdrive
 beq storeeye
 clc
 adc #1
storeeye:sta eye
 lda camx
 ldx camy
 jsr cell_view
 stx camcell
 lda angle
 lsr
 lsr
 tay
 lda #0
 sta sinmask
 sta sinadd
 cpy #32
 bcc sinpositive
 dec sinmask
 inc sinadd
sinpositive:
 lda basis,y
 clc
 adc #>rotprod
 sta sinptr+1
 tya
 clc
 adc #16
 and #63
 tay
 lda #0
 sta cosmask
 sta cosadd
 cpy #32
 bcc cospositive
 dec cosmask
 inc cosadd
cospositive:
 lda basis,y
 clc
 adc #>rotprod
 sta cosptr+1
 lda #0
 sta sinptr
 sta cosptr
 rts
halfboom:
 lda offx
 cmp #$80
 ror
 sta offx
 lda offy
 cmp #$80
 ror
 sta offy
 rts
boomtest:
 lda sx
 sec
 sbc offx
 sta camx
 lda sy
 sec
 sbc offy
 sta camy
 tax
 lda camx
 jmp cell_view
elevation:
 cpy #88
 bcc flatz
 cpy #112
 bcs flatz
 lda ramp,x
 rts
flatz:lda #0
 rts
geometry:
 jsr clearview
 lda #0
 sta column
nextcol:
 ldx column
 lda rayoff,x
 clc
 adc angle
 sta rayang
 tay
 lda absXX,y
 sta ax
 lda absYY,y
 sta ay
 lda stepXX,y
 sta stepx
 lda stepYY,y
 sta stepy
 lda rayang
 lsr
 lsr
 lsr
 lsr
 clc
 adc #>wallcache
 sta cacheptr+1
 lda #0
 sta cacheptr
 ldy camcell
 lda (cacheptr),y
 beq walkray
 tax
 lda facemat,x
 sta mat
 lda faceaxis,x
 sta side
 bne cachey
 lda faceedge,x
 sec
 sbc camx
 jsr absolute
 ldx ax
 jmp getrange
cachey:
 lda faceedge,x
 sec
 sbc camy
 jsr absolute
 ldx ay
 jmp getrange
walkray:
 lda camx
 and #7
 ldx stepx
 bmi gapxr
 eor #7
 clc
 adc #1
gapxr:sta gapx
 lda camy
 and #7
 ldx stepy
 bmi gapyr
 eor #7
 clc
 adc #1
gapyr:sta gapy
 ldx ay
 lda muloff,x
 clc
 adc gapx
 tax
 lda gapmul,x
 sta err
 ldx ax
 lda muloff,x
 clc
 adc gapy
 tax
 lda err
 sec
 sbc gapmul,x
 sta err
 lda ax
 asl
 asl
 asl
 sta erry
 lda ay
 asl
 asl
 asl
 sta errx
 lda camcell
 sta raycell
rayloop:
 lda ax
 beq rayy
 lda ay
 beq rayx
 lda err
 bpl rayy
rayx:
 lda raycell
 clc
 adc stepx
 sta raycell
 tax
 lda city,x
 bne hitx
 lda gapx
 clc
 adc #8
 sta gapx
 lda err
 clc
 adc errx
 sta err
 jmp rayloop
rayy:
 lda raycell
 clc
 adc stepy
 sta raycell
 tax
 lda city,x
 bne hity
 lda gapy
 clc
 adc #8
 sta gapy
 lda err
 sec
 sbc erry
 sta err
 jmp rayloop
hitx:sta mat
 lda #0
 sta side
 lda gapx
 ldx ax
 jmp getrange
hity:sta mat
 lda #1
 sta side
 lda gapy
 ldx ay
getrange:
 tay
 lda rangelo,x
 sta tabptr
 lda rangehi,x
 sta tabptr+1
 lda (tabptr),y
 sta rawdist
 ldx column
 lda fishlo,x
 sta tabptr
 lda fishhi,x
 sta tabptr+1
 ldy rawdist
 lda (tabptr),y
 bne depthok
 lda #1
depthok:
 sta depth
 ldx column
 sta wallz,x
 ldx ay
 lda side
 beq getalong
 ldx ax
getalong:
 lda alonglo,x
 sta tabptr
 lda alonghi,x
 sta tabptr+1
 ldy rawdist
 lda (tabptr),y
 ldx side
 bne alongx
 ldx stepy
 bpl alongypos
 eor #$ff
alongypos:
 clc
 adc camy
 jmp alongend
alongx:
 ldx stepx
 bpl alongxpos
 eor #$ff
alongxpos:
 clc
 adc camx
alongend:
 sta ucoord
 and #6
 asl
 asl
 sta tex
 lda mat
 sec
 sbc #1
 asl
 asl
 asl
 asl
 asl
 ora tex
 ; Base character 96. Tile v occupies the low three bits.
 clc
 adc #96
 sta tex
 ldx depth
 cpx #42
 bcc nearbytex
 lda ucoord
 and #8
 ora #32
 sta tex
nearbytex:
 ldx eye
 lda eyeclass,x
 ldx depth
 clc
 adc zclass,x
 sta bandkey
 ldx mat
 lda heights,x
 sec
 sbc eye
 bpl aboveroof
 jsr absolute
 tax
 jsr elevlookup
 clc
 adc #30
 jmp roofwithin
aboveroof:
 tax
 jsr elevlookup
 sta temp
 lda #30
 sec
 sbc temp
 bcs roofwithin
 lda #255
 sta roofcut
 lda #0
 beq roofrow
roofwithin:
 cmp #80
 bcc roofvisible
 lda #79
roofvisible:
 sta temp
 and #3
 sta roofcut
 lda temp
 lsr
 lsr
roofrow:
 sta top
 ldx eye
 jsr elevlookup
 clc
 adc #30
 cmp #80
 bcc basevisible
 lda #255
 sta basecut
 lda #19
 bne baseok
basevisible:
 sta temp
 and #3
 sta basecut
 lda temp
 lsr
 lsr
baseok:
 sta bot
 lda basecut
 bmi curbclipped
 ldx ax
 lda side
 beq curbaxis
 ldx ay
curbaxis:
 lda depth
 sec
 sbc walkgap,x
 bcc curbclipped
 beq curbclipped
 tay
 lda (tabptr),y
 clc
 adc #30
 cmp #80
 bcs curbclipped
 sta temp
 and #3
 sta curbcut
 lda temp
 lsr
 lsr
 jmp curbready
curbclipped:
 lda #255
 sta curbcut
 lda #19
curbready:sta curbrow
 jsr drawcolumn
 jsr deck
 lda column
 cmp #8
 bcc outerpair
 cmp #32
 bcc singleray
outerpair:
 and #1
 bne singleray
 inc column
 ldx column
 lda depth
 sta wallz,x
 jsr drawcolumn
 jsr deck
singleray:
 inc column
 lda column
 cmp #40
 beq geomdone
 jmp nextcol
geomdone:rts
elevlookup:
 lda elevlo,x
 sta tabptr
 lda elevhi,x
 sta tabptr+1
 ldy depth
 lda (tabptr),y
 rts
absolute:
 bpl absdone
 eor #$ff
 clc
 adc #1
absdone:rts
clearview:
 lda angle
 lsr
 clc
 adc #39
 and #127
 tay
 ldx #39
clrcol:
 @background
 dey
 bpl skyvalid
 ldy #127
skyvalid:
 dex
 bmi clrdone
 jmp clrcol
clrdone:rts
drawcolumn:
 ldy mat
 lda side
 beq sunwall
 lda wallshade,y
 jmp walltone
sunwall:
 lda wallcolors,y
walltone:
 sta paint
 ; Patch the first instruction of the row past the wall to RTS for this column.
 ldx bot
 inx
 lda wlow,x
 sta restore+1
 sta patchend+1
 lda whigh,x
 sta restore+2
 sta patchend+2
 lda #$60
patchend:sta $ffff
 ldx top
 lda wlow,x
 sta tabptr
 lda whigh,x
 sta tabptr+1
 ldx column
 ldy bandkey
 jsr jumpwall
 lda #$b9
restore:sta $ffff
 ; Only add a cornice to an actual visible roofline.
 ldx top
 ldy roofcut
 bmi skiprim
 cpx bot
 beq skiprim
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 lda roofedge,y
 ldy column
 sta (destptr),y
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 lda bgcolors,x
 sta (destptr),y
skiprim:
 ldx bot
 ldy basecut
 bmi wallend
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 lda baseedge,y
 ldy column
 sta (destptr),y
 cpx curbrow
 bcs wallend
 ldy #0
 lda ucoord
 and #3
 bne nopaverjoint
 iny
nopaverjoint:
 lda paving,y
 sta temp
nextpaver:
 inx
 cpx curbrow
 beq lastpaver
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 ldy column
 lda temp
 sta (destptr),y
 jmp nextpaver
lastpaver:
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 ldy curbcut
 bmi clippedpaver
 lda curbedge,y
 jmp putpaver
clippedpaver:
 lda temp
putpaver:
 ldy column
 sta (destptr),y
wallend:rts
jumpwall:jmp (tabptr)
 @wallrows
; Project a world point to signed screen pixel offset and forward depth.
project:
 lda objx
 sec
 sbc camx
 sta dx
 eor sinmask
 clc
 adc sinadd
 tay
 lda (sinptr),y
 sta ptemp
 lda dx
 eor cosmask
 clc
 adc cosadd
 tay
 lda (cosptr),y
 sta ltemp
 lda objy
 sec
 sbc camy
 sta dx
 eor cosmask
 clc
 adc cosadd
 tay
 lda (cosptr),y
 clc
 adc ptemp
 cmp #2
 bcc projfail
 cmp #97
 bcs projfail
 sta objd
 lda dx
 eor sinmask
 clc
 adc sinadd
 tay
 lda (sinptr),y
 sta ptemp
 lda ltemp
 sec
 sbc ptemp
 sta lateral
 jsr absolute
 cmp #48
 bcs projfail
 tay
 ldx objd
 lda xplo-1,x
 sta tabptr
 lda xphi-1,x
 sta tabptr+1
 lda (tabptr),y
 sta ptemp
 ldx lateral
 bmi projectleft
 clc
 adc #160
 sta objpx
 lda #0
 adc #0
 sta objpxhi
 jmp projcol
projectleft:
 lda #160
 sec
 sbc ptemp
 bcc projfail
 sta objpx
 lda #0
 sta objpxhi
projcol:
 lda objpxhi
 lsr
 lda objpx
 ror
 lsr
 lsr
 cmp #40
 bcs projfail
 sta objcol
 ldx objcol
 lda objd
 cmp wallz,x
 bcs projfail
 clc
 rts
projfail:sec
 rts
groundy:
 lda eye
 sec
 sbc objz
 sta zdelta
 jsr absolute
 cmp #10
 bcc smallz
 lda #9
smallz:
 tax
 lda ypixlo,x
 sta tabptr
 lda ypixhi,x
 sta tabptr+1
 ldy objd
 lda (tabptr),y
 ldx zdelta
 bmi groundup
 clc
 adc #60
 rts
groundup:
 sta ptemp
 lda #60
 sec
 sbc ptemp
 bcs groundgood
 lda #0
groundgood:rts
roadpaint:
 lda angle
 clc
 adc #32
 and #64
 sta roadhead
 lda camy
 lsr
 lsr
 lsr
 and #12
 sta zone
 lda camx
 lsr
 lsr
 lsr
 lsr
 lsr
 ora zone
 asl
 asl
 sta temp
 lda angle
 clc
 adc #32
 lsr
 lsr
 lsr
 lsr
 lsr
 lsr
 ora temp
 tax
 lda listlo,x
 sta listptr
 lda listhi,x
 sta listptr+1
 lda #0
 sta pointidx
nextmark:
 ldy pointidx
 lda (listptr),y
 cmp #255
 bne autojmp0endmarks
 jmp endmarks
autojmp0endmarks:
 tax
 stx pointid
 lda pxs,x
 sta objx
 lda pys,x
 sta objy
 jsr project
 bcc autojmp0skipmark
 jmp skipmark
autojmp0skipmark:
 ldx pointid
 lda pzs,x
 sta objz
 lda objd
 cmp #35
 bcs singlestamp
 lda pstyle,x
 beq renderdash
 cmp #5
 bne singlestamp
renderdash:
 jsr dashsegment
 bcs autojmp1skipmark
 jmp skipmark
autojmp1skipmark:
 ldx pointid
 lda pxs,x
 sta objx
 lda pys,x
 sta objy
 jsr project
 bcs skipmark
singlestamp:
 jsr groundy
 lsr
 lsr
 lsr
 cmp #20
 bcs skipmark
 tax
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 stx markrow
 ldx pointid
 ldy pstyle,x
 cpy #4
 bne laneorient
 ldx #0
 lda objd
 cmp #28
 bcs zebraready
 ldx #1
 lda objpx
 bpl zebraready
 inx
zebraready:
 lda zebratile,x
 jmp markselected
laneorient:
 cpy #0
 beq markalongy
 cpy #5
 bne othermark
 lda roadhead
 eor #64
 jmp laneview
markalongy:
 lda roadhead
laneview:
 bne markacross
 lda objd
 cmp #31
 bcs marksmall
 lda #93
 bne markselected
marksmall:lda #89
 bne markselected
markacross:lda #94
 bne markselected
othermark:
 lda roadglyph,y
markselected:
 ldy objcol
 sta (destptr),y
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 ldx pointid
 ldy pstyle,x
 lda roadcolor,y
 ldy objcol
 sta (destptr),y
skipmark:inc pointidx
 jmp nextmark
endmarks:rts
 ; Project both ends of a painted road dash and join them in character space.
dashsegment:
 lda objd
 sta linedepth
 lda objcol
 sta linex
 jsr groundy
 lsr
 lsr
 lsr
 sta liney
 ldx pointid
 lda pstyle,x
 beq dashnorth
 lda objx
 clc
 adc #3
 sta objx
 jmp dashend
dashnorth:
 lda objy
 clc
 adc #3
 sta objy
dashend:
 jsr project
 bcc dashprojected
 rts
dashprojected:
 lda objcol
 sta endx
 jsr groundy
 lsr
 lsr
 lsr
 sta endy
 lda #1
 sta linestepx
 sta linestepy
 lda endx
 sec
 sbc linex
 bpl dashdxok
 dec linestepx
 dec linestepx
 jsr absolute
dashdxok:
 sta linedx
 lda endy
 sec
 sbc liney
 bpl dashdyok
 dec linestepy
 dec linestepy
 jsr absolute
dashdyok:
 sta linedy
 ldy #3
 asl
 cmp linedx
 bcc dashglyph
 ldy #0
 lda linedx
 asl
 cmp linedy
 bcc dashglyph
 lda linestepx
 eor linestepy
 ldy #1
 bpl dashglyph
 iny
dashglyph:
 lda lanetiles,y
 sta lineglyph
 lda linedx
 sec
 sbc linedy
 sta lineerr
dashdraw:
 ldx liney
 cpx #20
 bcs dashadvance
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 ldy linex
 lda wallz,y
 cmp linedepth
 bcc dashadvance
 lda lineglyph
 sta (destptr),y
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 lda #15
 sta (destptr),y
dashadvance:
 lda linex
 cmp endx
 bne dashstep
 lda liney
 cmp endy
 beq dashdone
dashstep:
 lda lineerr
 asl
 sta lineerr2
 clc
 adc linedy
 bmi dashskipx
 lda lineerr
 sec
 sbc linedy
 sta lineerr
 lda linex
 clc
 adc linestepx
 sta linex
dashskipx:
 lda linedx
 sec
 sbc lineerr2
 bmi dashdraw
 lda lineerr
 clc
 adc linedx
 sta lineerr
 lda liney
 clc
 adc linestepy
 sta liney
 jmp dashdraw
dashdone:clc
 rts
actors:
 lda #0
 sta acount
 sta slot
 sta enmask
 sta expmask
 sta xmask
 sta atype
 lda sdrive
 beq carpark
 lda sx
 sta objx
 lda sy
 sta objy
 lda syaw
 jmp carangle
carpark:
 lda sparkx
 sta objx
 lda sparky
 sta objy
 lda sparkdir
carangle:
 sta adir
 jsr offer
 lda #1
 sta atype
 lda scopx
 sta objx
 lda scopy
 sta objy
 lda scopdir
 sta adir
 jsr offer
 lda sdrive
 bne noavatar
 lda #2
 sta atype
 lda sx
 sta objx
 lda sy
 sta objy
 lda syaw
 sta adir
 jsr offer
noavatar:
 lda #3
 sta atype
 lda stime
 lsr
 and #31
 cmp #16
 bcc pedforward
 eor #31
pedforward:
 clc
 adc #92
 sta objx
 lda #64
 sta objy
 sta adir
 jsr offer
 lda zone
 ; The point-list zone is the row start. Add the camera x zone.
 ldx camx
 txa
 lsr
 lsr
 lsr
 lsr
 lsr
 ora zone
 asl
 asl
 sta propindex
nextfurniture:
 lda acount
 cmp #4
 bcs sortactors
 ldy propindex
 ldx furnlist,y
 lda furnx,x
 sta objx
 lda furny,x
 sta objy
 lda furnkind,x
 sta atype
 lda angle
 sta adir
 jsr offer
 inc propindex
 lda propindex
 and #3
 bne nextfurniture
sortactors:
 ldx #0
 lda #255
 sta best
sortloop:
 cpx acount
 beq selected
 lda adepth,x
 cmp best
 bcs moreactors
 sta best
 stx actorid
moreactors:
 inx
 jmp sortloop
selected:
 lda best
 cmp #255
 beq actorsdone
 ldx actorid
 lda #255
 sta adepth,x
 jsr sendsprite
 inc slot
 jmp sortactors
actorsdone:rts
offer:
 jsr project
 bcs offdone
 ldx objx
 ldy objy
 jsr elevation
 sta objz
 jsr groundy
 cmp #158
 bcs offdone
 ldx acount
 sta aby,x
 lda objd
 sta adepth,x
 lda objpx
 sta abx,x
 lda objpxhi
 sta abxh,x
 lda atype
 sta akind,x
 lda adir
 sec
 sbc angle
 clc
 adc #8
 lsr
 lsr
 lsr
 lsr
 sta arot,x
 inc acount
offdone:rts
sendsprite:
 ldy #0
 lda best
 cmp #37
 bcs hassize
 iny
 cmp #22
 bcs hassize
 iny
hassize:
 sty size
 lda #0
 sta doubled
 lda best
 cmp #15
 bcs sizeok
 inc doubled
sizeok:
 ldx actorid
 lda akind,x
 cmp #4
 bcc mobileart
 sec
 sbc #4
 clc
 adc #$5e
 sta srcptr+1
 lda #0
 ldy best
 cpy #28
 bcs propdistance
 lda #128
propdistance:
 sta srcptr
 jmp pairsource
mobileart:
 cmp #2
 bcs personart
 ldy size
 lda sizebase,y
 ora arot,x
 ldy akind,x
 beq artchosen
 clc
 adc #48
 jmp artchosen
personart:
 lda size
 asl
 clc
 adc #96
 sta tmp
 lda stime
 lsr
 lsr
 and #1
 ora tmp
artchosen:
 tax
 lda artlo,x
 sta srcptr
 lda arthi,x
 sta srcptr+1
 txa
 ldx actorid
 ldy akind,x
 cmp cacheart,y
 beq usecachedpose
 sta cacheart,y
 lda cachebank,y
 eor #2
 and #2
 sta cachebank,y
 sta tmp
 tya
 lsr
 clc
 adc #$54
 adc tmp
 sta sprdecode1+2
 sta sprdecode2+2
 tya
 and #1
 beq posealign
 lda #128
posealign:sta sprdecode1+1
 sta sprdecode2+1
 ldy #0
 ldx #0
unpacksprite:
 lda (srcptr),y
 iny
 bmi srun
 ; INY changes flags; test token sign explicitly.
 cmp #128
 bcs repeatbytes
 jmp literalbytes
srun:cmp #128
 bcs repeatbytes
literalbytes:
 sta runleft
litbytes:
 lda (srcptr),y
 iny
 sprdecode1: sta $5400,x
 inx
 dec runleft
 bne litbytes
 jmp nexttoken
repeatbytes:
 and #127
 sta runleft
 lda (srcptr),y
 iny
repbytes:
 sprdecode2: sta $5400,x
 inx
 dec runleft
 bne repbytes
nexttoken:
 cpx #128
 bne unpacksprite
 usecachedpose:
 ldx actorid
 ldy akind,x
 tya
 and #1
 beq srcaligned
 lda #128
srcaligned:sta srcptr
 tya
 lsr
 clc
 adc #$54
 adc cachebank,y
 sta srcptr+1
pairsource:
 ldx slot
 lda destlo,x
 sta destptr
 lda desthi,x
 clc
 adc spritepage
 sta destptr+1
 lda pairmask,x
 ora enmask
 sta enmask
 lda doubled
 beq noexpand
 lda expmask
 ora pairmask,x
 sta expmask
noexpand:
 ldx actorid
 lda abx,x
 sta objpx
 lda abxh,x
 sta objpxhi
 lda akind,x
 tay
 lda actorcolors,y
 ldy slot
 sta scolor,y
 lda doubled
 beq onesize
 lda aby,x
 clc
 adc #30
 sta ypos,y
 lda #-24
 sta offsetx
 jmp spcoord
onesize:
 lda aby,x
 clc
 adc #48
 sta ypos,y
 lda #0
 sta offsetx
spcoord:
 lda objpx
 clc
 adc offsetx
 sta xpos,y
 lda objpxhi
 ldx offsetx
 bpl posoffset
 adc #255
 jmp spbits
posoffset: adc #0
spbits:
 and #1
 beq spsecond
 lda xmask
 ora firstbit,y
 sta xmask
spsecond:
 lda doubled
 beq narrow
 lda #48
 bne pluswidth
narrow: lda #24
pluswidth:
 clc
 adc xpos,y
 sta xpos2,y
 lda #0
 adc #0
 sta tmp
 lda xmask
 and firstbit,y
 beq secbit
 lda tmp
 eor #1
 sta tmp
secbit: lda tmp
 beq setmasks
 lda xmask
 ora nextbit,y
 sta xmask
setmasks:
 lda #0
 sta copyneeded
 ldx #5
maskloop:
 lda maskoffset,x
 ldy doubled
 beq maskoffsetok
 asl
maskoffsetok:
 sta tmp
 clc
 adc objpx
 sta ptemp
 lda objpxhi
 ldy tmp
 bpl maskplus
 adc #255
 jmp maskhi
maskplus: adc #0
maskhi:
 cmp #2
 bcs maskclear
 lsr
 lda ptemp
 ror
 lsr
 lsr
 cmp #40
 bcs maskclear
 tay
 lda wallz,y
 cmp best
 bcc maskclear
 lda #255
 bne masksave
maskclear:inc copyneeded
 lda #0
masksave:sta maskbytes,x
 dex
 bpl maskloop
 lda copyneeded
 bne maskedcopy
 ; slot number in the VIC bank is (high byte - $40)*4 + low/64.
 lda srcptr+1
 asl
 asl
 sta tmp
 lda srcptr
 lsr
 lsr
 lsr
 lsr
 lsr
 lsr
 ora tmp
 ldy slot
 sta sptrval,y
 rts
maskedcopy:
 lda destptr+1
 asl
 asl
 sta tmp
 lda destptr
 lsr
 lsr
 lsr
 lsr
 lsr
 lsr
 ora tmp
 ldy slot
 sta sptrval,y
 ldy #0
copyleft:
 lda (srcptr),y
 and maskbytes
 sta (destptr),y
 iny
 lda (srcptr),y
 and maskbytes+1
 sta (destptr),y
 iny
 lda (srcptr),y
 and maskbytes+2
 sta (destptr),y
 iny
 cpy #63
 bne copyleft
 iny
copyrightside:
 lda (srcptr),y
 and maskbytes+3
 sta (destptr),y
 iny
 lda (srcptr),y
 and maskbytes+4
 sta (destptr),y
 iny
 lda (srcptr),y
 and maskbytes+5
 sta (destptr),y
 iny
 cpy #127
 bne copyrightside
 rts
hud:
 lda sdrive
 cmp hudmode
 beq dashboard
 sta hudmode
 jsr modehud
dashboard:
 lda sdrive
 beq locname
 lda sspd
 bpl speedval
 lda #18
 bne setspeed
speedval:
 ora #48
setspeed:
 sta $4770+15
 lda sspd
 bpl gaugepositive
 lda #1
gaugepositive:
 sta temp
 ldx #6
gaugeloop:
 cpx temp
 lda #27
 bcs gaugeempty
 lda #28
gaugeempty:
 sta $4781,x
 dex
 bpl gaugeloop
locname:
 lda syaw
 clc
 adc #16
 lsr
 lsr
 lsr
 lsr
 lsr
 tax
 lda head1,x
 sta $4770+35
 lda head2,x
 sta $4770+36
 lda sy
 cmp #88
 bcc checkalley
 ldx sx
 lda ramp,x
 beq northroad
 ldx #0
 beq placename
northroad:ldx #12
 bne placename
checkalley:
 cmp #64
 bcc lowarea
 cmp #72
 bcs lowarea
 lda sx
 cmp #40
 bcc lowarea
 cmp #89
 bcs lowarea
 ldx #24
 bne placename
lowarea:ldx #36
placename:
 ldy #0
nameloop:
 lda names,x
 sta $4428+23,y
 inx
 iny
 cpy #12
 bne nameloop
 rts
present:
 ; Both the sprite bank and the view are ready before the video registers change.
 ldx #0
publish:
 @publish
 inx
 cpx #200
 bne publish
 ldx #0
 ldy #0
pointers:
 lda sptrval,x
 sta $43f8,y
 sta $47f8,y
 clc
 adc #1
 sta $43f9,y
 sta $47f9,y
 iny
 iny
 inx
 cpx #4
 bne pointers
 ldx #0
 ldy #0
spregs:
 lda xpos,x
 sta $d000,y
 lda ypos,x
 sta $d001,y
 lda xpos2,x
 sta $d002,y
 lda ypos,x
 sta $d003,y
 iny
 iny
 iny
 iny
 inx
 cpx #4
 bne spregs
 ldx #0
 ldy #0
spcols:
 lda scolor,x
 sta $d027,y
 sta $d028,y
 iny
 iny
 inx
 cpx #4
 bne spcols
 lda xmask
 sta $d010
 lda expmask
 sta $d017
 sta $d01d
 lda enmask
 sta $d015
 lda backflag
 sta $d018
 eor #$10
 sta backflag
 jsr flipstores
 lda #$1b
 sta $d011
 lda spritepage
 eor #12
 sta spritepage
 inc frames
 rts
; Project the North Quay ramp as a height field in front of the first solid wall.
; Sample front-to-back. A new deck band can only cover rows above the nearer terrain.
deck:
 lda camy
 cmp #68
 bcc deckskip
 cmp #88
 bcs deckeast
 lda stepy
 bmi deckskip
deckeast:
 lda camx
 cmp #28
 bcc deckskip
 cmp #105
 bcs deckskip
 cmp #83
 bcc deckwest
 lda stepx
 bpl deckskip
 bmi deckstart
deckwest:
 cmp #48
 bcs deckstart
 lda stepx
 bmi deckskip
 bpl deckstart
deckskip:rts
deckstart:
 lda rayang
 lsr
 lsr
 tax
 lda fxlo,x
 sta fpx
 lda fxhi,x
 sta fpx+1
 lda fylo,x
 sta fpy
 lda fyhi,x
 sta fpy+1
 lda #20
 sta floorlim
 lda #1
 sta fidx
deckslice:
 ldy fidx
 lda fdist,y
 cmp rawdist
 bcc autojmp3deckno
 jmp deckno
autojmp3deckno:
 lda (fpx),y
 clc
 adc camx
 sta fxworld
 lda (fpy),y
 clc
 adc camy
 sta fyworld
 cmp #88
 bcc outsidep
 cmp #112
 bcs outsidep
 ldx fxworld
 cpx #48
 bcc outsidep
 cpx #83
 bcs outsidep
 lda ramp,x
 sta floorz
 lda #1
 sta floorflag
 lda fyworld
 cmp #92
 bcc barrier
 cmp #108
 bcc slicey
barrier:
 inc floorflag
 inc floorz
 jmp slicey
outsidep:
 lda #0
 sta floorflag
 sta floorz
slicey:
 lda eye
 sec
 sbc floorz
 clc
 adc #5
 asl
 asl
 asl
 asl
 ora fidx
 tax
 lda groundrow,x
filldeck:
 cmp floorlim
 bcs pastslice
 sta deckrow
 lda floorflag
 beq updatedeck
 cmp #2
 bne plainroad
 lda fxworld
 and #4
 lsr
 lsr
 clc
 adc #59
 jmp plaindeck
plainroad:
 lda fxworld
 and #7
 cmp #2
 lda #91
 bcs plaindeck
 lda #90
plaindeck:
 sta floorstyle
 ldx deckrow
deckfill:
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 ldy column
 lda floorstyle
 sta (destptr),y
 inx
 cpx floorlim
 bcc deckfill
updatedeck:
 lda deckrow
 sta floorlim
pastslice:
 inc fidx
 inc fidx
 lda fidx
 cmp #16
 bcs deckno
 jmp deckslice
deckno:rts
