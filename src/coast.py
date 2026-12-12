"""Coast compiler pass. All hot paths are ordinary NMOS 6502 instructions.
The assembler resolves the generated labels once the final layout is known.
"""
def envelopes(t):
    lo=[25]*84;hi=[0]*84
    for eye in sorted({h+e for h in t['ramp'] for e in (3,4)}):
        for gain in range(256):
            b=t['eyeclass'][eye]+t['gainclass'][gain]
            g=gain+t['logheight'][12+eye]
            foot=t['groundrise'][g] if g<256 else 255
            bot=foot>>2 if foot<128 else 25
            for z in t['heights'][1:7]:
                h=z-eye;g=t['logheight'][12+h]+gain
                y=76 if not h else 198 if h<0 else -1
                if h and g<256:y=min(198,76+(-1 if h>0 else 1)*t['pow2'][g])
                top=max(0,y//8+1)
                if bot>top:lo[b]=min(lo[b],top);hi[b]=max(hi[b],bot)
    return lo,hi

def apply(src,T,D,pointers):
    def change(a,b):
        nonlocal src
        assert a in src,a
        src=src.replace(a,b)
    def cut(a,b,c):
        nonlocal src
        start=src.index(a);end=src.index(b,start+len(a))
        src=src[:start]+c+'\n'+src[end:]
    # Interleave the four eye heights so distant, short buildings form
    # a suffix of keys. An upper bound on every visible row under each
    # key lets us drop the tail of the band lookup for outer rows.
    lo,hi=envelopes(T)
    order=sorted(range(84),key=lambda b:(b%21,b//21))
    T['eyeclass']=bytes(k//21 for k in T['eyeclass'])
    T['gainclass']=bytes(k*4 for k in T['gainclass'])
    bands=bytearray()
    edits=[]
    for row in range(25):
        used=max(i for i,b in enumerate(order) if lo[b]<=row<hi[b])+1
        edits.append((used,row,len(bands)))
        bands.extend(T['wallbands'][84*row+b] for b in order[:used])
        change(f'wrow{row}: lda wallbands+{row*84},y\ntay',f'wrow{row}: ldy #0')
    T['wallbands']=bytes(bands)
    change('ldy bandkey\nwrow','wrow')
    change('wrow25: lda wallbands,y','wrow25: ldy #0')
    change(' lda #$b9\nrestore:', ' lda #$a0\nrestore:')
    # Specialize the unrolled wall for this band. The row opcode can
    # independently be patched to RTS by the bottom clipper. Its operand
    # is safe to change even when the opcode is temporarily hidden.
    lines=[]
    edits.sort()
    T['patchrow']=bytes(6*sum(n<=k for n,r,offset in edits) for k in range(84))
    assert max(T['patchrow'])<128
    for n,row,offset in edits:
        lines.extend([f' lda wallbands+{offset},y',f' sta wrow{row}+1'])
    change('same_start:\n lda wlow,x','''same_start:
 ldy bandkey
lastband: cpy #255
 beq installed
 sty lastband+1
 jsr refreshband
installed:
 lda wlow,x''')
    change('wlow: .byte ','''refreshband:
 lda patchrow,y
 sta applyrow+1
applyrow: bpl patchfirst
patchfirst:
'''+ '\n'.join(lines)+'''
 rts
wlow: .byte ''')
    change(' ldy bandkey\nenterwall:', 'enterwall:')
    # The upper wet rows can only be reached from a shorter wall.
    for row in range(10,25):
        key='rain'+str(row)
        T[key]=T[key][:T['wetrow'][row-1]+8]
    # A Bresenham step always advances its dominant coordinate. Select
    # the two increment opcodes once and keep only the other error term.
    # Bias by -major so sign alone indicates the second step is due.
    change(' sta advancex\n stx linestepx',' sta xopcode+1\n stx linestepx')
    change(' sta advancey\n stx linestepy',' sta yopcode+1\n stx linestepy')
    cut('admitstroke:', 'newcell:', '''admitstroke:
xopcode: ldx #0
yopcode: ldy #0
 lda linedx
 cmp linedy
 bcc steep
 stx advancex
 sty advancey
 ldx linedy
 bcs installminor
steep:
 sty advancex
 stx advancey
 ldx linedx
 lda linedy
installminor:
 stx minoradd+1
 sta numsteps
 sta dots
 lsr
 sec
 sbc numsteps
 sta xerr
 ldx xpart
 ldy ypart
 jsr paintcell
 bcs linedone
drawdot:
 lda paintbit,x
 ora (penptr),y
 sta (penptr),y
 dec dots
 bmi linedone
advancex: inx
 lda xerr
 clc
minoradd: adc #0
 bmi smallstep
 sec
 sbc numsteps
advancey: iny
smallstep:
 sta xerr
 cpx #8
 bcs newcell
 cpy #8
 bcc drawdot''')
    # Precompute road-mark ink. Its style is static even when the
    # rendered perspective selects a different glyph.
    T['markink']=bytes(T['roadcolor'][k] for k in T['pstyle'])
    change(' ldx pointid\n ldy pstyle,x\n lda roadcolor,y\n ldy objcol',' ldx pointid\n lda markink,x')
    # The road compiler emits 120 mask bits, including unreachable
    # lamp points. Discard any empty octets along with their tests.
    for j in range(15):
        k=f'paintmask{j}'
        if not any(T[k]):
            del T[k]
            cut('lda '+k+',x',f'pempty{j}:','')
    # Build a list of roof cells that actually changed. Keep the normal
    # column-to-character mapping. Rasterize those cells once, at screen
    # commit, straight into their final eight bytes. The two tag arrays
    # already hold the exact recipe, so only a column ID has to be queued.
    del T['stagechars']
    T['dirtycols']=bytes(40)
    for k in ('worklo','workhi'):
        del pointers[k]
        T[k]=bytes(((0x4ec0+i*8)>>(8 if k=='workhi' else 0))&255 for i in range(40))
    change('stagechars+', '$4ec0+')
    cut(' inc rimdirty\n',' lda edgeoffset,x',''' ldx rimdirty
 tya
 sta dirtycols,x
 inc rimdirty
 rts
updateedge:
 ldy dirtycols,x
 ldx lastmask,y
 stx slope
 ldx lasttile,y''')
    cut('paintdone:\nlda rimdirty','unchangedrim:', 'paintdone:')
    change('bpl publish\npostactors:', '''bpl publish
 ldx rimdirty
 beq postactors
dispatchroof:
 dex
 stx rimdirty
 jsr updateedge
 ldx rimdirty
 bne dispatchroof
postactors:''')
    # A stationary chase can reuse its street if the HUD still matches. Cache
    # the actual count and colour state while keeping patrol and walkers live.
    D['lastheat']=0x8e9
    cut('checkscene:', ' lda validscene\n beq keymiss','''checkscene:
 lda sstall
 beq countstars
 lda swanted
 bne stallheat
 lda #3
stallheat:
 ora #8
 bne testheat
countstars:
 lda swanted
 beq testheat
 ldx sescape
 cpx #180
 bcc testheat
 ora #4
testheat:
 cmp lastheat
 beq sameheat
 sta lastheat
 jmp keymiss
sameheat:''')
    cut(' lda #1\n jmp savevalid\nchaseactive:', 'savevalid:', ' lda #1')

    # Clip a projection table at the inclusive left edge (offset 160).
    # A larger offset is outside for both signs. The right edge is open.
    data=T['xproj']
    starts=pointers['xplo'][1]
    pool=bytearray()
    byrow={}
    for offset,n in zip(starts,T['xlimit']):
        row=data[offset:offset+n]
        visible=bytes(v for v in row if v<=160)
        assert row.startswith(visible)
        if offset not in byrow:
            byrow[offset]=len(pool),len(visible)
            pool.extend(visible)
    T['xproj']=bytes(pool)
    T['xlimit']=bytes(byrow[a][1] for a in starts)
    assert max(T['xlimit'])<=48
    for j,suffix in enumerate(('lo','hi')):
        pointers['xp'+suffix]=('xproj',[byrow[a][0] for a in starts],8*j)
    # Carry holds the high X bit until ROR consumes it. Compare with
    # the wall once and return the comparison flag to the caller.
    cut('objectview: jsr rotate0','projfail:sec','''objectview: jsr rotate0
 ldx objd
 cpx #2
 bcc projfail
 cpx #97
 bcs projfail
 lda lateral
 bpl qprojectpoint
 eor #255
 clc
 adc #1
qprojectpoint:
 cmp xlimit-1,x
 bcs projfail
 tay
 lda xplo-1,x
 sta tabptr
 lda xphi-1,x
 sta tabptr+1
 lda (tabptr),y
 ldx lateral
 bmi projectleft
 adc #160
 ldx #0
 bcc projcol
 inx
 bcs projcol
projectleft:
 eor #255
 adc #161
 clc
 ldx #0
projcol:
 stx objpxhi
 sta objpx
 ror
 lsr
 lsr
 cmp #40
 bcs projfail
 tax
 sta objcol
 lda objd
 cmp wallz,x
 rts''')
    # Both pre- and post-refinement enter with A equal to |lateral|.
    change(' tay\n ldx qtemp\n jmp qprojectpoint',' ldx qtemp\n jmp qprojectpoint')
    # Keep the vertical step error in Y and transfer the material on
    # a hit. Only the recessed shop needs the pre-step error after that.
    cut('rayloop:\n','rayonlyx:', '''rayloop:
 bpl rayy
rayx:
faststep:inx
 ldy city,x
 bne hitx
 clc
 adc errx
 bmi rayx
rayy:
 tay
 txa
 clc
rayadvance:adc #16
 tax
 lda city,x
 bne yfound
 tya
 sec
 sbc erry
 bpl rayy
 bmi rayx
yfound:
 sty err
 tay
 bne hity''')
    # Use the active material ID directly instead of round-tripping it
    # through the accumulator. Compute the window centre once.
    change(' ror\n lsr\n lsr\n sta accentcol',' ror\n sta mullion\n lsr\n lsr\n sta accentcol')
    change(' lda winright\n clc\n adc winleft\n ror\n clc\n adc #2', ' lda mullion\n clc\n adc #2')
    change(' lda mat\n sta priormat\n tax\n lda side',' lda mat\n sta priormat\n lda side')
    # Map one character column to the first multicolour pixel it covers.
    change(' lda column\n asl\n asl\n sta colleft\n lda winright',' ldx column\n lda panex,x\n sta colleft\n lda winright')
    T['panex']=bytes(range(0,160,4))

    # For the first nine rows the base is always below the roof.
    # Enter the panorama through a compiled row prefix. Its first tile
    # is the sloped top, then the old sky chain fills the rows above it.
    # The existing screen swap routine also patches these new stores.
    assert min(T['groundrise'])>=36
    # Low horizons and clipped silhouettes keep their old rules.
    for k in ('rowptrlo','rowptrhi'):
        del T[k],pointers[k]
    bodies=[]
    for j in range(9):
        addr=40*j
        change(f'sta screen{addr//256}_0+2\n',f'sta screen{addr//256}_0+2\nsta edgeplace{j}+2\n')
        for prefix in '<>':
            change(f'{prefix}skyentry{j},',f'{prefix}roofentry{j},')
        bodies.append(f'''roofentry{j}:
 lda panos+{128*j},y
 cmp #128
 rol
 and #63
 tay
 lda skyink,y
 sta ${1024+addr:04x},x
 txa
 clc
 adc #216
edgeplace{j}: sta ${17408+addr:04x},x
 jsr queuetile
 ldy skyphase
 jmp skyentry{j}''')
    change('drawcolumn:\nldx top\nbne yes_sky','drawcolumn:\nlda roofcut\nbpl yes_sky')
    change('yes_sky:\nlda skylo,x','yes_sky:\nldx top\nlda skylo,x')
    change(' cpx bot\n beq same_start\n lda rowlo,x',' cpx #9\n bcc skipheader\n cpx bot\n beq same_start\n lda rowlo,x')
    change(' jsr trimroof\n ldx top\n inx',' jsr trimroof\n ldx top\nskipheader:\n inx')
    # Remove the previous prefetch. Dark sky below the panorama has
    # the original synthetic background 63.
    cut('trimroof:', ' lda edgeoffset,x', '''trimroof:
 ldy column
 tya
 clc
 adc #216
 sta (destptr),y
 lda destptr+1
 and #3
 ora #4
 sta destptr+1
 lda #14
 sta (destptr),y
 ldx column
 ldy #63
queuetile:
 tya
 cmp lasttile,x
 bne refreshrim
 lda slope
 cmp lastmask,x
 bne refreshrim
 rts
refreshrim:
 tya
 sta lasttile,x
 lda slope
 sta lastmask,x
 ldy rimdirty
 txa
 sta dirtycols,y
 inc rimdirty
 rts
updateedge:
 ldy dirtycols,x
 ldx lasttile,y''')
    change(' beq normalrim\n adc slope',' beq normalrim\n adc lastmask,y')
    change('normalrim:\n cpy #32','normalrim:\n lda lastmask,y\n sta slope\n cpy #32')
    # Secondary code region. None of this runs with the KERNAL mapped.
    src+='\n.org $e000\nuppercode:\n'+'\n'.join(bodies)+'\nupperend:\n'

    # The two final pursuit temporaries used to alias the first two car
    # positions of the render snapshot. Give them private reclaimed RAM.
    D.update(targetY=0x8ea,theirroad=0x8eb)
    # Capture only fields consumed by drawing. Exact seven-car vectors,
    # ten prop flags, and scalar controls replace 81 byte-by-byte trips.
    scalar=[' lda px+'+str(i)+'\n sta sx+'+str(i) for i in [0,1,2,3,4,5,9,10,11]]
    scalar+=[' lda ticks\n sta stime',' lda clockH\n sta dayTick']
    scalar+=[' lda '+name+'\n sta s'+name for name in ('ride','wanted','escape','stall')]
    vectors=[' lda '+k+',x\n sta s'+k+',x' for k in ('fleetX','fleetY','fleetDir','dents','broken')]
    cut('snapshot:', ' cli\n rts\n; Camera ray', 'snapshot:\n sei\n'+
        '\n'.join(scalar)+'\n ldx #6\nsnapfleet:\n'+'\n'.join(vectors)+
        '\n dex\n bpl snapfleet\n'+'\n'.join(f' lda broken+{i}\n sta sbroken+{i}' for i in range(7,10)))
    # The existing schedule admits one slot in every four. The old
    # loop stepped back through four slots and skipped the other three.
    # The top two bits of timeA are exactly the number of skipped slots.
    assert ' lda #3\n sta density' in src and src.count('sta density')==1
    cut(' sta timeB\n and #63\n asl\n asl\n sta slotL\n lda timeA',' dec routeleft\n beq shortlist',''' sta timeB
 asl
 asl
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
 lsr
 lsr
 sta age
 lda #0
 sta direction
 jsr traveler
 inc direction
 lda slotH
 eor #2
 sta slotH
 jsr traveler''')

    # Preserve the signed DDA error in A through
    # the small-product loads by addressing those products with Y.
    cut('goty:\n sta err', 'rayloop:', '''goty:
 ldy mul8,x
 sty erry
 ldx ay
 beq rayonlyxsetup
 ldy mul8,x
 sty errx
 ldx camcell
 ora #0''')
    change('rayonlyx:\n lda #255', 'rayonlyxsetup:\n ldx camcell\n ldy #0\n sty errx\nrayonlyx:\n lda #255')
    # Fold both fixed adjustments into the table of paving distances.
    T['levelband']=bytes((v+64)&255 for v in T['levelband'])
    change(' sbc levelband,x\n sec\n sbc #64',' sbc levelband,x')
    # Indexed colour rows need no matrix-page conversion.
    T['inkpage']=bytes(4+j*40//256 for j in range(25))
    change('floorstyleok:\n ldy column\n sta (destptr),y\n lda destptr+1\n and #3\n ora #$04', 'floorstyleok:\n ldy column\n sta (destptr),y\n lda inkpage,x')
    change('finishcurb:\n lda destptr+1\n and #3\n ora #$04','finishcurb:\n lda inkpage,x')
    change('startpaving:\n ldy column','startpaving:')
    change(' ldy curbcut\n bmi clippedpaver\n ldy curbindex',' ldy curbindex')
    change(' sta (destptr),y\n jsr finishcurb\n ldy curbindex',' sta (destptr),y\n lda inkpage,x\n sta destptr+1\n lda #12\n sta (destptr),y\n ldy curbindex')
    change(' lda curbupper,y\n beq belowkerb\n sta temp\n dex',' lda curbupper,y\n beq belowkerb\n dex')
    change(' cpx bot\n beq noabove\n lda rowlo,x\n sta destptr\n lda rowhi,x\n sta destptr+1\n ldy column\n lda temp', ' cpx bot\n beq noabove\n ldy rowlo,x\n sty destptr\n ldy rowhi,x\n sty destptr+1\n ldy column')
    cut(' lda curblower,y\n beq wallend','putpaver:', ''' lda curblower,y
 beq wallend
 inx
 ldy rowlo,x
 sty destptr
 ldy rowhi,x
 sty destptr+1''')
    # Preserve the immutable ink pointer on successive window shapes.
    change(' sta previousshape\n tax\n beq unlit\n lda homeink', ' sta previousshape\n tax\n beq unlit\n lda wetphase\n bne gotink\n lda homeink')
    change('projectbay:\n lda #255','projectbay:\n lda #0\n sta wetphase\n lda #255')
    # Reuse carry after branching on a comparison.
    change(' lda rayoff,x\n clc\n adc angle\n tay\n lda absXX,y', ' lda rayoff,x\n adc angle\n tay\n lda absXX,y')
    # Avoid a call and return for every dirty tile. X counts down.
    cut(' ldx rimdirty\n beq postactors','postactors:', ' ldx rimdirty\n beq postactors\n jmp dispatchroof')
    change('updateedge:\n ldy dirtycols,x','''dispatchroof:
 dex
 stx rimdirty
updateedge:
 ldy dirtycols,x''')
    i=src.index('updateedge:');j=src.index('headlight:',i)
    src=src[:i]+src[i:j].replace(' rts\n',' jmp nextdirty\n')+'''nextdirty:
 ldx rimdirty
 beq postedges
 jmp dispatchroof
postedges:
 jmp postactors
'''+src[j:]

    # Keep the archive area free for saved-game handling.
    i=src.index('checkscene:')
    k=src.index('relight:',i)
    checker=src[i:k]
    src=src[:i]+src[k:]
    change('upperend:',checker+'upperend:')

    return src


def validate(sy,T,mem):
    assert sy['uppercode']==0xe000 and sy['upperend']<=0xffe0
    assert sy['targetY']!=sy['theirroad']
    assert all(not sy['sfleetX']<=sy[k]<sy['sbroken']+10 for k in ('theirroad','targetY'))
    assert sy['patchfirst']==sy['applyrow']+2
    for offset in T['patchrow']:
        assert offset<128 and offset%6==0
        assert mem[sy['patchfirst']+offset]==0xb9
    for j in range(25):
        # LDY immediate is the only legal restore opcode in this chain.
        assert mem[sy['wrow'+str(j)]]==0xa0
    assert sy['wrow25']-sy['wrow0']==25*12
