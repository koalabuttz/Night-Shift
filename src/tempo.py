"""Bind the display clock after depth ordering and before linking."""
from pathlib import Path


def apply(src, tables, symbols):
    def sub(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)

    # $0980..$099f is the sprite cache. The unpacker has vacated $09a0..$09af.
    # Keep the pending and published roles separate throughout the full draw.
    symbols.update(tempoPending=0x9a0, tempoRole=0x9a8)
    # Away from the bridge qclip remains at 255 indefinitely. Clear it
    # once on leaving the deck zone, and on every draw inside that zone.
    assert len(tables['qclip']) == 40
    tables['qclip'] = bytes([255])*40
    sub('glideresume:\n lda #255\n sta qclip,x','glideresume:')
    sub('nodeck:\n sta checkdeck', '''nodeck:
 ldy checkdeck
 sta checkdeck
 cmp #$2c
 beq tempoClearDeck
 cpy #$2c
 bne tempoNoDeck
tempoClearDeck:
 lda #255
 ldx #4
tempoSkyway:
''' + ''.join(f' sta qclip+{5*i},x\n' for i in range(8)) + ''' dex
 bpl tempoSkyway
tempoNoDeck:''')
    # The stripe buffer is page-aligned, and pen indices are below 24.
    sub(' clc\n adc #<stripeimage\n sta penptr\n lda #>stripeimage\n adc #0',
        ' sta penptr\n lda #>stripeimage')
    sub('actors:\n lda #0\n sta acount', '''actors:
 lda #0
 ldx #7
tempoClear:
 sta tempoPending,x
 dex
 bpl tempoClear
 sta acount''')
    # A successful police offer keeps its outfit tag through depth sorting.
    # All other vehicles use untagged VIC colours. Strip it before emitpair.
    i = src.index(' lda #14\n sta outfit,x\n lda swanted')
    j = src.index('cruiselight:', i)
    src = src[:i] + ' lda #$8e\n sta outfit,x\n' + src[j:]
    sub('regularpair:\n jsr sendsprite', '''regularpair:
 lda outfit,x
 bpl tempoCar
 ldy outcount
 sta tempoPending,y
 lda #14
 sta outfit,x
tempoCar:
 jsr sendsprite''')
    sub('singleptr:\n ldy outcount\n sta fptr,y', '''singleptr:
 ldy outcount
 sta fptr,y
 lda akind,x
 cmp #2
 bne tempoResident
 lda #64
 bne tempoTag
tempoResident:
 cmp #3
 bne tempoProp
 ; The near four-frame sets begin on a multiple of four. Mid and
 ; distant pedestrians have pairs. Leave paused greetings stationary.
 lda waitsteps
 bne tempoProp
 lda fptr,y
 cmp #$94
 lda #1
 bcs tempoTag
 lda #3
tempoTag:
 sta tempoPending,y
tempoProp:''')
    # The six-byte camera key included speed. Its only consumers are
    # the rev bar and actors, both of which now run on a cache hit.
    for label in ('matchpose', 'rememberpose'):
        sub(' ldx #5\n' + label + ':', ' ldx #4\n' + label + ':')
    # The light pool, car art, tail reflections and camera all quantize
    # turns on boundaries divisible by four. Keep the raw pose for actors.
    sub(' lda sx,x\n cmp prevpose,x', ''' lda sx,x
 eor prevpose,x
 and tempoBits,x''')
    sub(' jsr pulseTick\n jmp irqdone', ' jsr pulseTick\n jsr tempoTick\n jmp irqdone')
    sub('pulseOff:\n lda #255', 'pulseOff:\n lda #0\n sta tempoEnabled+1\n lda #255')
    sub('writesprites:\n lda fptr,x', '''writesprites:
 lda tempoPending,x
 sta tempoRole,x
 lda fptr,x''')
    sub(' lda fastpass\n bne keeppage', ''' jsr tempoArm
 lda fastpass
 bne keeppage''')
    # Reuse the existing surface for dashboard artwork. The overlay touches
    # only the seven permanent meter cells on a displayed driving scene.
    i = src.index(' lda sspd\n jsr mag\n sta huddial')
    j = src.index(' lda sdents,x',i)
    src = src[:i] + src[j:]
    # No interrupt may change a cell during the color transfer. Stop the
    # meter only. Police, feet and near-car steering can still update.
    sub('unchangedrim:\n ldx #49', 'unchangedrim:\n lda #255\n sta tempoCarID+1\n ldx #49')
    clock, meter = Path(__file__).with_suffix('.asm').read_text().split('tempoMeter:')
    sub('mainend:', clock + '\nmainend:')
    sub('upperend:', 'tempoMeter:' + meter + '\nupperend:')
    return src


def lights(src, tables):
    """Compile each 18-cell light stencil into its nonempty row spans."""
    shape = tables['beamshape']
    ink = tables['beamink']
    assert len(shape) == len(ink) == 72
    left, ends, pos = [], [], []
    for row in range(4):
        cells = [i for i in range(18*row, 18*row+18) if shape[i]]
        assert cells == list(range(cells[0], cells[-1]+1))
        left.append(9 - cells[0] % 18)
        pos.extend(cells)
        ends.append(len(pos))
    tables['beamshape'] = bytes(shape[i] for i in pos)
    tables['beamink'] = bytes(ink[i] for i in pos)
    tables['beamLeft'] = bytes(left)
    tables['beamEnd'] = bytes(ends)
    a = src.index(' lda lampx\n sec\n sbc #9\n tay\n ldx lightno')
    b = src.index(' lda lanefloor,y', a)
    src = src[:a] + ''' ldx lightno
 lda lampx
 sec
 sbc beamLeft,x
 tay
 lda beamEnd,x
 sta tempoLimit+1
tempoBegin: ldx #0
beamcell:
 cpy #40
 bcs unlitcell
''' + src[b:]
    a = src.index(' cpx lightno\n bne beamcell')
    b = src.index('nolit:', a)
    return src[:a] + '''tempoLimit: cpx #0
 bne beamcell
 stx tempoBegin+1
 inc beamline
 inc lightno
 lda lightno
 cmp #4
 bne beamrow
 lda #0
 sta tempoBegin+1
''' + src[b:]
