"""Facet compiler. Alternative representations for a continuous street renderer."""
from weave import Reject
import re

SPACE={
  'beam':['legacy','graph','fused'],
  'phase':['per-ray','quadrant'],
  'pane':['legacy','edge','phase'],
  'vertical':['legacy','packed','shift'],
  'base':['legacy','direct','strip'],
  'ramp':['legacy','table'],
  'slice':['legacy','reach','live'],
  'lens':['legacy','clamp'],
  'normal':['legacy','inline'],
  'cache':['keep','retire'],
}
ORIGINAL={k:v[0] for k,v in SPACE.items()}
def check(p):
    if type(p)!=dict or set(p)!=set(SPACE):raise Reject('schema','wrong fields')
    for k,v in p.items():
        if type(v)!=str or v not in SPACE[k]:raise Reject('schema',k)
    return p

def apply(src,T,D,ptr,p):
    check(p)
    def sub(a,b):
        nonlocal src
        assert src.count(a)==1,(a,src.count(a))
        src=src.replace(a,b)
    def cut(a,b,c):
        nonlocal src
        i=src.index(a)
        j=src.index(b,i+len(a))
        src=src[:i]+c+'\n'+src[j:]
    def helper(body):
        sub('upperend:',body+'\nupperend:')
    if p['cache']=='retire':
        # Reclaim the 40 persistent profiles to spend the bytes elsewhere.
        for k in list(T):
            if k.startswith('glide'):del T[k]
        cut('glidearm:','upperend:','')
        sub(' jsr glidearm\n','')
        cut('newgain:\nglidegate:', 'glidecold:', 'newgain:')
        cut('glidesave:', 'horizon:', '')
    if p['lens']=='clamp':
        # Compile the depth floor into the ten lens curves. Only the
        # projection and the identical deck projection consume these.
        assert src.count(' fishlo,x')>=1
        T['fisheye']=bytes(max(1,c) for c in T['fisheye'])
        sub(' bne depthok\n lda #1\ndepthok:', 'depthok:')
        # At a zero rise the reference kernel returns 127 via the clamp.
        # The existing data holds a saturated tail where present.
        sub(' cmp rangemax,x\n bcc unsaturated\n lda #127\n jmp distready\nunsaturated:', ' cmp rangemax,x\n bcs facetfar\nunsaturated:')
        sub('getrange:\n sta wallgap','facetfar: lda #127\n bne distready\ngetrange:\n sta wallgap')
        # Branches above are entered by fallthrough in the Y-hit path.
        sub('measuredy:\n ldx ay\nfacetfar:', 'measuredy:\n ldx ay\n jmp getrange\nfacetfar:')
    if p['normal']=='inline':
        # Collapse the four sky/normal inputs for all the bays on a wall.
        # The shape bank and the three upper material bits are static.
        T['stylebase']=bytes(i*8 for i in range(9))
        T['signindex']=bytes(i*16 for i in range(9))
        cut('stonewindows:\n','lightstory:', '''stonewindows:
 lda wallplane
 eor wallbay
 lsr
 lsr
 lsr
 and #7
 ora stylebase,x
 tax
 lda baystyles,x''')
        sub(' lda mat\n asl\n asl\n asl\n asl\n sta signbase\n lda wallbay',' ldx mat\n lda wallbay')
        sub(' and #15\n ora signbase',' and #15\n ora signindex,x')
        sub(' cpx #$80\n bcs lowerplane\n clc\n adc wallgap\n jmp planechosen\nlowerplane:\n sec',' cpx #$80\n bcs lowerplane\n adc wallgap\n bcc planechosen\nlowerplane:')
        # No y-coordinate can reach 256. Drop a redundant home ink page.
        assert len(T['panecolors'])==256
        sub(' lda pchi,x\n sta homeink+1\ncoverage:', 'coverage:')
        sub(' lda homeink+1\n sta paintptr+1\nsetshine:', ' lda #>panecolors\n sta paintptr+1\nsetshine:')
        if ' pchi,' not in src:
            T.pop('pchi')
            ptr.pop('pchi')
        sub(' lda #255\n sta qprev\n sta qlast\n lda #255\n sta prevside', ' lda #255\n sta qprev\n sta qlast\n sta prevside')
    if p['pane']!='legacy':
        # Store the shape threshold in the endpoints' coordinate system.
        # X remains 4*column from the first subtraction through clipping.
        # Directly map either partial edge through a tiny shape codebook.
        T['leftpane']=bytes(T['xshape'][i] for i in range(5))
        T['rightpane']=bytes(T['xshape'][i*5+4] for i in range(4))
        assert list(T['leftpane'])==list(range(5)) and T['rightpane'][1]==7
        if p['pane']=='phase':
            # Four pixels per character. Most columns lie between both
            # edges. A miss can leave the next column's state untouched.
            entry='''coverage:
 ldy column
 ldx panex,y
 cpx winleft
 bcc facetpartialleft
 cpx winright
 bcs noopening
 txa
 clc
 adc #4
 cmp winright
 beq facetwide
 bcc facetwide
 lda winright
 stx colleft
 sec
 sbc colleft
 cpx mullion
 bne paneindex
 ora #0
 tax
 lda facetmull,x
 jmp paneindex
facetwide:
 cpx mullion
 beq fullmullion
 lda #4
 bne paneindex
fullmullion:
 lda #7
 bne paneindex
facetpartialleft:
 stx colleft
 lda winright
 sec
 sbc colleft
 bcc noopening
 beq noopening
 cmp #4
 bcc endbounded
 lda #4'''
            T['facetmull']=bytes(T['xshape'][5+j] for j in range(5))
        else:
            entry='''coverage:
 ldy column
 ldx panex,y
 stx colleft
 lda winright
 sec
 sbc colleft
 bcc noopening
 beq noopening
 cmp #4
 bcc facetpartial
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
 lda winleft
 sec
 sbc colleft
 cmp #4
 bcs noopening
 tax
 lda rightpane,x
 jmp paneindex
facetpartial:
 cpx winleft
 bcc endbounded
 cpx mullion
 bne paneindex
 tax
 lda facetmull,x
 jmp paneindex'''
            T['facetmull']=bytes(T['xshape'][5+j] for j in range(5))
        cut('coverage:\n ldx column','endbounded:',entry)
        sub('endbounded:\n sta xtmp\n lda winleft\n sec\n sbc colleft\n bcs startpositive\n lda #0\nstartpositive:\n ldx colleft', 'endbounded:\n sta xtmp\n lda winleft\n sec\n sbc colleft\nstartpositive:')
        del T['leftpane']
        if p['pane']=='phase':del T['rightpane']
        # Use a shared fallthrough on the overwhelmingly common case.
    if p['vertical']!='legacy':
        # Each packed rise is (row<<2)|cut. Use one rise register to
        # address the roof of the sidewalk and its sub-tile at once.
        # All curb offsets except the shop share a fixed gap of two.
        assert T['curbshift']==bytes([2]*6+[6,2,2])
        T['pavesub']=bytes([255]*3+[T['loggap'][j-2] for j in range(3,128)])
        # 255 is not a valid subtraction class. A zero gap bypasses
        # freshscale, and has gain=255, which already hides the base.
        cut(' sta bot\n ldx mat\n lda wallgap','gotground:', ''' sta bot
 ldx wallgap
 lda mat
 cmp #6
 bne facetregular
 txa
 sec
 sbc #4
 bcc endwalk
 tax
facetregular:
 cpx #3
 bcc endwalk
 lda basegain
 sbc pavesub,x
 bcs gotground
 lda #0''')
        if p['vertical']=='shift':
            # Fold the eye into the operand of both loads. Values after
            # the table saturate, so an indexed carry clips without a test.
            high=max(T['logheight'][12+e+d] for d in T['ramp'] for e in (3,4))
            T['groundrise']+=bytes([255])*high
            sub(' sta groundlog\n lda eyeclass,x',''' sta groundlog
 clc
 adc #<groundrise
 sta facetground+1
 sta facetcurb+1
 lda #>groundrise
 adc #0
 sta facetground+2
 sta facetcurb+2
 lda eyeclass,x''')
            cut('projectground:\n',' bpl stillbase', '''projectground:
 tax
facetground: lda $ffff,x''')
            cut('gotground:\n',' bmi endwalk','''gotground:
 tax
facetcurb: lda $ffff,x''')
        # Transfer the two 2-bit phases directly. Preserve grade=0 on
        # discontinuities and leave lastY intact for clipped roofs.
        sub(' sta curbvalue\n and #3\n sta curbcut\n lda curbvalue',' tay\n and #3\n sta curbcut\n tya')
        sub(' lda curbvalue\n sec\n sbc prevcurb',' tya\n sec\n sbc prevcurb')
        sub(' lda curbvalue\n sta prevcurb',' sty prevcurb')
        sub(' sta roofY\n lsr',' tay\n lsr')
        sub(' lda roofY\n sec\n sbc lastY',' tya\n sec\n sbc lastY')
        sub(' lda roofY\n sta lastY',' tya\n sty lastY')
        sub(' lda gainclass,x\n clc\nsetband: adc #0', ' lda gainclass,x\nsetband: ora #0')
        sub(' lda edgeclass,x\n clc\n adc curbcut', ' lda edgeclass,x\n ora curbcut')
        sub(' tax\n jmp squared\nblockend:', ' tax\n bpl squared\nblockend:')
        del T['curbshift']
    if p['beam']!='legacy':
        # 125 locations fit in a 7-bit state. Wall tokens set N on LDY/LDX.
        # Alternating the two index registers leaves A free for the signed
        # Bresenham error even during vertical moves and at shop reveals.
        free=[i for i,m in enumerate(T['city']) if not m]
        walls=sorted({i+d for i in free for d in [1,-1,16,-16] if T['city'][i+d]})
        assert len(free)<=128 and len(walls)<=128
        for axis,d in [('X',1),('Y',16)]:
            v=bytearray()
            for step in [d,-d]:
                for i in free:
                    dest=i+step
                    v.append(128+walls.index(dest) if T['city'][dest] else free.index(dest))
                    assert (walls[v[-1]-128] if v[-1]>=128 else free[v[-1]])==dest
                v.extend([0]*(128-len(free)))
            T['graph'+axis]=bytes(v)
        T['solid']=bytes(walls)
        assert all(T['openindex'][k]==j for j,k in enumerate(free))
        # Patching a pair of operands selects the positive or negative
        # half of each 256-byte transition page. Use carry from SEC for
        # the product difference, and keep the original value for zero Y.
        cut('walkray:\n','hitx:\n cpx hitcell','''walkray:
 ldx ay
 ldy stepx
 bmi xminus
 ldy #0
mulxplus: lda $ffff,x
 bne gotx
 beq gotx
xminus:
 ldy #128
mulxminus: lda $ffff,x
gotx:
 sty facetX0+1
 sty facetX1+1
 ldx ax
 ldy stepy
 sec
 bmi yminus
 ldy #0
mulyplus: sbc $ffff,x
 jmp goty
yminus:
 ldy #128
mulyminus: sbc $ffff,x
goty:
 sty facetY0+1
 sty facetY1+1
 ldy mul8,x
 sty erry
 ldx ay
 beq rayonlyxsetup
 ldy mul8,x
 sty errx
 ldx cellid
 ora #0
rayloop:
 bpl rayy
rayx:
facetX0: ldy graphX,x
 bmi facetwallX0
 clc
 adc errx
 bpl facetup
facetleft:
facetX1: ldx graphX,y
 bmi facetwallX1
 clc
 adc errx
 bmi rayx
rayy:
facetY0: ldy graphY,x
 bmi facetwallY0
 sec
 sbc erry
 bmi facetleft
facetup:
facetY1: ldx graphY,y
 bmi facetwallY1
 sec
 sbc erry
 bpl rayy
 bmi rayx
rayonlyxsetup:
 ldx cellid
 ldy #0
 sty errx
 lda #255
 bne rayx
facetwallY1:
 txa
 tay
facetwallY0:
 sta err
 ldx solid-128,y
 ldy city,x
 jmp hity
facetwallX1:
 txa
 tay
facetwallX0:
 ldx solid-128,y
 ldy city,x'''.replace(' bne gotx\n beq gotx',' jmp gotx').replace('facetwallY1:\n txa\n tay\nfacetwallY0:\n sta err','facetwallY1:\n sta err\n txa\n tay\n bmi facetendY\nfacetwallY0:\n sta err\nfacetendY:'))
        if p['beam']=='fused':
            # Decode the terminal only on a wall change. hitcell holds a
            # signed token instead of a physical cell. The cached fallback
            # uses a reserved *positive* sentinel to invalidate that token.
            cut('facetendY:\n','firstx:\n stx hitcell','''facetendY:
 cpy hitcell
 bne facetresolveY
 ldx side
 beq facetresolveY
 cpx #7
 bcs facetresolveY
 jmp facethitY
facetresolveY:
 sty hitcell
 ldx solid-128,y
 ldy city,x
 jmp hity
facetwallX1:
 txa
 tay
facetwallX0:
 cpy hitcell
 bne facetresolveX
 lda side
 bne facetresolveX
 ldx ax
 inc repeated
 lda wallgap
 jmp revisited
facetresolveX:
 sty hitcell
 ldx solid-128,y
 ldy city,x''')
            # Vertical reveals require the original grazing test every
            # time. Make an explicit exception for both exposed cells.
            sub(' cpx #7\n bcs facetresolveY',' cpy #'+str(128+walls.index(0x4e))+'\n beq facetresolveY\n cpy #'+str(128+walls.index(0x8e))+'\n beq facetresolveY')
            sub('firstx:\n stx hitcell','firstx:')
            cut('normalhity:\n','firsty:\n stx hitcell','normalhity:\n jmp firsty\nfacethitY:\n ldx ay\n inc repeated\n lda wallgap\n jmp revisited')
            sub('firsty:\n stx hitcell','firsty:')
            src=src.replace(' ldx camcell\n stx hitcell',' ldx #0\n stx hitcell').replace(' lda camcell\n sta hitcell',' lda #0\n sta hitcell')
        if p['phase']=='quadrant':
            # Keep the complete march specialized until a quadrant
            # changes. A field of view spans at most two sign pairs here.
            cut('lda camx\nand #7\nasl','ldy cellid\nldx viewindex', ''' lda #255
 sta previousquad+1''')
            cut(' sta stepx\n and #15\n sta ay',' tya\n lsr\n lsr\n lsr\n lsr\n tax\n lda vis,x',''' sta stepx
 and #192
previousquad: cmp #255
 beq knowsign
 jsr setquadrant
knowsign:
 lda stepx
 and #15
 sta ay''')
            cut('walkray:\n','rayloop:', '''walkray:
 ldx ay
 beq rayonlyxsetup
mulxbeam: lda gapmul,x
 ldy mul8,x
 sty errx
 ldx ax
 sec
mulybeam: sbc gapmul,x
 ldy mul8,x
 sty erry
 ldx cellid
 ora #0''')
            helper('''setquadrant:
 sta previousquad+1
 and #128
 sta facetX0+1
 sta facetX1+1
 lda camx
 and #7
 bit stepx
 bmi facetgapX
 eor #7
 clc
 adc #1
facetgapX:
 asl
 asl
 asl
 asl
 sta mulxbeam+1
 lda stepx
 asl
 and #128
 sta facetY0+1
 sta facetY1+1
 ldx #240
 lda camy
 and #7
 bit stepx
 bvs facetgapY
 ldx #16
 eor #7
 clc
 adc #1
facetgapY:
 stx stepy
 asl
 asl
 asl
 asl
 sta mulybeam+1
 rts''')
    if p['base']!='legacy':
        # Compile the pair of stores at every possible base row into
        # short row tails. Screen is double buffered, ink is not. During
        # flipstores update each target by the same screen page skew.
        strip=p['base']=='strip'
        block=[]
        labels=[]
        for j in range(9,25):
            where=40*j
            screen='facetput'+str(j)
            sub('sta screen'+str(where//256)+'_0+2\n','sta screen'+str(where//256)+'_0+2\nsta '+screen+'+2\n')
            labels.append(screen)
            block.append(f'''{screen}: sta ${0x4400+where:04x},y
 txa
 sta ${0x400+where:04x},y
 rts''')
        # Direct pair template uses Y for column and X for ink.
        helper('''facetemit:
 sta facetcolor+1
 lda putlow,x
 sta facetdestination+1
 lda puthigh,x
 sta facetdestination+2
facetcolor: lda #0
 ldy column
 ldx facetdye
facetdestination: jmp $ffff
putlow: .byte '''+','.join('<'+k for k in labels)+'''
puthigh: .byte '''+','.join('>'+k for k in labels)+'\n'+'\n'.join(block))
        D['facetdye']=D['xtmp']
        sub(' lda putlow,x',' lda putlow-9,x')
        sub(' lda puthigh,x',' lda puthigh-9,x')
        cut('autojmp0wallend:\n',' cpx curbrow\n bne glideraised', '''autojmp0wallend:
 ldy mat
 lda facadeink,y
 sta facetdye''')
        cut('floorstyleok:\n',' cpx curbrow\n bcc startpaving','''floorstyleok:
 jsr facetemit
 ldx bot''')
        if strip:
            cut('lastpaver:\n',' ldy curbindex\n lda curbupper,y','''lastpaver:
 lda #12
 sta facetdye
 ldy curbindex
 lda curbmiddle,y
 jsr facetemit
 ldx curbrow''')
            # Directly enter a stub from Y when the correct row is
            # known. The other two curb edges keep their own pointer.
        # No need to store A and load again: carry the glyph through
        # the pointer calculation in Y and load X with the colour.
        sub(' sta facetcolor+1\n lda putlow-9,x',' tay\n lda putlow-9,x')
        sub('facetcolor: lda #0\n ldy column',' tya\n ldy column')
    if p['ramp']=='table':
        # Compile endpoint sign, offscreen and height to one per-material
        # class at frame setup. Most material heights sit above the eye.
        assert len(T['heights'])==9
        for k in ('elevated','facetroof'):
            assert k not in T
        T['elevated']=bytes(9)
        sub(' sta oldbase\n lda angle',''' sta oldbase
 ldx #8
facetprepare:
 lda heights,x
 sec
 sbc eye
 beq facetflat
 bmi facetbelow
 tay
 lda logheight+12,y
 bne facetabove
 lda #1
 bne facetabove
facetflat:
 lda #254
 bne facetabove
facetbelow:
 lda #255
facetabove:
 sta elevated,x
 dex
 bpl facetprepare
 lda angle''')
        # Height one has logarithm zero. Use the same byte as the table.
        sub(' lda logheight+12,y\n bne facetabove\n lda #1\n bne facetabove',' lda logheight+12,y\n jmp facetabove')
        cut('flatface:\n',' adc gain\n bcs invisible','''flatface:
 lda elevated,y
 cmp #254
 beq horizon
 bcc facetroof
 lda heights,y
 sec
 sbc eye
 jmp beloweye
facetroof:''')
    if p['slice']!='legacy':
        # Only install rows inside the statically reachable union for
        # this texture. The dark reveal uses a constant glyph everywhere.
        starts={int(k):int(x) for x,k in re.findall(r'lda wallbands\+(\d+),y\n sta wrow(\d+)\+1',src)}
        assert len(starts)==25
        live=[set() for i in range(84)]
        for eye in {r+h for r in T['ramp'] for h in (3,4)}:
            for g in range(256):
                key=T['gainclass'][g]+T['eyeclass'][eye]
                j=g+T['logheight'][12+eye]
                bottom=T['groundrise'][j] if j<256 else 255
                end=bottom>>2 if bottom<128 else 25
                for height in T['heights'][1:7]:
                    h=height-eye
                    q=g+T['logheight'][12+h]
                    y=76 if not h else (-1 if h>0 else 198)
                    if h and q<256:y=min(198,76+(-1 if h>0 else 1)*T['pow2'][q])
                    top=0 if y<0 else y//8+1
                    live[key].update(range(top,end))
        chain=[int(v) for v in re.findall(r'sta wrow(\d+)\+1',src)]
        # A symbol can occur on a previously patched row, so every row
        # touched by *any* future use of this key has to be installed.
        T['patchrow']=bytes(6*min([i for i,r in enumerate(chain) if r in rows]+[21]) for rows in live)
        if p['slice']=='live':
            # Reclaim unreachable table slots by packing holes between
            # short row vectors. Every accessed slot must decode exactly.
            storage={}
            order=sorted(chain,key=lambda r:-sum(r in v for v in live))
            ends={}
            for r in order:
                cells={k:T['wallbands'][starts[r]+k] for k,v in enumerate(live) if r in v}
                if not cells:ends[r]=0;continue
                offset=-min(cells)
                while any(k+offset in storage and storage[k+offset]!=val for k,val in cells.items()):offset+=1
                ends[r]=offset
                for k,val in cells.items():storage[k+offset]=val
            T['wallbands']=bytes(storage.get(x,0) for x in range(max(storage)+1))
            src=re.sub(r'lda wallbands\+(\d+),y\n sta wrow(\d+)\+1',lambda m:'lda wallbands+'+str(ends[int(m[2])])+',y\n sta wrow'+m[2]+'+1',src)
    return src
