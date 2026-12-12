"""Street Compiler extensions for the fine-detail VIC-II build."""
from math import pi,sin,cos,log2
from collections import Counter

def compress(T,D,ptr,src):
    # 15 is the normalization of the ray vectors. For d=15q+r,
    # round(a*d/15) = a*q + round(a*r/15). No ties are possible.
    mat=T.pop('along')
    for suf in ('lo','hi'):
        key='along'+suf
        del ptr[key],T[key]
    T['rem15']=bytes(16*(i%15) for i in range(128))
    T['div15']=bytes(16*(i//15) for i in range(128))
    T['mulQ']=bytes(a*q for q in range(9) for a in range(16))
    T['mulR']=bytes(round(a*r/15) for r in range(15) for a in range(16))
    for a in range(16):
        for d in range(128):
            assert T['mulQ'][T['div15'][d]+a]+T['mulR'][T['rem15'][d]+a]==mat[a*128+d]
    src=src[:src.index('getalong:')]+'''getalong:
 stx temp
 ldy rawdist
 txa
 ora rem15,y
 tax
 lda div15,y
 ora temp
 tay
 lda mulQ,y
 clc
 adc mulR,x
'''+src[src.index(' ldx side',src.index('getalong:')):]
    # Row tails all saturate. Keep the unsaturated part of each row.
    raw=T['rangeaxis']
    pool=bytearray()
    starts=[];limits=[]
    for i in range(16):
        row=raw[128*i:128*i+128]
        limit=row.find(127)
        assert limit>0 and set(row[limit:])=={127}
        starts.append(len(pool))
        limits.append(limit)
        pool+=row[:limit]
    T['rangeaxis']=bytes(pool)
    T['rangemax']=bytes(limits)
    for j,suffix in enumerate(('lo','hi')):
        ptr['range'+suffix]=('rangeaxis',starts,j*8)
    src=src.replace(' sta wallgap\n tay\n lda rangelo,x',''' sta wallgap
 cmp rangemax,x
 bcc unsaturated
 lda #127
 jmp distready
unsaturated:
 tay
 lda rangelo,x''').replace(' sta rawdist\nproject_column:', 'distready: sta rawdist\nproject_column:')
    a=src.index(' ldx ax\n lda rangelo,x',src.index(' lda #110\n sec\n sbc camx'))
    b=src.index(' tay\n ldx column',a)
    src=src[:a]+''' ldx ax
 cmp rangemax,x
 bcc partialrange
 lda #127
 bne usecurb
partialrange:
'''+src[a+len(' ldx ax\n'):b]+'usecurb:\n'+src[b:]
    for key in ('sinecam','sinefoot'):
        T[key]=T[key][::4]
    i=src.index(' ldy angle\n lda sdrive')
    j=src.index('boomy:',i)
    src=src[:i]+src[i:j].replace(' ldy angle',' lda angle\n lsr\n lsr\n tay').replace(' adc #64\n tay',' adc #16\n and #63\n tay')+src[j:]
    # Sky colors generally repeat for any given sky code. Assign the most
    # frequent ink to each and retain an independent ink for the solar limb.
    ink=[Counter() for _ in range(256)]
    for j in range(9):
        for n,v in zip(T[f'pano{j}'],T[f'skycolor{j}']):
            ink[n][v]+=1
    T['skyink']=bytes(row.most_common(1)[0][0] if row else 14 for row in ink)
    T['elev']=T['elev'][:1280]
    for key in ('elevlo','elevhi'):
        k,off,sh=ptr[key]
        ptr[key]=(k,off[:10],sh);T[key]=bytes(10)
    for j in range(10,25):
        T[f'rain{j}']=bytes(v for i,v in enumerate(T[f'rain{j}']) if i%8<4)
    T['wetrow']=bytes(v//2 for v in T['wetrow'])
    src=src.replace('and #7\nora wetrow,x','and #3\nora wetrow,x').replace('beq dimreflection\nora #8','beq dimreflection\nora #4')
    src=src.replace(' lda #15\n sta (destptr),y\ndashadvance:', ' lda #7\n sta (destptr),y\ndashadvance:')
    return src

def perspective(T,D,ptr,src):
    # For a wall normal to X, the projected length of one world unit is
    # |176*sin(theta) + u*cos(theta)| / planeGap. The other normal is a
    # quarter turn away. The absolute value repeats every half revolution.
    D.update(gain=0xe3,lastY=0xe4,oldgap=0xe5,oldedge=0xe6,slope=0xe7,
             rimdirty=0xf2,roofY=0xf3,roofptr=0x10,scratchptr=0x14,
             skyphase=0xfb)
    # Cache one rendered tile per column. The stroke depends on the slope
    # and the relative start scanline, already encoded together in slope.
    src=src.replace(' cli\nmainloop:',""" ldx #39
 lda #255
invalidaterim:
 sta lastmask,x
 dex
 bpl invalidaterim
 cli
mainloop:""")
    assert 'invalidaterim:' in src
    # The alternating masked sprite buffers at $5000 and $5c00 must
    # stay clear. Ask the normal asset linker for private writable space.
    T['stagechars']=bytes(320)
    T['lasttile']=bytes(40)
    T['lastmask']=bytes(40)
    for su,sh in [('lo',0),('hi',8)]:
        T['char'+su]=bytes(((0x4800+8*i)>>sh)&255 for i in range(256))
        T['work'+su]=bytes(40)
        ptr['work'+su]=('stagechars',[i*8 for i in range(40)],sh)
    # Project sky and wet reflections once for each column.
    src=src.replace('drawcolumn:\n','drawcolumn:\nlda angle\nlsr\nclc\nadc column\nand #127\nsta skyphase\n')
    src=src.replace('lda angle\nlsr\nclc\nadc column\nand #127\ntay\nldx column','ldy skyphase\nldx column')
    src=src.replace('lda angle\nlsr\nclc\nadc column\nand #3\nora wetrow,x','lda skyphase\nand #3\nora wetrow,x')
    def log(n):return max(0,min(255,round(32*log2(max(n,1)))))
    T['raygain']=bytes(log(abs(176*sin(a*pi/32)+(8*c-156)*cos(a*pi/32)))
                       for a in range(32) for c in range(40))
    T['loggap']=bytes([0]+[log(g) for g in range(1,128)])
    T['logheight']=bytes(log(abs(h)) for h in range(-12,20))
    T['pow2']=bytes(min(255,round(2**(i/32))) for i in range(256))
    T['gainclass']=bytes(T['zclass'][min(127,round(176/2**(i/32)))] for i in range(256))
    del T['zclass']
    for k,main,off in [('gainptr','raygain',[a*40 for a in range(32)]),
                       ('rowptr','pano0',list(range(9)))]:
        if main=='pano0':
            # Panorama rows are packed together so the edges can fetch
            # the precise background code under each roof silhouette.
            T['panos']=b''.join(T.pop('pano'+str(j)) for j in range(9))
            for j in reversed(range(9)):
                src=src.replace('lda pano'+str(j)+',y','lda panos+'+str(j*128)+',y')
            main='panos';off=[i*128 for i in range(9)]
        for shift,suf in enumerate(('lo','hi')):
            ptr[k+suf]=(main,off,8*shift)
            T[k+suf]=bytes(len(off))
    src=src.replace(' lda pclo,x\n sta paintptr\n lda pchi,x\n sta paintptr+1',
                    ' lda pclo,x\n sta homeink\n lda pchi,x\n sta homeink+1')
    D.update(homeink=0x30)
    src=src.replace('paneindex:\n sta wetphase','''paneindex:
 sta wetphase
 tax
 beq unlit
 lda homeink
 sta paintptr
 lda homeink+1
 sta paintptr+1
 jmp gotink
unlit:
 lda #<blueink
 sta paintptr
 lda #>blueink
 sta paintptr+1
gotink:
 txa''')
    src=src.replace('geometry:\n','''geometry:
 lda #0
 sta rimdirty
 lda #255
 sta oldgap
 lda angle
 lsr
 lsr
 and #31
 tax
 lda gainptrlo,x
 sta xnorm+1
 lda gainptrhi,x
 sta xnorm+2
 txa
 eor #16
 tax
 lda gainptrlo,x
 sta ynorm+1
 lda gainptrhi,x
 sta ynorm+2
''')
    # Replace the single depth assigned to the full window bay. Keep
    # original integer hit results for depth tests, collisions and actors.
    a=src.index(' ; A pane shares')
    b=src.index(' ldx mat\n lda facadebank',a)
    src=src[:a]+src[b:]
    a=src.index(' lda heights,x',src.index('newprofile:'))
    b=src.index(' ldy depth\nbaseval:',a)
    src=src[:a]+src[b:]
    src=src.replace('profileok:\n jsr drawcolumn','''profileok:
 jsr projectface
 jsr drawcolumn''')
    src+='''
projectface:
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
 sec
 sbc loggap,y
 bcs knownscale
 lda #0
 beq knownscale
touchingwall:
 lda #255
knownscale:
 sta gain
 tax
 ldy mat
 cpy #7
 bcs flatface
 lda gainclass,x
 ldx eye
 clc
 adc eyeclass,x
 sta bandkey
flatface:
 lda heights,y
 sec
 sbc eye
 beq horizon
 bmi beloweye
 tax
 lda logheight+12,x
 clc
 adc gain
 bcs invisible
 tax
 lda #76
 sec
 sbc pow2,x
 bcs inframe
invisible:
 lda #255
 sta roofcut
 sta oldgap
 lda #0
 sta top
 rts
horizon:
 lda #76
 bne inframe
beloweye:
 clc
 adc #12
 tax
 lda logheight,x
 clc
 adc gain
 bcs croplow
 tax
 lda pow2,x
 cmp #123
 bcs croplow
 clc
 adc #76
 jmp inframe
croplow:
 lda #198
inframe:
 sta roofY
 lsr
 lsr
 lsr
 cmp bot
 bcc recordtop
 lda bot
recordtop:
 sta top
 ldx #2
 lda oldgap
 cmp wallgap
 bne flatpitch
 lda side
 cmp oldedge
 bne flatpitch
 lda roofY
 sec
 sbc lastY
 clc
 adc #8
 cmp #17
 bcs flatpitch
 tax
 lda tilts,x
 tax
flatpitch:
 lda wallgap
 sta oldgap
 lda side
 sta oldedge
 lda roofY
 sta lastY
 and #7
 sta roofcut
 lda pitchstart,x
 sec
 sbc roofcut
 sta slope
 rts
'''
    # 5 profiles, each stored once. Offsetting the read pointer translates
    # the entire subpixel pattern up or down by a single scanline.
    T['tilts']=bytes(0 if d<-3 else 1 if d<0 else 2 if d==0 else 3 if d<4 else 4 for d in range(-8,9))
    T['pitchstart']=bytes(16*i+7 for i in range(5))
    mask=[];stroke=[]
    for pitch in (-5,-2,0,2,5):
        levels=[round(pitch*(j-1.5)/4) for j in range(4)]
        for i in range(-7,9):
            mask.append(sum(3<<(6-2*j) for j,h in enumerate(levels) if i<h))
            stroke.append(sum((2 if i==h+1 else 0)<<(6-2*j) for j,h in enumerate(levels)))
    T['rimMask']=bytes(mask)
    T['rimStroke']=bytes(stroke)
    src=src[:src.index(' lda side\n asl\n asl\n ora roofcut')]+''' jsr trimroof
'''+src[src.index('skiprim:'):]
    src+='''
trimroof:
 cpx #9
 bcs darkback
 lda rowptrlo,x
 sta roofptr
 lda rowptrhi,x
 sta roofptr+1
 ldy skyphase
 lda (roofptr),y
 tax
 lda skyink,x
 jmp cliprim
darkback:
 ; Slot 255 is dynamic. As a cache key it denotes a blank background.
 ldx #255
 lda #14
cliprim:
 sta phase
 ldy column
 tya
 clc
 adc #216
 sta (destptr),y
 lda destptr+1
 and #3
 ora #$58
 sta destptr+1
 lda phase
 sta (destptr),y
 txa
 cmp lasttile,y
 bne refreshrim
 lda slope
 cmp lastmask,y
 bne refreshrim
 rts
refreshrim:
 txa
 sta lasttile,y
 lda slope
 sta lastmask,y
 inc rimdirty
 lda charlo,x
 sta roofptr
 lda charhi,x
 sta roofptr+1
 lda worklo,y
 sta scratchptr
 lda workhi,y
 sta scratchptr+1
 ldx slope
 ldy #0
'''
    for i in range(8):
        src+=f' lda (roofptr),y\n and rimMask+{i},x\n ora rimStroke+{i},x\n sta (scratchptr),y\n iny\n'
    src+=' rts\nplainrim: .byte 0,0,0,0,0,0,0,0\n'
    # Screen $4400 and $4000 share the character set. Publish the 40
    # computed glyphs only at the screen handoff, away from the slow path.
    src=src.replace(' lda charlo,x', ''' cpx #255
 bne fetchbackground
 lda #<plainrim
 sta roofptr
 lda #>plainrim
 jmp assignedbg
fetchbackground:
 lda charlo,x''').replace(' lda charhi,x',' lda charhi,x\nassignedbg:')
    copy=['lda rimdirty','beq unchangedrim','ldx #31','updateedge:']
    for j in range(10):
        copy.extend([f'lda stagechars+{32*j},x',f'sta ${0x4ec0+32*j:04x},x'])
    copy.extend(['dex','bpl updateedge','unchangedrim:'])
    src=src.replace('present:\n','present:\n'+'\n'.join(copy)+'\n')
    return src
