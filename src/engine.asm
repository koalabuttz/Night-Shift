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
 lda #$02
 sta $d018
 lda #$18
 sta $d016
 lda #6
 sta $d022
 lda #10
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
 lda #255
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
 lda #1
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
 cmp #116
 bcc cell_sim_grid
 cpx #40
 bcc cell_sim_grid
 cpx #64
 bcs cell_sim_grid
 lda #6
 rts
cell_sim_grid:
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
 jmp signx
lowx:
 lda walklo,x
 sta i_dx
signx:
 txa
 and #63
 tax
 lda walksign,x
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
 jmp signy
lowy:
 lda walklo,x
 sta i_dy
signy:
 txa
 and #63
 tax
 lda walksign,x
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
 cmp #116
 bcc cell_view_grid
 cpx #40
 bcc cell_view_grid
 cpx #64
 bcs cell_view_grid
 lda #6
 rts
cell_view_grid:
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
 and #63
 bne rotatedview
 lda angle
 asl
 rol
 rol
 and #3
 tax
 jmp setview
rotatedview:
 ldx #4
setview:
 lda viewlo,x
 sta jambview+1
 sta objectview+1
 lda viewhi,x
 sta jambview+2
 sta objectview+2
 ldy angle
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
 lda #255
 sta prevside
 sta lastdeck
 sta prioraxis
 ldx camcell
 lda openindex,x
 sta cellid
 lda #0
 sta column
nextcol:
 ldx column
 lda rayoff,x
 clc
 adc angle
 sta rayang
 tay
fresh_ray:
 lda absXX,y
 and #15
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
 tax
 lda vclo,x
 sta cacheptr
 lda vchi,x
 sta cacheptr+1
 ldy cellid
 lda (cacheptr),y
 beq walkray
 tax
 lda #255
 sta wallbay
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
 lda stepy
 sta rayadvance+1
 lda #$e8
 ldy stepx
 bpl positivewall
 lda #$ca
positivewall:
 sta faststep
 ldx camcell
 lda #0
 sta nxsteps
 sta nysteps
 ldy ay
 beq rayonlyx
 lda err
rayloop:
 bpl rayy
rayx:
faststep:inx
 ldy city,x
 bne hitx
 inc nxsteps
 clc
 adc errx
 jmp rayloop
rayy:
 sta err
 txa
 clc
rayadvance:adc #16
 tax
 ldy city,x
 bne hity
 inc nysteps
 lda err
 sec
 sbc erry
 jmp rayloop
rayonlyx:
 lda #255
 bne rayx
hitx:
 cpy #6
 beq shopfront
 sty mat
 txa
 and #$f0
 lsr
 sta wallbay
 lda #0
 sta side
 lda nxsteps
 asl
 asl
 asl
 clc
 adc gapx
 ldx ax
 jmp getrange
; The normal DDA reaches the rear cell at x=120. The shop glass is at
; x=116. A ray grazing a side reveal can cross the glass first.
shopfront:
 lda #6
 sta mat
 lda #0
 sta side
 lda #255
 sta wallbay
 lda #116
 sec
 sbc camx
 ldx ax
 jmp getrange
hity:
 cpx #$4e
 bne farreveal
 lda stepy
 bpl normalhity
 ldy #7
 bne revealhit
farreveal:
 cpx #$8e
 bne normalhity
 lda stepy
 bmi normalhity
 ldy #8
revealhit:
 lda stepx
 bmi normalhity
 lda ay
 asl
 asl
 cmp err
 beq normalhity
 bcs shopfront
normalhity:
 sty mat
 txa
 and #15
 asl
 asl
 asl
 sta wallbay
 lda #1
 sta side
 lda nysteps
 asl
 asl
 asl
 clc
 adc gapy
 ldx ay
getrange:
 sta wallgap
 tay
 lda rangelo,x
 sta tabptr
 lda rangehi,x
 sta tabptr+1
 lda (tabptr),y
 sta rawdist
project_column:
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
 ldx wallbay
 bpl havewallbay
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
 clc
 adc #1
alongypos:
 clc
 adc camy
 jmp alongend
alongx:
 ldx stepx
 bpl alongxpos
 eor #$ff
 clc
 adc #1
alongxpos:
 clc
 adc camx
alongend:
 ldx mat
 cpx #6
 bne regularbay
 cmp #40
 bcs shoplowok
 lda #40
shoplowok:
 cmp #64
 bcc regularbay
 lda #63
regularbay:
 and #$f8
 sta wallbay
havewallbay:
 jsr windowcolumn
 ldx mat
 lda heights,x
 sec
 sbc eye
 bpl aboveroof
 jsr absolute
 tax
 jsr elevlookup
 clc
 adc #38
 jmp roofwithin
aboveroof:
 tax
 jsr elevlookup
 sta temp
 lda #38
 sec
 sbc temp
 bcs roofwithin
 lda #255
 sta roofcut
 lda #0
 beq roofrow
roofwithin:
 cmp #100
 bcc roofvisible
 lda #99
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
 adc #38
 cmp #100
 bcc basevisible
 lda #255
 sta basecut
 lda #24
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
 lda mat
 cmp #6
 bcc regularcurb
 ; The straight curb continues in front of the recessed door and its two sides.
 lda #110
 sec
 sbc camx
 bcc curbclipped
 beq curbclipped
 tay
 ldx ax
 lda rangelo,x
 sta cacheptr
 lda rangehi,x
 sta cacheptr+1
 lda (cacheptr),y
 tay
 ldx column
 lda fishlo,x
 sta cacheptr
 lda fishhi,x
 sta cacheptr+1
 lda (cacheptr),y
 beq curbclipped
 jmp curbdepth
regularcurb:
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
curbdepth:
 tay
 lda (tabptr),y
 clc
 adc #38
 cmp #100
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
 lda #24
curbready:sta curbrow
 asl
 asl
 ora curbcut
 sta curbvalue
 ldx #8
 lda side
 cmp prevside
 bne straightcurb
 lda depth
 sec
 sbc prevdepth
 clc
 adc #5
 cmp #11
 bcs straightcurb
 lda curbvalue
 sec
 sbc prevcurb
 clc
 adc #8
 cmp #17
 bcs straightcurb
 tax
straightcurb:
 lda edgeclass,x
 clc
 adc curbcut
 sta curbindex
 lda curbvalue
 sta prevcurb
 lda side
 sta prevside
 lda depth
 sta prevdepth
 jsr drawcolumn
 jsr neonsign
 jsr deck
 inc column
 ldx column
 cpx #40
 beq geomdone
 ; The deck needs this column's real angle even when the wall hit repeats.
 lda rayoff,x
 clc
 adc angle
 sta rayang
 tay
 lda absXX,y
 and reuse_mask,x
 beq no_reuse
 ; Same direction vector and visibility sector. Keep the previous raw
 ; wall hit and bay, but redo the lens correction and all column drawing.
 jmp project_column
no_reuse:
 jmp fresh_ray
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
 lda side
 asl
 asl
 ora roofcut
 tay
 lda roofedge,y
 ldy column
 sta (destptr),y
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 lda bgcolors,x
 ora #8
 sta (destptr),y
skiprim:
 ldx bot
 ldy basecut
 bpl autojmp0wallend
 jmp wallend
autojmp0wallend:
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 ldy mat
 lda plinthbank,y
 ora basecut
 tay
 lda baseedge,y
 ldy column
 sta (destptr),y
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 ldy mat
 lda facadeink,y
 ldy column
 sta (destptr),y
 cpx curbrow
 bcc autojmp1wallend
 jmp wallend
autojmp1wallend:
 lda paving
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
 ldy curbindex
 lda curbmiddle,y
 ldy column
 sta (destptr),y
 ldy curbindex
 lda curbupper,y
 beq belowkerb
 sta temp
 dex
 cpx bot
 beq noabove
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 ldy column
 lda temp
 sta (destptr),y
noabove:
 inx
belowkerb:
 cpx #24
 bcs wallend
 ldy curbindex
 lda curblower,y
 beq wallend
 sta temp
 inx
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 lda temp
 jmp putpaver
clippedpaver:
 lda temp
putpaver:
 ldy column
 sta (destptr),y
wallend:rts
jumpwall:jmp (tabptr)
 @wallrows
 ; The jambs are points on the actual wall plane. Cache both projected ends
 ; while successive wall rays hit the same eight-unit-wide section.
windowcolumn:
 ldx mat
 cpx #7
 bcc frontwindows
 ; Flat reveal uses the same row routine. Invalidate the bay cache because
 ; that routine shares the two indirect pointers with ordinary windows.
 lda #0
 sta wetphase
 lda #255
 sta prioraxis
 lda #<revealchars
 sta glyphptr
 lda #>revealchars
 sta glyphptr+1
 lda #<flatpaint
 sta paintptr
 lda #>flatpaint
 sta paintptr+1
 lda #0
 sta bandkey
 rts
frontwindows:
 lda side
 beq planex
 lda camy
 ldx stepy
 jmp normalplane
planex:
 lda camx
 ldx stepx
normalplane:
 cpx #$80
 bcs lowerplane
 clc
 adc wallgap
 jmp planechosen
lowerplane:
 sec
 sbc wallgap
planechosen:
 sta wallplane
 cmp priorplane
 bne projectbay
 lda wallbay
 cmp priorbay
 bne projectbay
 lda mat
 cmp priormat
 bne projectbay
 lda side
 cmp prioraxis
 bne autojmp0coverage
 jmp coverage
autojmp0coverage:
projectbay:
 lda wallplane
 sta priorplane
 lda wallbay
 sta priorbay
 lda mat
 sta priormat
 tax
 lda side
 sta prioraxis
 lda wallbay
 clc
 adc leftinset,x
 sta leftpoint
 lda wallbay
 clc
 adc rightinset,x
 sta rightpoint
 lda leftpoint
 jsr windowend
 sta winleft
 lda objd
 sta jambdepth
 lda rightpoint
 jsr windowend
 cmp winleft
 bcs inorder
 ldx winleft
 sta winleft
 txa
inorder:
 sta winright
 ; A wide pane gets a two-pixel centre mullion at the closest character edge.
 ; Twelve multicolour pixels leave room for a clear pane on either side.
 sec
 sbc winleft
 cmp #12
 bcc singlepane
 lda winright
 clc
 adc winleft
 ror
 clc
 adc #2
 and #$fc
 jmp havemullion
singlepane:
 lda #255
havemullion:
 sta mullion
 ; A pane shares one top and sill across its width. Adjacent bays scale
 ; independently as the facade recedes. Signed endpoints can straddle the eye.
 lda objd
 bpl rightfront
 lda #0
rightfront:
 ldx jambdepth
 bpl leftfront
 ldx #0
leftfront:
 stx jambdepth
 clc
 adc jambdepth
 ror
 tax
 lda zclass,x
 ldx eye
 clc
 adc eyeclass,x
 sta bandkey
 ldx mat
 lda facadebank,x
 sta openingbank
stonewindows:
 lda wallbay
 lsr
 lsr
 lsr
 sta tmp
 lda wallplane
 lsr
 lsr
 lsr
 eor tmp
 and #7
 sta tmp
 lda mat
 asl
 asl
 asl
 ora tmp
 tax
 lda baystyles,x
 ldx eye
 cpx #4
 bcc fixedlight
 cpx #8
 bcs fixedlight
 ; Pair of floors has advanced by one at this eye height.
 ora #16
fixedlight:
 tax
 lda pclo,x
 sta paintptr
 lda pchi,x
 sta paintptr+1
coverage:
 lda column
 asl
 asl
 sta colleft
 lda winright
 sec
 sbc colleft
 bcc noopening
 beq noopening
 cmp #4
 bcc endbounded
 lda #4
endbounded:
 sta xtmp
 lda winleft
 sec
 sbc colleft
 bcs startpositive
 lda #0
startpositive:
 ldx colleft
 cpx mullion
 bne skipmullion
 lda #1
skipmullion:
 cmp #4
 bcs noopening
 sta tmp
 asl
 asl
 clc
 adc tmp
 adc xtmp
 tax
 lda xshape,x
 jmp paneindex
noopening:
 lda #0
paneindex:
 sta wetphase
 clc
 adc openingbank
 tax
 lda pglo,x
 sta glyphptr
 lda pghi,x
 sta glyphptr+1
 rts
windowend:
 ldx side
 bne onhorizontal
 sta objy
 lda wallplane
 sta objx
 jmp toscreen
onhorizontal:
 sta objx
 lda wallplane
 sta objy
toscreen:
jambview: jsr cameraspace
 lda objd
 beq outsidewindow
 bmi outsidewindow
 lda lateral
 jsr absolute
 ldx objd
 cpx #97
 bcs reducewindow
 cmp #48
 bcc scalejamb
reducewindow:
 lsr
 pha
 txa
 lsr
 tax
 pla
 cpx #1
 bcc outsidewindow
 cmp #48
 bcs reducewindow
scalejamb:
 tay
 lda xplo-1,x
 sta tabptr
 lda xphi-1,x
 sta tabptr+1
 lda (tabptr),y
 lsr
 cmp #80
 bcs outsidewindow
 ldx lateral
 bmi leftjamb
 clc
 adc #80
 rts
leftjamb:
 eor #$ff
 clc
 adc #81
 rts
outsidewindow:
 lda lateral
 bmi leftlimit
 lda #160
 rts
leftlimit:
 lda #0
 rts
; Project a world point to signed screen pixel offset and forward depth.
project:
objectview: jsr cameraspace
 lda objd
 cmp #2
 bcc projfail
 cmp #97
 bcs projfail
 lda lateral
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
; Axis-aligned streets only require two subtractions per projected point.
northview:
 lda objy
 sec
 sbc camy
 sta objd
 lda objx
 sec
 sbc camx
 sta lateral
 rts
eastview:
 lda objx
 sec
 sbc camx
 sta objd
 lda camy
 sec
 sbc objy
 sta lateral
 rts
southview:
 lda camy
 sec
 sbc objy
 sta objd
 lda camx
 sec
 sbc objx
 sta lateral
 rts
westview:
 lda camx
 sec
 sbc objx
 sta objd
 lda objy
 sec
 sbc camy
 sta lateral
 rts
viewlo: .byte <northview,<eastview,<southview,<westview,<cameraspace
viewhi: .byte >northview,>eastview,>southview,>westview,>cameraspace
cameraspace:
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
 adc #76
 rts
groundup:
 sta ptemp
 lda #76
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
 cmp #25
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
 cpx #25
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
 sta finepart
 sta expmaskx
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
 lda #0
 sta finepage
 lda #4
 sta spritecap
 lda sdrive
 beq nofinecar
 lda acount
 beq nofinecar
 lda adepth
 cmp #15
 bcs nofinecar
 lda arot
 cmp #3
 bcc fineangle
 cmp #14
 bcc nofinecar
 sec
 sbc #11
fineangle:
 clc
 adc #$60
 sta finepage
nofinecar:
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
 cmp spritecap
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
 lda #0
 sta packedactors
 sta outcount
 sta finalhigh
 sta finalwide
 sta finaltall
 lda finepage
 beq sortnext
 lda acount
 cmp #4
 bcc sortnext
 inc packedactors
sortnext:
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
 lda akind,x
 cmp #3
 bcc carorpair
 lda packedactors
 beq regularpair
 jsr emitsingle
 jmp sortnext
carorpair:
 lda akind,x
 bne regularpair
 lda finepage
 beq regularpair
 lda #1
 sta finepart
 jsr sendsprite
 jsr emitpair
 inc slot
 inc finepart
 jsr sendsprite
 lda #0
 sta finepart
 jmp advanceslot
regularpair:
 jsr sendsprite
advanceslot:
 jsr emitpair
 inc slot
 jmp sortnext
actorsdone:jmp taillights
offer:
 jsr project
 bcs offdone
 ldx objx
 ldy objy
 jsr elevation
 sta objz
 jsr groundy
 cmp #198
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
 lda doubled
 sta widex
 lda finepart
 beq actorsource
 lda #0
 sta widex
 lda finepage
 sta srcptr+1
 lda #0
 ldx finepart
 cpx #1
 beq nearhalf
 lda #128
nearhalf:
 sta srcptr
 jmp pairsource
actorsource:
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
 lda widex
 beq noexpand
 lda expmaskx
 ora pairmask,x
 sta expmaskx
noexpand:
 ldx actorid
 lda abx,x
 sta objpx
 lda abxh,x
 sta objpxhi
 lda finepart
 beq centeredpair
 cmp #2
 beq rightpair
 lda objpx
 sec
 sbc #24
 sta objpx
 lda objpxhi
 sbc #0
 jmp finecenter
rightpair:
 lda objpx
 clc
 adc #24
 sta objpx
 lda objpxhi
 adc #0
finecenter:
 sta objpxhi
centeredpair:
 lda akind,x
 tay
 lda actorcolors,y
 ldy slot
 sta scolor,y
 lda doubled
 beq onesize
 lda aby,x
 clc
 adc #14
 sta ypos,y
 lda widex
 beq zerooffset
 lda #-24
 sta offsetx
 jmp spcoord
onesize:
 lda aby,x
 clc
 adc #32
 sta ypos,y
zerooffset:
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
 lda widex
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
 ldy widex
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
emitpair:
 ldy outcount
 ldx slot
 lda sptrval,x
 sta fptr,y
 clc
 adc #1
 sta fptr+1,y
 lda xpos,x
 sta fxpos,y
 lda xpos2,x
 sta fxpos+1,y
 lda ypos,x
 sta fypos,y
 sta fypos+1,y
 lda scolor,x
 sta fcolor,y
 sta fcolor+1,y
 lda firstbit,x
 and xmask
 beq rightxflag
 lda finalhigh
 ora bitval,y
 sta finalhigh
rightxflag:
 lda nextbit,x
 and xmask
 beq expansionflags
 lda finalhigh
 ora bitval+1,y
 sta finalhigh
expansionflags:
 lda bitval,y
 ora bitval+1,y
 sta tmp
 lda expmask
 and pairmask,x
 beq paircompact
 lda finaltall
 ora tmp
 sta finaltall
paircompact:
 lda expmaskx
 and pairmask,x
 beq pairdone
 lda finalwide
 ora tmp
 sta finalwide
pairdone:
 inc outcount
 inc outcount
 rts
emitsingle:
 ldx actorid
 lda akind,x
 cmp #3
 bne singleprop
 lda #$94
 ldy best
 cpy #37
 bcs stepframe
 clc
 adc #2
 cpy #22
 bcs stepframe
 clc
 adc #2
stepframe:
 sta singleid
 lda stime
 lsr
 lsr
 and #1
 clc
 adc singleid
 jmp singleptr
singleprop:
 sec
 sbc #4
 asl
 clc
 adc #$9a
 ldy best
 cpy #28
 bcs singleptr
 clc
 adc #1
singleptr:
 ldy outcount
 sta fptr,y
 lda akind,x
 tax
 lda actorcolors,x
 sta fcolor,y
 ldx actorid
 lda best
 cmp #15
 bcs singlenormal
 lda bitval,y
 ora finalwide
 sta finalwide
 lda bitval,y
 ora finaltall
 sta finaltall
 lda aby,x
 clc
 adc #14
 sta fypos,y
 lda #0
 beq singlepos
singlenormal:
 lda aby,x
 clc
 adc #32
 sta fypos,y
 lda #12
singlepos:
 clc
 adc abx,x
 sta fxpos,y
 lda abxh,x
 adc #0
 and #1
 beq singleready
 lda finalhigh
 ora bitval,y
 sta finalhigh
singleready:
 inc outcount
 rts
present:
 ldx #0
publish:
 @publish
 inx
 cpx #250
 bne publish
 ldx #7
 ldy #14
writesprites:
 lda fptr,x
 sta $43f8,x
 sta $47f8,x
 lda fxpos,x
 sta $d000,y
 lda fypos,x
 sta $d001,y
 lda fcolor,x
 sta $d027,x
 dey
 dey
 dex
 bpl writesprites
 lda finalhigh
 sta $d010
 lda finaltall
 sta $d017
 lda finalwide
 sta $d01d
 ldx outcount
 lda activebits,x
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
; Hanging letters share the visible bay's projected position. Skip narrow
; or clipped openings. Ink values under 8 select single-dot resolution.
neonsign:
 lda mat
 cmp #7
 bcs nosign
 lda depth
 cmp #30
 bcs nosign
 lda winright
 clc
 adc winleft
 ror
 lsr
 lsr
 cmp column
 bne nosign
 lda bot
 sec
 sbc top
 cmp #7
 bcc nosign
 lda mat
 asl
 asl
 asl
 asl
 sta signbase
 lda wallbay
 lsr
 lsr
 lsr
 and #15
 ora signbase
 tax
 lda marquee,x
 bmi nosign
 tax
 lda #5
 sta signcount
 lda bot
 sec
 sbc #2
 sta signpos
nextletter:
 ldy signpos
 lda rowlo,y
 sta destptr
 lda rowhi,y
 sta destptr+1
 ldy column
 lda letters,x
 sta (destptr),y
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 lda signink,x
 sta (destptr),y
 dec signpos
 inx
 dec signcount
 bne nextletter
nosign:
 rts

; Two wet tire-width pools sit below the rear lamps. This pass runs only
; when the car is facing away and the footprint fits the street.
taillights:
 lda finepage
 cmp #$60
 bne tailexit
 lda abxh
 lsr
 lda abx
 ror
 lsr
 lsr
 cmp #6
 bcc tailexit
 cmp #34
 bcs tailexit
 sec
 sbc #4
 sta signbase
 lda aby
 lsr
 lsr
 lsr
 tax
 inx
 ldy #0
 sty signcount
lightrow:
 cpx #25
 bcs tailexit
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 ldy signbase
 stx signpos
 ldx signcount
 lda reflection,x
 sta (destptr),y
 iny
 lda reflection+1,x
 sta (destptr),y
 tya
 clc
 adc #5
 tay
 lda reflection,x
 sta (destptr),y
 iny
 lda reflection+1,x
 sta (destptr),y
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 lda #14
 sta (destptr),y
 dey
 sta (destptr),y
 ldy signbase
 sta (destptr),y
 iny
 sta (destptr),y
 inx
 inx
 stx signcount
 cpx #6
 beq tailexit
 ldx signpos
 inx
 jmp lightrow
tailexit:
 rts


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
 cmp lastdeck
 beq deckresume
 sta lastdeck
 tax
 lda fxlo,x
 sta fpx
 lda fxhi,x
 sta fpx+1
 lda fylo,x
 sta fpy
 lda fyhi,x
 sta fpy+1
 lda #0
 sta deckcount
 lda #25
 sta floorlim
 lda #1
 sta fidx
deckresume:
 ldy fidx
 cpy #16
 bcc deckslice
 jmp deckpaint
deckslice:
 lda fdist,y
 cmp rawdist
 bcc newsample
 jmp deckpaint
newsample:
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
 lda #80
 bcs plaindeck
 lda #90
plaindeck:
 ldx deckcount
 sta stripglyph,x
 lda deckrow
 sta striptop,x
 lda floorlim
 sta stripend,x
 ldy fidx
 lda fdist,y
 sta stripdepth,x
 inc deckcount
updatedeck:
 lda deckrow
 sta floorlim
pastslice:
 inc fidx
 inc fidx
 ldy fidx
 cpy #16
 bcs deckpaint
 jmp deckslice
deckpaint:
 lda #0
 sta stripidx
nextstrip:
 ldy stripidx
 cpy deckcount
 bcs deckno
 lda stripdepth,y
 cmp rawdist
 bcs deckno
 lda stripglyph,y
 sta floorstyle
 lda stripend,y
 sta striplimit
 ldx striptop,y
deckfill:
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 ldy column
 lda floorstyle
 sta (destptr),y
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 lda #8
 sta (destptr),y
 inx
 cpx striplimit
 bcc deckfill
 inc stripidx
 jmp nextstrip
deckno:rts

