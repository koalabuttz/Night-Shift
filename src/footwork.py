"""Compiler pass for the Footwork edition. All tables run on the 6510."""
import re
import walkers
from citizens import paths
from ride import cut

def apply(src,T,D,pointers):
    def change(a,b):
        nonlocal src
        assert a in src, a
        src=src.replace(a,b)
    # $0800..$08ff is dead after the BASIC bootstrap jumps into the city.
    # Give the old VIC sprite bank a full KiB by staging colours at $0400.
    for k,v in list(D.items()):
        if 0x400<=v<0x500:D[k]=v+0x400
    change('+$4c00','')
    change('+$4bff','-1')
    change(' lda $0400,x\n sta $5000,x\n','')
    src=cut(src,' ldx #0\nbookrestore:', ' lda $dd00','')
    change('Copy the live actor page before borrowing $0400.', 'Borrow the colour staging page at $0400.')
    src=re.sub(r'\$5[89ab][0-9a-f]{2}\b',lambda m:'$%04x'%(int(m[0][1:],16)-0x5400),src)
    change(' ora #$58\n',' ora #$04\n')
    D.update(sptrval=0x980,cacheart=0x990,cachebank=0x998)
    walkers.install(T)
    assert len(T['smallprops'])<=256
    change(' adc #$9a',' adc #$9c')
    # Direction in binary turns. A zero-length first leg faces its successor.
    def facing(x,y,a,b,v):
        dx=64 if a>x else 192
        dy=0 if b>y else 128
        if x==a:return (dy,dy)
        if y==b:return (dx,dx)
        return (dy,dx) if v else (dx,dy)
    T['outward'],T['afterbend']=map(bytes,zip(*(facing(*p) for p in paths)))
    T['closebase']=bytes([0x64,0x68,0x60,0x6c])
    T['middlebase']=bytes([0x96,0x98,0x96,0x9a])
    change('personready:', '''personready:
 ldy route
 lda secondstep
 bne facebend
 lda outward,y
 jmp faceturn
facebend:
 lda afterbend,y
faceturn:
 ldy direction
 beq goingout
 eor #128
goingout:
 sec
 sbc angle
 clc
 adc #32
 lsr
 lsr
 lsr
 lsr
 lsr
 lsr
 sta arot,x''')
    src=cut(src,' bcs singleprop','singleprop:', ''' bcs singleprop
 cmp #3
 beq walkerframe
 lda sspd
 beq restfoot
 lda stime
 lsr
 lsr
 and #3
restfoot:
 ora #$48
 jmp singleptr
walkerframe:
 ldy arot,x
 lda gait,x
stepframe:
 sta singleid
 lda best
 cmp #37
 bcs farfoot
 cmp #22
 bcs midfoot
 lda singleid
 and #3
 ora closebase,y
 jmp singleptr
midfoot:
 lda singleid
 and #1
 ora middlebase,y
 jmp singleptr
farfoot:
 lda singleid
 and #1
 ora #$94
 jmp singleptr''')
    # Only the sign of X is consumed. Y also needs the row stride.
    assert set(T['stepXX'])=={1,255} and set(T['stepYY'])=={16,240}
    assert max(T['absYY'])==15
    T['absYY']=bytes(v|(x&128)|((y&128)>>1) for v,x,y in zip(T['absYY'],T.pop('stepXX'),T.pop('stepYY')))
    change(' lda absYY,y\n sta ay\n lda stepXX,y\n sta stepx\n lda stepYY,y\n sta stepy',''' lda absYY,y
 sta stepx
 and #15
 sta ay
 lda #16
 bit stepx
 bvc positiveY
 lda #240
positiveY:
 sta stepy''')
    # Exact adjacent projection reuse. Reconstruct the three derivatives
    # against this column's immediate predecessor, whose cuts now match.
    D.update(reusegap=0x0b,reuseside=0x32,reusemat=0x33)
    change(' sta oldgap\n lda angle',' sta oldgap\n sta reusegap\n lda angle')
    change('touchingwall:\n lda #255','touchingwall:\n lda #255\n sta reusegap')
    change('gainready:\n sta basegain','''gainready:
 cmp basegain
 bne freshscale
 ldx wallgap
 cpx reusegap
 bne freshscale
 ldx side
 cpx reuseside
 bne freshscale
 ldx mat
 cpx reusemat
 bne freshscale
runface:
 lda #0
 sta grade
 lda #39
 sec
 sbc roofcut
 sta slope
 lda curbcut
 bmi reused
 ora #8
 sta curbindex
reused:
 rts
freshscale:
 sta basegain
 sty reusegap
 ldx side
 stx reuseside
 ldx mat
 stx reusemat''')
    # Parked camera. Hold the active display while rerunning all living
    # things, including car masks and near-person choice. The idle path
    # never touches the back buffer, the VIC matrix flag or road scratch.
    D.update(fastpass=0x3f6,validscene=0x3f7,prevpose=0x8e0,prevcar=0x8e6,
             prevwear=0x8e7,signs=0x8e8,neonrow=0x900,neoncol=0x928,neonbase=0x950)
    for what in ['ledger','diskjob']:
        change(' jsr '+what+'\n',' jsr '+what+'\n lda #0\n sta validscene\n')
    change(' jsr camera\n jsr geometry',''' jsr camera
 jsr checkscene
 sta fastpass
 beq renderall
 jsr actors
 jsr relight
 jsr postactors
 jmp scaninput
renderall:
 jsr geometry''')
    change(' jsr present\n jsr controls',' jsr present\nscaninput:\n jsr controls')
    change('actorsdone:jmp taillights','''actorsdone:
 lda fastpass
 beq lightcar
 rts
lightcar:jmp taillights''')
    change(' ldx #7\n ldy #14\nwritesprites:', 'postactors:\n ldx #7\n ldy #14\nwritesprites:')
    change(' sta $d015\n lda backflag',' sta $d015\n lda fastpass\n bne keeppage\n lda backflag')
    change(' lda spritepage\n eor #12','keeppage:\n lda spritepage\n eor #12')
    change(' sta signpos\nnextletter:', ''' sta signpos
 ldy signs
 sta neonrow,y
 lda column
 sta neoncol,y
 txa
 sta neonbase,y
 inc signs
nextletter:''')
    change('archiveend:', '''checkscene:
 lda sstall
 ora swanted
 bne chaseactive
 lda validscene
 beq keymiss
 ldx #5
matchpose:
 lda sx,x
 cmp prevpose,x
 bne keymiss
 dex
 bpl matchpose
 ldx sride
 cpx prevcar
 bne keymiss
 txa
 bmi keyhit
 lda sdents,x
 cmp prevwear
 bne keymiss
keyhit:
 lda #1
 rts
keymiss:
 ldx sride
 stx prevcar
 bmi cachepose
 lda sdents,x
 sta prevwear
cachepose:
 ldx #5
rememberpose:
 lda sx,x
 sta prevpose,x
 dex
 bpl rememberpose
 lda #1
 jmp savevalid
chaseactive:
 lda #0
savevalid:
 sta validscene
 lda #0
 sta signs
 rts
; Check the actual live character before changing a sign's ink. Another
; surface might have covered a letter after the sign was first painted.
relight:
 lda stime
 lsr
 lsr
 and #15
 cmp signbeat
 beq litdone
 sta signbeat
 ldx signs
 beq litdone
nextneon:
 dex
 stx signbase
 lda neonrow,x
 sta signpos
 lda neoncol,x
 sta column
 lda neonbase,x
 tax
 lda #5
 sta signcount
relightletter:
 ldy signpos
 lda rowlo,y
 sta destptr
 lda rowhi,y
 eor #4
 sta destptr+1
 ldy column
 lda (destptr),y
 cmp letters,x
 bne skiprelight
 lda destptr+1
 and #3
 ora #$d8
 sta destptr+1
 txa
 clc
 adc signbeat
 and #15
 bne litnormal
 lda #1
 bne litstore
litnormal:
 lda signink,x
litstore:
 sta (destptr),y
skiprelight:
 dec signpos
 inx
 dec signcount
 bne relightletter
 ldx signbase
 bne nextneon
litdone:
 rts
archiveend:''')
    change('neonsign:\n lda mat\n cmp #7\n bcs nosign', '''neonsign:
 lda mat
 cmp #7
 bcc tryneon
 rts
tryneon:''')
    # Thread the per-column stages together. The original readable routines
    # still exist in the generator, but the common case just falls through.
    def take(a,b):
        nonlocal src
        i=src.index(a);j=src.index(b,i)
        body=src[i:j]
        src=src[:i]+src[j:]
        return body
    w=take('windowcolumn:', 'windowend:').rstrip().removesuffix(' rts').replace(' rts',' jmp projectface')
    face=take('projectface:', 'trimroof:').rstrip().removesuffix(' rts').replace(' rts',' jmp postface')
    ground=take('projectground:', 'flipstores:').rstrip().removesuffix(' rts').replace(' rts',' jmp postground')
    face=face.replace(' jsr projectground',ground+'\npostground:')
    neon=take('neonsign:', 'taillights:').replace(' rts',' jmp checkdeck')
    testdeck=take('deck:', 'deckstart:').replace('deckskip:rts','deckskip:').replace(' bcs deckstart',' bcs usedeck').replace(' bpl deckstart',' bpl usedeck')
    testdeck=testdeck.replace('bmi deckstart','bmi usedeck').replace('deckskip:', 'usedeck: jsr deckstart\ndeckskip:')
    change(' jsr windowcolumn\n jsr projectface', w+'\n'+face+'\npostface:')
    # Keep drawcolumn callable. finishcurb is both a shared tail and a
    # subroutine used by curbs spanning more than one character.
    change(' jsr neonsign\n jsr deck',neon+'\ncheckdeck:\n'+testdeck)
    # Resolve the horizontal pane shape in one indexed load per edge.
    # Clamp both ends to 0..4. The left end is already multiplied by five.
    # Carry from colleft vs mullion is deliberately not reused.
    T['windowX']=bytes(range(0,160,4))
    T['leftweight']=bytes(min(4,z)*5 for z in range(5))
    change(' lda column\n asl\n asl\n sta colleft\n lda winright', ' ldx column\n lda windowX,x\n sta colleft\n lda winright')
    src=cut(src,'startpositive:', 'noopening:', '''startpositive:
 ldx colleft
 cpx mullion
 bne skipmullion
 lda #1
skipmullion:
 cmp #4
 bcs noopening
 tax
 lda leftweight,x
 adc xtmp
 tax
 lda xshape,x
 jmp paneindex''')
    # The normal, material and distance of a repeated raw ray already
    # match the preceding one. The perspective gain may still differ.
    change(' cmp basegain\n bne freshscale\n ldx wallgap\n cpx reusegap',''' cmp basegain
 bne freshscale
 ldx repeated
 bne runface
 cpy reusegap''')
    # Material & normal are only needed when it is a different raw ray.
    change(' sta depth\n ldx column\n sta wallz,x',' sta depth\n sta wallz,x')
    # Remove two needless reloads on road marks that make it past the wall test.
    change(' bcc autojmp0skipmark\n jmp skipmark',' bcc autojmp0skipmark\n rts')
    change(' bcs autojmp1skipmark\n jmp skipmark',' bcs autojmp1skipmark\n rts')
    change('qshowmark:\n lda objd','qshowmark:')
    change(' lda pzs,x\n sta objz\n ldy objcol',' ldy objcol')
    change('renderdash:\n jsr dashsegment','renderdash:\n lda pzs,x\n sta objz\n jsr dashsegment')
    # The sky and row index are derived once here for the whole sweep.
    change(' lda #0\n sta column\nnextcol:', ' lda angle\n lsr\n sta skyphase\n lda #0\n sta column\nnextcol:')
    change('drawcolumn:\nlda angle\nlsr\nclc\nadc column\nand #127\nsta skyphase','drawcolumn:')
    change(' inc column\n ldx column',' inc skyphase\n bpl phaseok\n lda #0\n sta skyphase\nphaseok:\n inc column\n ldx column')
    # Hold fire while the packed game starts to step into a repeatable
    # crossing scene. Latch the input so this press is consumed only once.
    change(' sta keylast\n rts\nresidents:', ''' sta keylast
 lda $dc00
 and #16
 bne normaldrive
 lda #$58
 sta seedL
 lda #$93
 sta seedH
 lda #32
 sta px
 lda #24
 sta py
 lda #166
 sta ticks
 lda #1
 sta clockH
 sta lastbutton
 lda #0
 sta driving
 lda #255
 sta ride
normaldrive:
 rts
residents:''')
    return src
