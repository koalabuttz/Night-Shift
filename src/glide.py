"""Glide. Reproject axis-parallel wall interiors across moving frames.

With the matching wall normal, all four compass headings select gain row
zero. For a fixed column, the projected edges depend only on the normal
distance, material and eye height. The next visible piece of that wall
may be a different shop. Keep ray traversal, texture lookup and lighting
live. Never source pixels from a previously displayed buffer.
"""

def apply(src,T,D,pointers):
    def change(before,after):
        nonlocal src
        assert src.count(before)==1,before
        src=src.replace(before,after)
    # The previously projected neighbour must be the same plane and
    # material. This reproduces the roof and curb derivatives as well.
    # A clipped previous base leaves oldbase pointing further back, so
    # exclude that case. A zero gap never reaches this path.
    fields='top bot bandkey basecut grade oldbase curbrow curbcut curbindex prevcurb roofcut slope lastY'.split()
    for name in ['gap','kind']+fields:
        T['glide'+name]=bytes(40)
    assert len(T['heights'])<=10 and max(T['ramp'])+4<16
    T['glidemat']=bytes(i*16 for i in range(len(T['heights'])))
    # Restrict replacement to the first grid span. Distant walls change
    # most at intersections, exactly where we need the existing entries.
    # Patch the three spatial miss branches once at frame setup. Turning
    # costs no extra instructions inside the gate. If we're facing an axis
    # choose its normal and admit distances of one grid span or less.
    assert src.count(' bne newgain')==3
    for i in range(3):
        src=src.replace(' bne newgain',f'glideroute{i}: bne glidecold',1)
    change('geometry:\n','''geometry:
 jsr glidearm
''')
    change('newgain:\n ldx #1','''newgain:
glidegate: cpy #9
 bcs glidecold
 jmp glidetest
glidecold:
 ldx #1''')
    # Capture without a polling tax. At both exits of a NEW projection
    # N is clear (A=0 for an invisible roof or 0..71 for the slope).
    # Change LDX column to BPL for exactly one column. The trampoline
    # sits in otherwise unreachable space after the invisible roof.
    assert min(T['tilts'])>=7 and max(T['tilts'])<=127
    change(' jmp postface\nhorizon:', """ jmp postface
glidesave:
 jmp glidewrite
horizon:""")
    change('postface:\n ldx column','postface:\n ldx column\nglideresume:')
    change('upperend:', '''glidearm:
 lda angle
 and #63
 bne glideturn
 lda angle
 and #64
 beq glideaxis
 lda #1
glideaxis:
 sta glidenormal+1
 lda #glidegate-glideroute0-2
 bne glideenable
glideturn:
 lda #glidecold-glideroute0-2
glideenable:
 sta glideroute0+1
 sec
 sbc #glideroute1-glideroute0
 sta glideroute1+1
 sbc #glideroute2-glideroute1
 sta glideroute2+1
 rts
glidetest:
 ldx side
glidenormal: cpx #0
 bne glideback
 ldx basecut
 bmi glideback
 ldx mat
 cpx reusemat
 beq glidevalid
glideback:
 jmp glidecold
glidevalid:
 sta basegain
 lda glidemat,x
 ora eye
 ldx column
 cmp glidekind,x
 bne glidemiss
 tya
 cmp glidegap,x
 bne glidegapmiss
glidehit:
'''+''.join(' lda glide'+k+',x\n sta '+k+'\n' for k in fields)+''' jmp postface
glidemiss:
 sta glidekind,x
 tya
glidegapmiss:
 sta glidegap,x
 lda #$10
 sta postface
 lda #glidesave-postface-2
 sta postface+1
 lda basegain
 jmp glidecold
glidewrite:
 lda #$a6
 sta postface
 lda #column
 sta postface+1
 ldx column
'''+''.join(' lda '+k+'\n sta glide'+k+',x\n' for k in fields)+''' jmp glideresume
upperend:''')
    # Adjacent columns are written in order. Moving the sign code to the
    # end of the column removes one JSR/RTS pair from every column.
    i=src.index(' jsr drawcolumn')
    j=src.index('drawcolumn:',i)
    rest=src[src.index('neonsign:',i):j]
    src=src[:i]+src[j:]
    change(' jmp wallend\nautojmp0wallend:', ' jmp neonsign\nautojmp0wallend:')
    change(' bcc startpaving\n rts', ' bcc startpaving\n jmp neonsign')
    change(' bcc nextpaver\n rts', ' bcc nextpaver\n jmp neonsign')
    change(' jsr finishcurb', """ lda inkpage,x
 sta destptr+1
 lda #12
 sta (destptr),y""")
    change('wallend:rts', 'wallend:\n'+rest)
    # Draw the rain tiles only below the last covered cell. The unrolled
    # colour chain must still cover the pavement. The opaque bridge,
    # markings and headlamps keep their normal order.
    assert list(T['streetbranch'])==list(range(0,90,6))
    T['streetbranch']+=bytes([90])
    change('lda streetbranch-9,x', 'ldy curbrow\nlda streetbranch-9,y')
    # Each of the four actor slots already owns two alternating 128-byte
    # banks. Remember the other bank's pose. On a turn back, swap tags
    # and use it immediately. Recompute masking and colours every time.
    assert D['cacheart']+8==D['cachebank']
    change(' ldx #3\ninitcache:', ' ldx #7\ninitcache:')
    change(' sta cacheart\n sta cacheart+1', ''' ldx #7
glideflush:
 sta cacheart,x
 dex
 bpl glideflush''')
    i=src.index('artchosen:\n')
    j=src.index(' tya\n lsr\n clc\n adc #$54',i)
    src=src[:i]+'''artchosen:
 ldy slot
 cmp cacheart,y
 beq usecachedpose
 tax
 cmp cacheart+4,y
 php
 lda cacheart,y
 sta cacheart+4,y
 txa
 sta cacheart,y
 lda cachebank,y
 eor #2
 and #2
 sta cachebank,y
 plp
 beq glidepose
 sta tmp
 lda artlo,x
 sta srcptr
 lda arthi,x
 sta srcptr+1
'''+src[j:]
    change(' usecachedpose:', 'glidepose:\n usecachedpose:')
    # Check the token sign before INY clobbers N. Self-patch the end
    # index of each run. X is allowed to reach 128, never wrap.
    i=src.index('unpacksprite:')
    j=src.index('nexttoken:',i)
    src=src[:i]+'''unpacksprite:
 lda (srcptr),y
 bmi repeatbytes
 iny
 sta runleft
 txa
 clc
 adc runleft
 sta litend+1
litbytes:
 lda (srcptr),y
 iny
sprdecode1: sta $5400,x
 inx
litend: cpx #0
 bne litbytes
 jmp nexttoken
repeatbytes:
 iny
 and #127
 sta runleft
 txa
 clc
 adc runleft
 sta repend+1
 lda (srcptr),y
 iny
repbytes:
sprdecode2: sta $5400,x
 inx
repend: cpx #0
 bne repbytes
'''+src[j:]
    # At a flush curb the edge below the building completely covers
    # the grade tile. Select it before doing the unused edge lookup.
    change(""" lda grade
 ora basecut
 tay
 lda baseedge,y
 cpx curbrow
 bne floorstyleok
 ldy curbcut
 bmi floorstyleok
 lda flush,y""",""" cpx curbrow
 bne glideraised
 ldy curbcut
 bmi glideraised
 lda flush,y
 jmp floorstyleok
glideraised:
 lda grade
 ora basecut
 tay
 lda baseedge,y""")
    return src

def validate(sy,mem):
    assert -128<=sy['glidesave']-sy['postface']-2<128
    assert mem[sy['postface']:sy['postface']+2]==bytes((0xa6,sy['column']))
    for i in range(3):
        d=sy['glideroute'+str(i)]
        assert all(0<sy[k]-d-2<=127 for k in ['glidecold','glidegate'])
        assert mem[d]==0xd0 and d+2+mem[d+1]==sy['glidecold']
