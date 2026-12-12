; Joyride. Simulation lives in RAM below VIC, SID and CIA. The IRQ
; wrapper takes I/O off the bus for this call. All SID writes happen later.
.org $d000
worlddata:
.byte 97,92,103,97,63,35,47
.byte 34,46,72,89,103,72,21
.byte 0,0,128,0,64,128,64
.byte 0,0,2,1,2,1,0
; Each slot keeps its own damage, even when parked and later reused.
paintcars: .byte 10,7,3,13,4,8,14
models: .byte 0,1,2,3,0,1,2
limits: .byte 7,6,5,7
turns: .byte 4,3,3,5
traction: .byte 4,4,3,5
acceleration: .byte 2,3,4,3
timbre: .byte 1,1,0,2
initfleet:
 ldx #27
copyfleet:
 lda worlddata,x
 sta fleetX,x
 dex
 bpl copyfleet
 lda #34
 sta copx
 lda #0
 sta copdir
 lda #1
 sta access
 lda #0
 sta ride
 sta course
 rts

driveworld:
 lda stall
 beq mobile
 dec stall
 lda #0
 sta speed
 jmp citytick
mobile:
 lda impact
 beq unshaken
 dec impact
unshaken:
 lda grace
 beq vulnerable
 dec grace
vulnerable:
 lda alarm
 beq hornquiet
 dec alarm
hornquiet:
 lda px
 sta oldpx
 lda py
 sta oldpy
 lda pressed
 beq driveinput
 lda #0
 sta pressed
 lda driving
 beq change
 lda speed
 bmi reverseexit
 cmp #3
 bcs driveinput
 bcc change
reverseexit:
 cmp #$fe
 bne driveinput
change:
 jsr usecar
driveinput:
 lda #0
 sta slide
 lda driving
 bne vehicle
 lda #5
 sta steeramt
 lda #0
 sta speed
 lda joy
 and #1
 beq walkback
 lda #3
 sta speed
 jmp steering
walkback:
 lda joy
 and #2
 beq skipreverse
 lda #$fe
 sta speed
 jmp steering
skipreverse: jmp steering
vehicle:
 ldx ride
 ldy models,x
 lda turns,y
 sta steeramt
 lda speed
 bmi tractioninput
 cmp #3
 bcc tractioninput
 lda joy
 and #16
 beq tractioninput
 lda #1
 sta slide
 lda #7
 sta steeramt
 lda ticks
 and #7
 bne steering
 dec speed
 jmp steering
tractioninput:
 lda joy
 and #2
 beq pushgas
 lda ticks
 and #1
 bne steering
 lda speed
 cmp #$fe
 beq steering
 dec speed
 jmp steering
pushgas:
 lda joy
 and #1
 beq coast
 dec accel
 lda accel
 bpl steering
 lda acceleration,y
 sta accel
 lda limits,y
 sta topspeed
 lda dents,x
 cmp #3
 bcc motorok
 dec topspeed
 dec topspeed
motorok:
 lda speed
 bmi quicken
 cmp topspeed
 beq steering
 bcc quicken
 dec speed
 jmp steering
quicken:
 inc speed
 jmp steering
coast:
 lda #0
 sta accel
 lda ticks
 and #7
 bne steering
 lda speed
 beq steering
 bmi upzero
 dec speed
 jmp steering
upzero:
 inc speed
steering:
 lda joy
 and #12
 beq centerwheel
 cmp #12
 beq centerwheel
 cmp #4
 beq leftwheel
 lda steeramt
 bne wheelset
leftwheel:
 lda #0
 sec
 sbc steeramt
wheelset:
 sta steeringrate
 jmp applywheel
centerwheel:
 lda steeringrate
 beq cameraease
 bmi unwind
 dec steeringrate
 bpl applywheel
unwind:
 inc steeringrate
applywheel:
 lda yaw
 ldx speed
 bmi backwheel
 clc
 adc steeringrate
 jmp setwheel
backwheel:
 sec
 sbc steeringrate
setwheel:
 sta yaw
cameraease:
 ; Follow the body with bounded angular lag. The velocity vector can
 ; lag farther on the handbrake, then progressively recover grip.
 lda yaw
 sec
 sbc cyaw
 cmp #29
 bcc camrate
 cmp #228
 bcs camrate
 cmp #128
 lda yaw
 bcs rightsnap
 sec
 sbc #28
 jmp snapbehind
rightsnap:
 clc
 adc #28
 jmp snapbehind
camrate:
 lda cyaw
 ldx #3
 jsr approach
snapbehind:
 sta cyaw
 lda driving
 beq lockedcourse
 lda speed
 bmi lockedcourse
 cmp #3
 bcc lockedcourse
 ldx ride
 ldy models,x
 ldx traction,y
 lda slide
 beq getcourse
 ldx #2
getcourse:
 lda course
 jsr approach
 jmp savecourse
lockedcourse:
 lda yaw
savecourse:
 sta course
 jmp motion
approach:
 sta i_tmp
 stx i_cell
 lda yaw
 sec
 sbc i_tmp
 bmi approachleft
 cmp i_cell
 bcc caught
 lda i_tmp
 clc
 adc i_cell
 rts
approachleft:
 clc
 adc i_cell
 bpl caught
 lda i_tmp
 sec
 sbc i_cell
 rts
caught:
 lda yaw
 rts
; Old movement integrator, including fixed-point fractions and wall checks.
@motion
blocked:
 lda driving
 beq simtraffic
 lda speed
 bmi simtraffic
 cmp #4
 bcc simtraffic
 jsr dent
simtraffic:
 lda driving
 beq citytick
 ldx ride
 lda px
 sta fleetX,x
 lda py
 sta fleetY,x
 lda yaw
 sta fleetDir,x
 jsr bumpcars
 jsr furniture
citytick:
 jsr restyle
 jsr commuters
 jsr pursuit
 rts

usecar:
 lda driving
 bne abandon
 jmp borrow
abandon:
 lda #255
 sta ride
 lda #0
 sta steeringrate
 sta slide
@exit
borrow:
 ldx #6
 lda #9
 sta closest
findcar:
 lda fleetX,x
 sec
 sbc px
 jsr absdrive
 sta i_tmp
 lda fleetY,x
 sec
 sbc py
 jsr absdrive
 clc
 adc i_tmp
 cmp closest
 bcs notclose
 sta closest
 stx candidate
notclose:
 dex
 bpl findcar
 lda closest
 cmp #9
 bcs nocars
 ldx candidate
 lda bitval,x
 and access
 bne mine
 lda bitval,x
 ora access
 sta access
 jsr trouble
 ldx candidate
mine:
 stx ride
 lda #0
 sta autoLane,x
 sta pfx
 sta pfy
 sta speed
 sta steeringrate
 sta accel
 lda fleetX,x
 sta px
 sta oldpx
 lda fleetY,x
 sta py
 sta oldpy
 lda fleetDir,x
 sta yaw
 sta cyaw
 sta course
 lda #1
 sta driving
nocars:
 rts
absdrive:
 bpl absoff
 eor #255
 clc
 adc #1
absoff:
 rts
dent:
 lda impact
 bne dentexit
 ldx ride
 inc dents,x
 bne hitnoise
 dec dents,x
hitnoise:
 lda #11
 sta impact
 lda #$fe
 sta speed
dentexit:
 rts
trouble:
 lda #80
 sta alarm
 lda #180
 sta escape
 lda #0
 sta screened
 lda wanted
 cmp #3
 bcs trdone
 inc wanted
trdone:
 rts
bumpcars:
 ldx #6
checkcollision:
 cpx ride
 beq nextvehicle
 lda fleetX,x
 sec
 sbc px
 clc
 adc #3
 cmp #7
 bcs nextvehicle
 lda fleetY,x
 sec
 sbc py
 clc
 adc #3
 cmp #7
 bcs nextvehicle
 lda speed
 bmi donecars
 cmp #2
 bcc donecars
 lda grace
 bne donecars
 lda #25
 sta grace
 lda #24
 sta stalled,x
 inc dents,x
 jsr dent
 jsr trouble
 rts
nextvehicle:
 dex
 bpl checkcollision
donecars:
 rts
furniture:
 lda speed
 bmi nodamage
 cmp #2
 bcc nodamage
 ldx #9
strike:
 lda broken,x
 bne unhit
 lda furnx,x
 sec
 sbc px
 clc
 adc #2
 cmp #5
 bcs unhit
 lda furny,x
 sec
 sbc py
 clc
 adc #2
 cmp #5
 bcs unhit
 inc broken,x
 lda #8
 sta impact
 dec speed
 jsr trouble
 rts
unhit:
 dex
 bpl strike
nodamage:
 rts
; Traffic uses the two carriageways in opposite directions.
; A blocked vehicle waits until its predicted next step clears.
lowX: .byte 0,35,29
highX: .byte 0,97,103
lowY: .byte 0,27,21
highY: .byte 0,97,103
commuters:
 ldx #5
roaduser:
 stx caridx
 ldy autoLane,x
 bne autoturn
 jmp skiptraffic
autoturn:
 lda stalled,x
 beq trytraffic
 dec stalled,x
 jmp skiptraffic
trytraffic:
 txa
 eor ticks
 and #1
 beq trgo
 jmp skiptraffic
trgo:
 cpx #3
 bne trstep
 lda ticks
 and #2
 bne skiptraffic
trstep:
 lda fleetX,x
 sta nextX
 lda fleetY,x
 sta nextY
 lda fleetDir,x
 beq trnorth
 cmp #64
 beq treast
 cmp #128
 beq trsouth
 dec nextX
 lda nextX
 cmp lowX,y
 bne swept
 beq bendroad
trnorth:
 inc nextY
 lda nextY
 cmp highY,y
 bne swept
 beq bendroad
treast:
 inc nextX
 lda nextX
 cmp highX,y
 bne swept
 beq bendroad
trsouth:
 dec nextY
 lda nextY
 cmp lowY,y
 bne swept
bendroad:
 lda #1
 sta turning
swept:
 jsr roomahead
 ldx caridx
 bcs leavepos
 lda nextX
 sta fleetX,x
 lda nextY
 sta fleetY,x
 lda turning
 beq leavepos
 ldy autoLane,x
 lda fleetDir,x
 clc
 adc turnby,y
 sta fleetDir,x
leavepos:
 lda #0
 sta turning
skiptraffic:
 dex
 beq trafficend
 jmp roaduser
trafficend:
 rts
turnby: .byte 0,192,64
roomahead:
 lda driving
 bne movingonly
 lda nextX
 sec
 sbc px
 clc
 adc #3
 cmp #7
 bcs movingonly
 lda nextY
 sec
 sbc py
 clc
 adc #3
 cmp #7
 bcc noroom
movingonly:
 ldx #6
roomcheck:
 cpx caridx
 beq nextroom
 lda fleetX,x
 sec
 sbc nextX
 clc
 adc #4
 cmp #9
 bcs nextroom
 lda fleetY,x
 sec
 sbc nextY
 clc
 adc #4
 cmp #9
 bcc noroom
nextroom:
 dex
 bpl roomcheck
 clc
 rts
noroom:
 sec
 rts
; Patrol or pursue along the street grid. Cross to another avenue at
; a real junction. Close pressure fills the arrest meter.
pursuit:
 lda wanted
 bne chase
 lda ticks
 and #1
 bne patrolend
 lda copx
 cmp #34
 bne eastavenue
 lda copyy
 cmp #99
 bcc patnorth
eastavenue:
 lda copyy
 cmp #99
 bne southroad
 lda copx
 cmp #98
 bcc pateast
southroad:
 lda copx
 cmp #98
 bne backwest
 lda copyy
 cmp #23
 bcs patsouth
backwest:
 lda copx
 cmp #34
 beq patnorth
 bcc pateast
 dec copx
 lda #192
 bne facepat
patnorth:
 inc copyy
 lda #0
 beq facepat
pateast:
 inc copx
 lda #64
 bne facepat
patsouth:
 dec copyy
 lda #128
facepat:
 sta copdir
patrolend:
 rts
chase:
 lda copx
 sec
 sbc px
 jsr absdrive
 sta i_tmp
 lda copyy
 sec
 sbc py
 jsr absdrive
 clc
 adc i_tmp
 sta proximity
 cmp #5
 bcs distant
 inc contact
 lda contact
 cmp #40
 bcc chaseend
 lda #65
 sta stall
 inc arrests
 jsr clearheat
 rts
chaseend:
 rts
distant:
 lda contact
 beq leavegap
 dec contact
leavegap:
 lda #0
 sta screened
 lda proximity
 cmp #29
 bcs faraway
 jsr occluded
 beq closer
 inc screened
 dec escape
 beq clearheat
faraway:
 dec escape
 beq clearheat
 jmp chasegate
closer:
 lda #180
 sta escape
chasegate:
 lda wanted
 cmp #3
 bcs plan
 cmp #2
 beq faster
 lda ticks
 and #1
 bne chaseend
 beq plan
faster:
 lda ticks
 and #3
 beq chaseend
 bne plan
clearheat:
 lda #0
 sta screened
 sta contact
 sta alarm
 sta wanted
 lda #34
 sta copx
 lda #83
 sta copyy
 lda #0
 sta copdir
 rts
; Sample the midpoints of the sight line and both of its halves.
; A corner gives twice the escape credit of pure distance.
occluded:
 lda px
 clc
 adc copx
 lsr
 sta oldpx
 lda py
 clc
 adc copyy
 lsr
 sta oldpy
 tax
 lda oldpx
 jsr cell_sim
 bne occludedend
 lda oldpy
 clc
 adc py
 lsr
 tax
 lda oldpx
 clc
 adc px
 lsr
 jsr cell_sim
 bne occludedend
 lda oldpy
 clc
 adc copyy
 lsr
 tax
 lda oldpx
 clc
 adc copx
 lsr
 jsr cell_sim
occludedend:
 rts
plan:
 lda px
 sta targetX
 lda py
 sta targetY
 ; In the same avenue, or on the same cross street, drive directly.
 lda copx
 jsr avenue
 sta myavenue
 lda px
 jsr avenue
 sta youravenue
 bne vistest
 lda py
 jsr crossroad
 sta theirroad
 lda copyy
 jsr crossroad
 cmp theirroad
 beq direct
 lda myavenue
 bne approachcross
 lda copx
 jsr nearestside
 sta targetX
 lda copyy
 jsr crossroad
 sta targetY
 jmp direct
approachcross:
 sta targetX
 lda theirroad
 sta targetY
 jmp direct
vistest:
 cmp myavenue
 beq direct
 lda copyy
 jsr crossroad
 sta targetY
 lda youravenue
 sta targetX
direct:
 lda targetY
 sec
 sbc copyy
 jsr absdrive
 sta i_tmp
 lda targetX
 sec
 sbc copx
 jsr absdrive
 cmp i_tmp
 bcc chvertical
 jsr chhorizontal
 bcc directend
 jmp chvertical
chvertical:
 lda targetY
 cmp copyy
 beq chhorizontal
 bcc decsouth
 lda copyy
 clc
 adc #1
 ldy #0
 beq trycy
decsouth:
 lda copyy
 sec
 sbc #1
 ldy #128
trycy:
 sta i_new
 tax
 lda copx
 jsr cell_sim
 bne chhorizontal
 lda i_new
 sta copyy
 sty copdir
directend:
 rts
chhorizontal:
 lda targetX
 cmp copx
 beq chfail
 bcc decwest
 lda copx
 clc
 adc #1
 ldy #64
 bne trycx
decwest:
 lda copx
 sec
 sbc #1
 ldy #192
trycx:
 sta i_new
 ldx copyy
 jsr cell_sim
 bne chfail
 lda i_new
 sta copx
 sty copdir
 clc
 rts
chfail:
 sec
 rts
avenue:
 cmp #24
 bcc nearleft
 cmp #40
 bcc nearleft
 cmp #88
 bcs nearright
 lda #0
 rts
nearestside:
 cmp #64
 bcs nearright
nearleft:
 lda #34
 rts
nearright:
 lda #98
 rts
crossroad:
 cmp #45
 bcc southern
 cmp #83
 bcs northern
 lda #67
 rts
southern:
 lda #24
 rts
northern:
 lda #100
 rts
@trim
driveend:
