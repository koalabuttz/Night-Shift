; One day = 65536 simulation ticks. 32 paths x 1024 departures.
; A walking step spans four ticks, an appointment spans 16 steps.
; The longest commute uses 48 steps plus at most 7 jitter and 8 delay.
; Only the last four departures in each direction can still be on foot.
cityinit:
 lda #0
 ldx #43
clearlocals:
 sta seedL,x
 dex
 bpl clearlocals
 lda #6
 sta districtN
 lda #1
 sta density
 lda $dc04
 eor #$58
 sta seedL
 lda $dc05
 eor #$93
 sta seedH
 lda #255
 sta keylast
 rts
residents:
 lda #0
 sta seenN
 sta walkN
 sta visibleN
 lda #255
 sta lastDist
 ; car pairs, avatar and the second pair for the detailed player coupe
 lda #8
 ldx acount
budgetcars:
 dex
 bmi nohuman
 ldy akind,x
 cpy #2
 bcs budgetcars
 sec
 sbc #1
 jmp budgetcars
nohuman:
 ldx finepage
 beq budgetset
 sec
 sbc #2
budgetset:
 sta spritecap
 lda acount
 sta visitor
 lda sx
 and #112
 lsr
 sta rankID
 lda sy
 and #112
 lsr
 lsr
 lsr
 lsr
 tay
 and #3
 ; sector Y contributes 64 bytes per row, patch for the upper half
 lsr
 ror
 ror
 and #192
 ora rankID
 sta rankID
 tya
 lsr
 lsr
 clc
 adc #>localindex
 sta rosterlist+2
 lda districtN
 sta routeleft
routecycle:
 ldx rankID
rosterlist: lda localindex,x
 sta route
 inc rankID
 eor seedL
 tax
 lda mix,x
 and #252
 clc
 adc stime
 sta timeA
 lda dayTick
 adc #0
 sta timeB
 and #63
 asl
 asl
 sta slotL
 lda timeA
 rol
 rol
 rol
 and #3
 ora slotL
 sta slotL
 lda timeB
 lsr
 lsr
 lsr
 lsr
 lsr
 lsr
 sta slotH
 lda timeA
 and #63
 lsr
 lsr
 sta age
slotcycle:
 lda slotL
 and density
 bne nextslot
 lda #0
 sta direction
 jsr traveler
 inc direction
 lda slotH
 eor #2
 sta slotH
 jsr traveler
 lda slotH
 eor #2
 sta slotH
nextslot:
 lda slotL
 bne slotaligned
 dec slotH
 lda slotH
 and #3
 sta slotH
slotaligned:
 dec slotL
 lda age
 clc
 adc #16
 sta age
 cmp #64
 bcc slotcycle
 dec routeleft
 beq shortlist
 jmp routecycle
shortlist:
 ; Pick the nearest person for SPACE after all replacement decisions.
 ldx visitor
pickhuman:
 cpx acount
 bcs endwalkers
 lda adepth,x
 cmp lastDist
 bcs notnearest
 sta lastDist
 stx nearID
 lda whoL,x
 sta lastL
 lda whoH,x
 sta lastH
 lda homeID,x
 sta lastRoute
 lda outfit,x
 sta lastColor
notnearest:
 inx
 jmp pickhuman
endwalkers:
 rts

traveler:
 lda inquiry
 bne travelkey
 inc seenN
travelkey:
 ; Build a reversible permutation of the 15-bit route/shift key.
 lda route
 asl
 asl
 ora slotH
 sta whichpath
 eor seedH
 tax
 lda mix,x
 eor slotL
 eor seedL
 sta identityL
 tax
 lda mix,x
 eor whichpath
 eor seedH
 and #127
 sta identityH
 clc
 adc identityL
 tax
 lda mix,x
 sta appearance
 and #7
 sta distancewalk
 lda age
 sec
 sbc distancewalk
 bcs activeage
 rts
activeage:
 sta distancewalk
 jsr recalled
 beq nohistory
 lda appearance
 eor identityH
 and #3
 clc
 adc #5
 sta hold
 lda waitsteps
 beq delayed
 lda identityL
 cmp pendingL
 bne delayed
 lda identityH
 cmp pendingH
 bne delayed
 lda distancewalk
 sec
 sbc pauseL
 cmp hold
 bcs delayed
 lda pauseL
 sta distancewalk
 jmp nohistory
delayed:
 lda distancewalk
 sec
 sbc hold
 bcs haswaited
 rts
haswaited:
 sta distancewalk
nohistory:
 ldx route
 lda length,x
 cmp distancewalk
 bcs onpavement
 rts
onpavement:
 lda inquiry
 beq addwalk
 lda direction
 ora #2
 sta activity
 jmp chooseleg
addwalk:
 inc walkN
chooseleg:
 ; Invert the distance for the homeward leg.
 lda direction
 beq goforward
 lda length,x
 sec
 sbc distancewalk
 jmp applybend
goforward:
 lda distancewalk
applybend:
 cmp bend,x
 bcc firstleg
 sec
 sbc bend,x
 sta secondstep
 lda bend,x
 jmp legready
firstleg:
 ldy #0
 sty secondstep
legready:
 ldy negA,x
 beq addfirst
 eor #255
 clc
 adc #1
addfirst:
 clc
 adc doorA,x
 sta objx
 lda secondstep
 ldy negB,x
 beq addsecond
 eor #255
 clc
 adc #1
addsecond:
 clc
 adc doorB,x
 sta objy
 lda turnaxis,x
 beq walkplaced
 ldy objx
 lda objy
 sta objx
 sty objy
walkplaced:
 lda inquiry
 beq offerwalker
 rts
offerwalker:
 ; Clip distant people, then use the regular depth-tested point projector.
 lda objx
 sec
 sbc camx
 clc
 adc #40
 cmp #81
 bcs visitorend
 lda objy
 sec
 sbc camy
 clc
 adc #40
 cmp #81
 bcs visitorend
 jsr project
 bcs visitorend
 lda objd
 cmp #41
 bcs visitorend
 ldx objx
 ldy objy
 jsr elevation
 sta objz
 jsr groundy
 cmp #198
 bcs visitorend
 sta savedY
 ldx acount
 cpx spritecap
 bcc appendperson
 ; Replace the farthest civilian only. Vehicles and player keep priority.
 ldx visitor
 lda objd
 sta farthest
 ldy #255
weigh:
 lda farthest
 cmp adepth,x
 bcs lighter
 lda adepth,x
 sta farthest
 txa
 tay
lighter:
 inx
 cpx acount
 bcc weigh
 cpy #255
 beq visitorend
 tya
 tax
 jmp personready
visitorend:
 rts
appendperson:
 inc acount
personready:
 lda savedY
 sta aby,x
 lda objd
 sta adepth,x
 lda objpx
 sta abx,x
 lda objpxhi
 sta abxh,x
 lda #3
 sta akind,x
 lda identityL
 sta whoL,x
 lda identityH
 sta whoH,x
 lda route
 sta homeID,x
 lda objx
 sta addressL,x
 lda objy
 sta addressH,x
 lda distancewalk
 sta gait,x
 lda appearance
 lsr
 lsr
 lsr
 and #7
 tay
 lda jackets,y
 sta outfit,x
 lda known
 beq persondone
 lda stime
 eor identityL
 and #31
 cmp #7
 bcs persondone
 lda #1
 sta outfit,x
persondone:
 rts

; Hidden RAM $d000-$dfff. Each identity owns a distinct bit. Bank out
; the I/O registers only during a protected read or write.
recalled:
 lda identityH
 and #7
 tax
 lda bitval,x
 sta flagbit
 lda identityH
 lsr
 lsr
 lsr
 ora #$d0
 sta memoryptr+1
 lda identityL
 sta memoryptr
 ldy #0
 php
 sei
 dec $01
 lda (memoryptr),y
 inc $01
 plp
 and flagbit
 sta known
 rts
greet:
 lda lastDist
 cmp #28
 bcs noone
 lda waitsteps
 bne noone
 lda lastL
 sta identityL
 lda lastH
 sta identityH
 jsr recalled
 bne familiar
 sei
 dec $01
 lda (memoryptr),y
 ora flagbit
 sta (memoryptr),y
 inc $01
 inc greetsL
 bne addfriend
 inc greetsH
addfriend:
 ldx nearID
 lda gait,x
 sta pauseL
 lda identityL
 sta pendingL
 lda identityH
 sta pendingH
 lda #44
 sta waitsteps
 lda #5
 bne feedback
familiar:
 lda #3
 bne feedback
noone:
 lda #2
feedback:
 sta $d020
 lda #16
 sta statustime
 rts
ledger: rts

mainend:
