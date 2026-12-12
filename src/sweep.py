"""Street column specializations."""
import re
def apply(src,T,D,pointers):
    def change(a,b):
        nonlocal src
        assert a in src,a
        src=src.replace(a,b)
    def replace(a,b,c):
        nonlocal src
        i=src.index(a);j=src.index(b,i+len(a));src=src[:i]+c+'\n'+src[j:]
    # Keep the pixel codes on screen unchanged. Bits 0..4 and bit 7
    # happen to distinguish every entry in this panorama dictionary.
    codes=set(T['panos'])|{255}
    def index(c):return (c*2+(c>>7))&63
    assert len(set(map(index,codes)))==len(codes)
    for k in ('charlo','charhi','skyink'):
        raw=T[k];compact=bytearray(64)
        for c in codes:compact[index(c)]=raw[c] if c!=255 else 14 if k=='skyink' else raw[64]
        T[k]=bytes(compact)
    assert T['glyphs'][512:520]==bytes(8)
    replace(' lda (roofptr),y\n tax\n lda skyink,x','cliprim:', ''' lda (roofptr),y
 cmp #128
 rol
 and #63
 tax
 lda skyink,x
 jmp cliprim
darkback:
 ldx #63
 lda #14''')
    replace(' cpx #255\n bne fetchbackground','fetchbackground:','')
    # Encode all 40 slopes for flat source bytes with an eight-byte
    # sliding window. Three 80-byte strips cover 960 bytes of edge shapes.
    # Zero is the original stroke table, also used by the fallback.
    mask=T['rimMask'];stroke=T['rimStroke']
    blank=[64,36,165]
    strips=bytes(v&a|b for v in [0,85,255] for a,b in zip(mask,stroke))
    for k,tile in enumerate(blank):
        assert T['glyphs'][tile*8:tile*8+8]==bytes([[0,85,255][k]])*8
    T['rimStroke']=strips
    T['edgeoffset']=bytes(0 if i in (index(64),index(255)) else
                          80 if i==index(36) else 160 if i==index(165) else 255 for i in range(64))
    change(' inc rimdirty\n', ''' inc rimdirty
 lda edgeoffset,x
 cmp #255
 beq normalrim
 adc slope
 tax
 tya
 asl
 asl
 asl
 tay
 bcc earlylane
'''+'\n'.join(f' lda rimStroke+{j},x\n sta stagechars+{256+j},y' for j in range(8))+'''
 rts
earlylane:
'''+'\n'.join(f' lda rimStroke+{j},x\n sta stagechars+{j},y' for j in range(8))+'''
 rts
normalrim:
''')
    # Put emitter constants back into the pool so routines can grow.
    title=re.search(r'^booktext: .byte (.*)$',src,re.M)
    T['booktext']=bytes(map(int,title[1].split(',')))
    change(title[0],'')
    # The coordinate along the hit axis is already measured by the grid cell.
    # The selected boundary is its low edge on an increasing ray and
    # its high edge on a decreasing ray. Preserve Y-first ties.
    change(' lda #0\n sta nxsteps\n sta nysteps\n','')
    change(' inc nxsteps\n','')
    change(' inc nysteps\n','')
    replace(' lda nxsteps\n',' ldx ax\n jmp getrange',''' txa
 and #15
 asl
 asl
 asl
 ldy stepx
 bmi westside
 sec
 sbc camx
 jmp measuredx
westside:
 eor #255
 sec
 adc camx
 sec
 sbc #8
measuredx:''')
    replace(' lda nysteps\n',' ldx ay\ngetrange:', ''' txa
 and #$f0
 lsr
 ldy stepy
 bmi southside
 sec
 sbc camy
 jmp measuredy
southside:
 eor #255
 sec
 adc camy
 sec
 sbc #8
measuredy:''')
    # Delete the two gap immediates and their per-frame patches.
    for a in ['x','y']:
        for sign in ['minus','plus']:
            name='gap'+a+sign
            src=re.sub(r'^'+name+r': ld[ay] #0\n sta gap'+a+r'\n','',src,flags=re.M)
            change('sta '+name+'+1\n','')
    # Reuse a single plane comparison for the roof, plinth and curb.
    # A clipped roof or missing curb disables only its own derivative.
    D.update(sameplane=0xe5,accentcol=0xe6,colleft=0x2a,xtmp=0x2b)
    change(' sta oldgap\n sta reusegap',' sta reusegap')
    change(' lda side\n cmp prevside\n bne blockend\n lda wallgap\n cmp prevdepth\n bne blockend',''' lda sameplane
 beq blockend
 lda prevcurb
 bmi blockend''')
    change(' sta prevcurb\n lda wallgap\n sta prevdepth\n lda side\n sta prevside',' sta prevcurb')
    change(' sta curbcut\n sta prevside',' sta curbcut\n sta prevcurb')
    change(' sta roofcut\n sta oldgap',' sta roofcut')
    change(' lda oldgap\n cmp wallgap\n bne flatpitch\n lda side\n cmp oldedge\n bne flatpitch',''' lda sameplane
 beq flatpitch
 lda roofcut
 bmi flatpitch''')
    change(' lda wallgap\n sta oldgap\n lda side\n sta oldedge\n lda roofY',' lda roofY')
    T['tilts']=bytes(T['pitchstart'][k] for k in T['tilts'])
    del T['pitchstart']
    change(' ldx #2\n lda sameplane',' ldx #39\n lda sameplane')
    change(' lda pitchstart,x',' txa')
    # Compute the marquee centre just once when its bay opens.
    change('inorder:\n sta winright','''inorder:
 sta winright
 clc
 adc winleft
 ror
 lsr
 lsr
 sta accentcol
 lda winright''')
    replace('neonsign:', ' lda bot\n sec\n sbc top','''neonsign:
 lda accentcol
 cmp column
 bne nosign
 lda mat
 cmp #7
 bcs nosign
 lda depth
 cmp #30
 bcs nosign''')
    # Compute the right endpoint after evaluating the left. jambdepth
    # had no consumer. Only the second endpoint changes with material.
    assert set(T['leftinset'][1:])=={1}
    del T['leftinset']
    replace(' lda wallbay\n clc\n adc leftinset,x',' cmp winleft\n bcs inorder',''' lda wallbay
 ora #1
 jsr windowend
 sta winleft
 ldx mat
 lda wallbay
 ora rightinset,x
 jsr windowend''')
    change(' lda wallbay\n lsr\n lsr\n lsr\n sta tmp\n lda wallplane',' lda wallplane\n eor wallbay')
    change(' lsr\n eor tmp\n and #7\n sta tmp',' lsr\n and #7\n sta tmp')
    # Column index advances by four multicolour pixels.
    del T['windowX']
    change(' ldx column\n lda windowX,x\n sta colleft', ' lda column\n asl\n asl\n sta colleft')
    # Fast full-cell path for interiors and cached bay materials.
    change(' cmp #4\n bcc endbounded\n lda #4\nendbounded:', ''' cmp #4
 bcc endbounded
 ldx colleft
 cpx mullion
 beq fullmullion
 cpx winleft
 bcc rightonly
 lda #4
 bne paneindex
fullmullion:
 lda #7
 bne paneindex
rightonly:
 lda #4
endbounded:''')
    # Hoist the bounds on the North Quay routine when out of range.
    change('geometry:\n','''geometry:
 lda #$4c
 ldx camy
 cpx #68
 bcc nodeck
 lda #$2c
nodeck:
 sta checkdeck
''')
    change('checkdeck:\ndeck:\n lda camy\n cmp #68\n bcc deckskip','checkdeck: jmp deckskip\ndeck:\n lda camy')
    # Use an absolute JSR to enter the wall chain. Keep the old return
    # opcode in place until its end row changes.
    change(' lda wlow,x\n sta restore+1',''' cpx patchedend
 beq keepend
 lda #$b9
restore:sta $ffff
 stx patchedend
 lda wlow,x
 sta restore+1''')
    change('patchend:sta $ffff\n ldx top','patchend:sta $ffff\nkeepend:\n ldx top')
    change(' sta tabptr\n lda whigh,x\n sta tabptr+1\n ldx column\n ldy bandkey\n jsr jumpwall\n lda #$b9\nrestore:sta $ffff',''' sta enterwall+1
 lda whigh,x
 sta enterwall+2
 ldx column
 ldy bandkey
enterwall: jsr $ffff''')
    # wrow25 already terminates the chain, initialize the restore target there.
    change('restore:sta $ffff','restore:sta wrow25')
    change('jumpwall:jmp (tabptr)','patchedend: .byte 255')
    # Advance dynamic reflection colour once for the entire run. Branch into
    # the last N stores via a tiny local relative branch table, no stack use.
    colorstores=[]
    for i in range(10,25):
        st='sta $%04x,x'%(0x400+40*i)
        colorstores.append(st)
        change('lda laneshine\n'+st+'\n','')
    T['shadejump']=bytes(range(0,45,3))
    change('yes_road:\n','yes_road:\nlda shadejump-9,x\nsta shadebranch+1\n')
    change('noground:\nldx bot','''lda laneshine
shadebranch: bne shadechain
shadechain:
'''+ '\n'.join(colorstores)+'\nnoground:\nldx bot')
    change('phaseok:\n inc column\n ldx column', 'phaseok:\n ldx column\n inx\n stx column')
    # Retire both saved gaps after converting the DDA to cell positions.
    for sign in ['plus','minus']:
        change('gapy'+sign+': ldy #0\n sty gapy\n','')
    # Expand the small products only once. Avoid spelling them out in
    # each ray setup. X/Y magnitudes are always <= 15.
    replace('goty:\n sta err','rayloop:', '''goty:
 sta err
 lda mul8,x
 sta erry
 ldx ay
 lda mul8,x
 sta errx
 ldx camcell
 lda ay
 beq rayonlyx
 lda err''')
    # Ray directions are ordered. First choose wall orientation from the
    # occupied cell and remember the exact plane for window projection.
    # Reuse the projection when distance, side, gain and material agree.
    replace('projectface:\n','runface:', '''projectface:
 ldx column
 ldy wallgap
 beq touchingwall
 lda side
 bne isy
xnorm: lda $ffff,x
 jmp gainready
isy:
ynorm: lda $ffff,x
gainready:
 cpy reusegap
 bne newplane
 ldx side
 cpx reuseside
 bne newplane
 cmp basegain
 bne newgain
 ldx mat
 cpx reusemat
 bne newgain''')
    replace('freshscale:', 'knownscale:', '''newgain:
 ldx #1
 bne freshscale
newplane:
 sty reusegap
 ldx side
 stx reuseside
 ldx #0
freshscale:
 stx sameplane
 sta basegain
 ldx mat
 stx reusemat
 sec
 sbc loggap,y
 bcs knownscale
 lda #0
 beq knownscale
touchingwall:
 lda #255
 sta reusegap
 lda #0
 sta sameplane
 lda #255''')
    # Precompute the active story class and light bit for this eye.
    change(' sta groundlog\n lda #0',''' sta groundlog
 lda eyeclass,x
 sta setband+1
 lda #0
 cpx #4
 bcc ordinaryeye
 cpx #8
 bcs ordinaryeye
 lda #16
ordinaryeye:
 sta lightstory+1
 lda #0''')
    change(' lda gainclass,x\n ldx eye\n clc\n adc eyeclass,x',' lda gainclass,x\n clc\nsetband: adc #0')
    replace(' lda baystyles,x\n ldx eye', 'fixedlight:', ' lda baystyles,x\nlightstory: ora #0')
    # Both eye-space tests are geometrically clipped by the same lens
    # bound. An out-of-table return of 210 is beyond either side of the
    # viewport. Clip before loading either table pointer.
    change('scalejamb:\n tay','''scalejamb:
 cmp xlimit-1,x
 bcs outsidewindow
 tay''')
    change('qprojectpoint: lda xplo-1,x','''qprojectpoint:
 tya
 cmp xlimit-1,x
 bcs projfail
 lda xplo-1,x''')
    change(' jsr npcscale',' lda (tabptr),y')
    replace('npcscale:', 'cityinit:', '')
    # Inline sign removal only on frequently projected endpoints.
    for i,tag in enumerate(['jambview:','objectview:','groundy:','qproject:']):
        start=src.index(tag)
        pos=src.index(' jsr absolute',start)
        src=src[:pos]+f''' bpl ispositive{i}
 eor #255
 clc
 adc #1
ispositive{i}:'''+src[pos+len(' jsr absolute'):]
    change(' sta rayang\n tay',' tay')
    change(' lda rayang\n lsr',' tya\n lsr')
    # The lower run has at most fifteen glyph stores, so a branch
    # displacement can replace the two-byte jump vector.
    T['mul8']=bytes(range(0,128,8))
    T['streetbranch']=bytes(range(0,90,6))
    replace('lda streetlo-9,x','lda skyphase\nand #3','''lda streetbranch-9,x
sta downjmp+1''')
    change('downjmp: jmp $ffff','downjmp: bpl streetentry9')
    for lab in ('streetlo','streethi'):
        src=re.sub('^'+lab+r': \.byte [^\n]+\n','',src,flags=re.M)
    # BPL sees the nonnegative column (0..39), BNE sees nonzero ink.
    # Choose the column's ink with the bay rather than reloading the
    # pointer later. Encode the wet/dry selector as 4 or 0.
    change(' sta wetphase\n lda #255\n sta prioraxis', ' sta wetphase\n lda #14\n sta laneshine\n lda #255\n sta prioraxis')
    change(' lda homeink+1\n sta paintptr+1\n jmp gotink', ''' lda homeink+1
 sta paintptr+1
 ldy #1
 lda (paintptr),y
 ora #8
 sta laneshine
 lda #4
 sta wetphase
 jmp gotink''')
    change('unlit:\n lda #<blueink','unlit:\n lda #14\n sta laneshine\n lda #<blueink')
    replace('ldx wetphase\nbeq dimreflection','ldx column\ndownjmp:', '''ora wetphase
tay''')
    # Avoid recomputing both material pointers in the interior of a pane.
    # Invalidate when projecting a different bay.
    change('projectbay:\n', 'projectbay:\n lda #255\n sta previousshape\n')
    D['previousshape']=D['gapx']
    change('paneindex:\n sta wetphase', '''paneindex:
 cmp previousshape
 beq projectface
 sta previousshape
 sta wetphase''')
    # Reuse a *surface* hit, even if the angular vector changed. A solid
    # tile seen from the same origin along the same axis has only one
    # accessible face. Keep its gap, material, bay and projected jambs.
    # Range still needs the new vector and fish correction. Cached spans
    # and recessed glass do not participate in this one-entry cache.
    D['hitcell']=D['gapy']
    change('nextcol:\nlda camx','nextcol:\n lda camcell\n sta hitcell\nlda camx')
    change(' beq walkray\n tax',' beq walkray\n ldx camcell\n stx hitcell\n tax')
    change('shopfront:\n lda #6','shopfront:\n ldx camcell\n stx hitcell\n lda #6')
    change('hitx:\n cpy #6','''hitx:
 cpx hitcell
 bne firstx
 lda side
 bne firstx
 ldx ax
 inc repeated
 lda wallgap
 jmp revisited
firstx:
 stx hitcell
 cpy #6''')
    change('normalhity:\n sty mat','''normalhity:
 cpx hitcell
 bne firsty
 lda side
 beq firsty
 ldx ay
 inc repeated
 lda wallgap
 jmp revisited
firsty:
 stx hitcell
 sty mat''')
    change('getrange:\n sta wallgap','getrange:\n sta wallgap\nrevisited:')
    # A repeat bypasses both the projected bay and the plane signature.
    change('gainready:\n cpy reusegap', '''gainready:
 ldx repeated
 beq planesignature
 cmp basegain
 beq runface
 bne newgain
planesignature:
 cpy reusegap''')
    # Share identical read-only regions. Neither table is ever written.
    assert T['gapmul']==T['mulQ']
    del T['mulQ']
    change(' lda mulQ,y',' lda gapmul,y')
    assert T['skycolor3']==T['skycolor4']
    del T['skycolor4']
    change('lda skycolor4,y','lda skycolor3,y')
    # For patterned sky tiles whose 8 bytes are mostly constant, specialize
    # the handful of outlier scanlines. Use the general routine at far right.
    def variant(tile,fill,bank,tag):
        body=[tag+':',' tya',' asl',' asl',' asl',' tay',' ldx slope']
        data=T['glyphs'][8*tile:8*tile+8]
        for j,v in enumerate(data):
            if v==fill:
                body.append(f' lda {bank}+{j},x')
            else:
                body.extend([f' lda #{v}',f' and rimMask+{j},x',f' ora rimStroke+{j},x'])
            body.append(f' sta stagechars+{j},y')
        body.append(' rts')
        return '\n'.join(body)
    T['navyedge']=bytes(64&a|b for a,b in zip(mask,stroke))
    hot=[(161,64,'navyedge'),(163,0,'rimStroke'),(162,0,'rimStroke')]
    # Pick slots by the skyline dictionary, outside the timed loop.
    dispatch=[' cpy #32',' bcs fetchbackground']
    bodies=[]
    for tile,v,bank in hot:
        label=f'skyspecial{tile}'
        dispatch.extend([f' cpx #{index(tile)}',f' bne else{tile}',f' jmp {label}',f'else{tile}:'])
        bodies.append(variant(tile,v,bank,label))
    change('normalrim:\n','normalrim:\n'+'\n'.join(dispatch)+'\n')
    change('plainrim: .byte 0,0,0,0,0,0,0,0','\n'.join(bodies))
    # The shape index and the run's wet-ink selector are independent.
    # A 32-byte palette avoids the extra indirect read in every column.
    T['puddle']=bytes(T['panecolors'][o+1]|8 for o in pointers['pclo'][1])
    change('fixedlight:\n tax','fixedlight:\n tax\n lda puddle,x\n sta setshine+1')
    change(' sta previousshape\n sta wetphase\n tax\n beq unlit',' sta previousshape\n tax\n beq unlit')
    change(' ldy #1\n lda (paintptr),y\n ora #8\n sta laneshine','setshine: lda #0\n sta laneshine')
    change('unlit:\n lda #14','unlit:\n stx wetphase\n lda #14')
    # Avoid repeating the per-column clipping checks after returning
    # from the wall strip. Draw the leading partial row before the run.
    replace('keepend:\n ldx top',' ldx bot\n ldy basecut', '''keepend:
 ldx top
 lda roofcut
 bmi same_start
 cpx bot
 beq same_start
 lda rowlo,x
 sta destptr
 lda rowhi,x
 sta destptr+1
 jsr trimroof
 ldx top
 inx
same_start:
 lda wlow,x
 sta enterwall+1
 lda whigh,x
 sta enterwall+2
 ldx column
 ldy bandkey
enterwall: jsr $ffff
skiprim:''')
    # The same cell correction is used on the positive and negative
    # sides of each diagonal. Compile shifted camera offsets once.
    change('nextcol:\n lda camcell','''nextcol:
 lda camx
 sec
 sbc #8
 sta xback+1
 lda camy
 sec
 sbc #8
 sta yback+1
 lda camcell''')
    for axis in ['x','y']:
        change(f' eor #255\n sec\n adc cam{axis}\n sec\n sbc #8\nmeasured{axis}:',f' eor #255\n sec\n{axis}back: adc #0\nmeasured{axis}:')
    return src


def validate(sy,T):
    # The patched relative branches jump over whole sequences of stores.
    # Verify instruction widths and destinations after final assembly.
    assert len(T['rimStroke'])==240
    assert len(T['streetbranch'])==16 and len(T['shadejump'])==15
    assert sy['shadebranch']-2 == sy['downjmp']+2+T['streetbranch'][15]
    assert sy['shadechain']==sy['shadebranch']+2
    assert sy['noground']-sy['shadechain']==45
    for i in range(15):
        assert sy['streetentry'+str(9+i)]==sy['downjmp']+2+T['streetbranch'][i]
        assert T['shadejump'][i]==3*i
