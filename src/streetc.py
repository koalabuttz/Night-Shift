"""Partial evaluator for Night Shift's v5 map and North Quay terrain."""
from dataclasses import dataclass
import re
@dataclass(frozen=True)
class Deck:
    x0:int=48
    x1:int=83
    y0:int=88
    y1:int=112
    rail:int=4
    def sample(self,x,y,z):
        if not (self.x0<=x<self.x1 and self.y0<=y<self.y1):
            return 0,0
        if y<self.y0+self.rail or y>=self.y1-self.rail:
            return z[x]+1,59+(x//4)%2
        return z[x],(90 if x%8<2 else 80)

def compact(words):
    # Every nonidentical four-sector word must occur as a contiguous slice.
    # Merge suffix / prefix overlaps, in descending order, deterministic ties.
    pool=sorted(set(words))
    for n in (3,2,1):
        merged=True
        while merged:
            merged=False
            for i,u in enumerate(pool):
                j=next((j for j,v in enumerate(pool) if i!=j and u[-n:]==v[:n]),None)
                if j is not None:
                    pool[i]+=pool[j][n:]
                    pool.pop(j)
                    merged=True
                    break
    blob=b''.join(pool)
    offsets=[blob.index(w) for w in words]
    assert max(offsets)<=255
    assert all(blob[k:k+4]==word for k,word in zip(offsets,words))
    return blob,bytes(offsets)

def visibility(T,D,src):
    n=T['city'].count(0)
    grid=T.pop('wallcache')
    words=[grid[c+q*512:c+q*512+512:128] for q in range(4) for c in range(n)]
    assert all(len(w)==4 for w in words)
    bank,offsets=compact(words)
    T['viewwords']=bank
    T['viewindex']=offsets
    D['vis']=0x80
    setup=['ldy cellid']
    for q in range(4):
        setup.append(f'ldx viewindex+{n*q},y')
        for j in range(4):
            setup.extend([f'lda viewwords+{j},x',f'sta vis+{q*4+j}'])
    print(f'Visibility compiler: {n} cells, {len(set(words))} words, {len(bank)} dictionary + {len(offsets)} index bytes.')
    # Refresh only on entry to a new view. Direct entry to nextcol also works
    # for the unmodified independent single-ray test.
    src=src.replace('nextcol:\n','nextcol:\n'+'\n'.join(setup)+'\n')
    return src[:src.index(' lda vclo,x')]+' lda vis,x\n'+src[src.index(' beq walkray'):]

def raster(T,D,src):
    # At build time the terrain is a complete table of (height, glyph).
    # Two x coordinates are interchangeable if they have the same profile
    # across *all* y. Ditto for y. Emit the product of those equivalence classes.
    deck=Deck()
    z=T['ramp']
    a=[[deck.sample(x,y,z) for x in range(256)] for y in range(256)]
    def factor(lines):
        unique={}
        for i,line in enumerate(lines):
            unique.setdefault(tuple(line),i)
        return [list(unique).index(tuple(line)) for line in lines],list(unique.values())
    xs,xc=factor(list(zip(*a)))
    ys,yc=factor(a)
    pitch=1<<(len(xc)-1).bit_length()
    assert pitch*len(yc)<=256
    T['mapX']=bytes(xs); T['mapY']=bytes(y*pitch for y in ys)
    table=[(0,0)]*(pitch*len(yc))
    for j,y in enumerate(yc):
        for i,x in enumerate(xc):
            table[j*pitch+i]=a[y][x]
    assert all(table[T['mapX'][x]|T['mapY'][y]]==a[y][x] for y in range(256) for x in range(256))
    print('Terrain compiler:',len(xc),'x classes,',len(yc),'y classes,',len(table),'slots, all 65536 addresses checked')
    T['mapGlyph']=bytes(g for h,g in table)
    T['mapBias']=bytes((6-h)*8 for h,g in table)
    fx,fy=T.pop('floorx'),T.pop('floory')
    dist=T.pop('fdist')[1::2]
    assert len(dist)==8 and list(dist)==sorted(set(dist)) and max(dist)<127
    T['thresholds']=bytes([d+1 for d in dist]+[255])
    raw=T.pop('groundrow')
    T['rowSteps']=raw[1::2]
    for i in range(8):
        table=fx[1+i*2::16]+fx[1+i*2::16][:16]
        assert table[16:]==fy[1+i*2::16]
        T[f'delta{i}']=table
    # Reuse foreground scratch only during the geometry pass.
    D.update(dtop=0x90,dlength=0x98,ddepth=0xa0,dglyph=0xa8,dcount=0x2e,dindex=0x2f)
    code=['deckstart:','lda rayang','lsr','lsr','tay','cmp lastdeck','beq dresume',
          'sta lastdeck','lda #0','sta dcount','lda #25','sta floorlim','jmp probe0',
          'dresume:','ldx fidx','lda rawdist','cmp thresholds,x','bcs djump','jmp deckpaint',
          'djump:','lda probelo,x','sta tabptr','lda probehi,x','sta tabptr+1','jmp (tabptr)',
          'probelo: .byte '+','.join(f'<run{i}' for i in range(8)),
          'probehi: .byte '+','.join(f'>run{i}' for i in range(8))]
    for i,d in enumerate(dist):
        code+=[f'probe{i}:','lda rawdist',f'cmp #{d+1}',f'bcs run{i}',f'ldx #{i}','jmp dstop',
              f'run{i}:',f'lda delta{i},y','clc','adc camx','tax','lda mapX,x','sta fxworld',
              f'lda delta{i}+16,y','clc','adc camy','tax','lda mapY,x','ora fxworld','tax',
              'stx fxworld','lda mapBias,x','clc','adc camfloor','tax',f'lda rowSteps+{i},x',
              'cmp floorlim',f'bcs pass{i}','sta deckrow','ldx fxworld','lda mapGlyph,x',f'beq update{i}',
              'ldx dcount','sta dglyph,x',f'lda #{d}','sta ddepth,x','lda deckrow','sta dtop,x',
              'lda floorlim','sec','sbc deckrow','sta dlength,x','inc dcount',
              f'update{i}:','lda deckrow','sta floorlim',f'pass{i}:']
    code+=['ldx #8','dstop:','stx fidx','deckpaint:','ldy #0','dnext:','cpy dcount','bcs dfinish',
           'lda ddepth,y','cmp rawdist','bcs dfinish','ldx dtop,y','lda dll,x','sta drun+1',
           'lda dlh,x','sta drun+2','lda dglyph,y','cmp #80','bne deckink',
           'lda column','and #7','tax','lda decklight,x','clc','adc dtop,y','adc camx','and #31','tax',
           'lda wetdeck,x','deckink:','sta floorstyle','lda dlength,y','iny','sty dindex',
           'tay','ldx column','lda floorstyle','drun: jmp $ffff','dfinish: rts',
           'dll: .byte '+','.join(f'<drow{j}' for j in range(25)),
           'dlh: .byte '+','.join(f'>drow{j}' for j in range(25))]
    for j in range(25):
        code += [f'drow{j}:',f'sta ${0x4400+j*40:04x},x','lda #11',f'sta ${0x5800+j*40:04x},x','dey',f'beq dout{j//8}','lda floorstyle']
        if j%8==7 or j==24:
            code += ['jmp dcontinue'+str(j//8),f'dout{j//8}:','ldy dindex','jmp dnext',f'dcontinue{j//8}:']
    code+=['rts']
    # Row projection table is biased by five. mapBias uses six so that
    # projection from eyes 3..9 never wraps in an unsigned table offset.
    src=src.replace('geometry:\n','geometry:\n lda eye\n sec\n sbc #1\n asl\n asl\n asl\n sta camfloor\n')
    return src[:src.index('deckstart:')]+'\n'.join(code)+'\n'

def flip(src):
    # The four high bytes to install are shared by all stores to each page.
    groups=[[] for _ in range(4)]
    def mark(m):
        if m.group(1).startswith(('sta $47f8','sta $47f9')):return m.group(0)
        page=int(m.group(2),16)-0x44
        tag='screen'+str(page)+'_'+str(len(groups[page]))
        groups[page].append(tag)
        return tag+': '+m.group(1)
    src=re.sub(r'(?m)^ *(sta \$(4[4-7])[0-9a-f]{2}(?:,[xy])?) *$',mark,src)
    body=['flipstores:', 'lda backflag','lsr','lsr','ora #64']
    for i,tags in enumerate(groups):
        if i:body.append(f'eor #{(i-1)^i}')
        body += ['sta '+t+'+2' for t in tags]
    body+=['ldx #24','fliprow: lda rowhi,x','eor #4','sta rowhi,x','dex','bpl fliprow','rts']
    return src+'\n'+'\n'.join(body)+'\n'

def compositor(T,D,src):
    # The panorama is the same reversed loop as stock v5, starting at the
    # first uncovered row. The street is the forward half below the plinth.
    # Generate both fall-through chains with 40-character row addressing.
    src=src.replace(' jsr clearview\n','')
    a=['drawcolumn:', 'ldx top','bne yes_sky','jmp nosky','yes_sky:','lda skylo,x','sta upjmp+1','lda skyhi,x','sta upjmp+2',
       'lda angle','lsr','clc','adc column','and #127','tay','ldx column','upjmp: jmp $ffff']
    for j in reversed(range(24)):
        a+=[f'skyentry{j+1}:',f'lda pano{j},y' if j<9 else f'lda #{T["bgchars"][j]}',
            f'sta ${0x4400+j*40:04x},x',f'lda skycolor{j},y' if 'skycolor'+str(j) in T else f'lda #{T["bgcolors"][j]}',
            f'sta ${0x5800+j*40:04x},x']
    a+=['skyentry0:','nosky:', 'ldx bot','cpx #24','bne yes_road','jmp noground','yes_road:','lda streetlo-9,x','sta downjmp+1','lda streethi-9,x','sta downjmp+2',
        'lda angle','lsr','clc','adc column','and #7','ora wetrow,x',
        'ldx wetphase','beq dimreflection','ora #8','tax','ldy #1','lda (paintptr),y','ora #8','bne paintwet',
        'dimreflection:','tax','lda #14','paintwet:','sta laneshine','txa','tay','ldx column','downjmp: jmp $ffff']
    for j in range(10,25):
        a += [f'streetentry{j-1}:', f'lda rain{j},y',f'sta ${0x4400+j*40:04x},x', 'lda laneshine',f'sta ${0x5800+j*40:04x},x']
    a += ['noground:','ldx bot','lda basecut','bpl stopbefore','inx','stopbefore:']
    src=src[:src.index('clearview:')]+'\n'.join(a)+'\n'+src[src.index(' lda wlow,x'):]
    src=src.replace(' ldx top\n lda wlow,x',' ldx top\n lda roofcut\n bmi same_start\n cpx bot\n beq same_start\n inx\nsame_start:\n lda wlow,x')
    for pre,rows in [('sky',range(25)),('street',range(9,24))]:
        for which,op in [('lo','<'),('hi','>')]:
            src+='\n'+pre+which+': .byte '+','.join(op+pre+'entry'+str(k) for k in rows)+'\n'
    return src

def profiles(T,D,src):
    # Lifetime coloring. These temporaries are private to the foreground.
    for j,k in enumerate(('prevside prevdepth prevcurb curbvalue curbindex wallgap wallbay '
                           'wallplane priorplane priorbay priormat prioraxis winleft winright '
                           'mullion openingbank lastdeck').split()):D[k]=0x6f+j
    for j,k in enumerate('leftpoint rightpoint jambdepth colleft xtmp repeated oldmat oldwalk'.split()):D[k]=2+j
    # The three distinct tests for projection equivalence are intentionally
    # separate. Wall hit, pane coverage and curb slope do not share a key.
    src=src.replace('fresh_ray:\n','fresh_ray:\n ldx #0\n stx repeated\n')
    src=src.replace(' jmp project_column\nno_reuse:', ' sta repeated\n jmp project_column\nno_reuse:')
    src=src.replace('frontwindows:\n','frontwindows:\n lda repeated\n beq freshpane\n jmp coverage\nfreshpane:\n')
    # Base and curb are always elevations of the eye. Select their table
    # addresses once per frame, biasing vertical positions at compile time.
    T['elev']=bytes(s+38 if s+38<100 else 255 for s in T['elev'])
    src=src.replace('geometry:\n','''geometry:
 ldx eye
 lda elevlo,x
 sta baseval+1
 sta curbval+1
 lda elevhi,x
 sta baseval+2
 sta curbval+2
''')
    # For ordinary walls, bounds depend on depth, material and the walkgap
    # for the normal axis. The recessed storefront has a separate formula.
    i=src.index(' ldx mat',src.index('havewallbay:'))
    j=src.index(' lda mat\n cmp #6\n bcc regularcurb',i)
    src=src[:i]+''' lda side
 cmp prevside
 bne newprofile
 lda depth
 cmp prevdepth
 bne newprofile
 lda mat
 cmp #6
 bcs newprofile
 cmp oldmat
 bne newprofile
 ldx ax
 lda side
 beq checkwalk
 ldx ay
checkwalk:
 lda walkgap,x
 cmp oldwalk
 bne newprofile
 ; The curb value and side didn't change. Choose the zero slope.
 lda edgeclass+8
 clc
 adc curbcut
 sta curbindex
 jmp profileok
newprofile:
 ldx ax
 lda side
 beq getwalk
 ldx ay
getwalk:
 lda walkgap,x
 sta oldwalk
 ldx mat
 stx oldmat
 lda heights,x
 sec
 sbc eye
 bmi lowroof
 tax
 lda elevlo,x
 sta tabptr
 lda elevhi,x
 sta tabptr+1
 ldy depth
 lda #76
 sec
 sbc (tabptr),y
 bcs roofvisible
 lda #255
 sta roofcut
 lda #0
 beq roofrow
lowroof:
 jsr absolute
 tax
 jsr elevlookup
 bpl roofvisible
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
 ldy depth
baseval: lda $ffff,y
 sta temp
 bpl basevisible
 sta basecut
 lda #24
 sta bot
 jmp curbclipped
basevisible:
 and #3
 sta basecut
 lda temp
 lsr
 lsr
 sta bot
'''+src[j:]
    i=src.index('regularcurb:\n')
    j=src.index(' lda side\n cmp prevside',i)
    src=src[:i]+'''regularcurb:
 lda depth
 sec
 sbc oldwalk
 bcc curbclipped
 beq curbclipped
curbdepth:
 tay
curbval: lda $ffff,y
 bmi curbclipped
 sta curbvalue
 and #3
 sta curbcut
 lda curbvalue
 lsr
 lsr
 jmp curbready
curbclipped:
 lda #255
 sta curbcut
 sta curbvalue
 lda #24
curbready:
 sta curbrow
 ldx #8
'''+src[j:]
    return src.replace(' jsr drawcolumn\n','profileok:\n jsr drawcolumn\n')

def cameras(T,D,src):
    # The linker page-aligns rotation products. Center signed input at +128.
    # A camera translation becomes an address displacement patched once per
    # view. Each quadrant gets two signed sums with constant operand signs.
    old=T['rotprod']
    T['rotprod']=bytes(old[p+(j^128)] for p in range(0,len(old),256) for j in range(256))
    axis=['northview','eastview','southview','westview']
    views=axis+[f'rotate{q}' for q in range(4)]
    out=['viewlo: .byte '+','.join('<'+s for s in views),
         'viewhi: .byte '+','.join('>'+s for s in views)]
    signs=[(1,1),(1,-1),(-1,-1),(-1,1)]
    for q,(ss,cs) in enumerate(signs):
        out += [f'rotate{q}:','ldx objx','ldy objy']
        for dst,sx,sy,tx,ty in [('objd',ss,cs,'sin','cos'),('lateral',cs,-ss,'cos','sin')]:
            out += [f'{tx}X{q}: lda $ffff,x']
            add=sx==sy
            out += ['clc' if add else 'sec',f'{ty}Y{q}: '+('adc' if add else 'sbc')+' $ffff,y']
            if sx<0:out += ['eor #255','clc','adc #1']
            out+=['sta '+dst]
        out.append('rts')
    start=src.index('viewlo:')
    src=src[:start].replace('jsr cameraspace','jsr rotate0')+'\n'.join(out)+'\n'+src[src.index('groundy:',start):]
    i=src.index(' and #63',src.index('camera:'))
    src=src[:i]+''' asl
 rol
 rol
 and #3
 tax
 lda angle
 and #63
 beq setview
 txa
 ora #4
 tax
'''+src[src.index('setview:',i):]
    a=['lda angle','and #63','bne prepview','rts','prepview:']
    for v in 'XY':
        a+=['lda #128','sec','sbc cam'+v.lower()]
        for t in ('sin','cos'):
            a+=[f'sta {t}{v}{q}+1' for q in range(4)]
    a+=['lda angle','lsr','lsr','tay']
    for t in ('sin','cos'):
        if t=='cos':a+=['tya','clc','adc #16','and #63','tay']
        a+=['lda basis,y','clc','adc #>rotprod']
        for v in 'XY':
            a+=[f'sta {t}{v}{q}+2' for q in range(4)]
    a+=['rts']
    i=src.index(' lda angle',src.index(' stx camcell'))
    return src[:i]+'\n'.join(a)+'\n'+src[src.index('halfboom:',i):]

def publish(src):
    # Stream color memory in 20 parallel groups. 120-byte body stays
    # within branch reach. Sprite commit and screen flip are unchanged.
    parts=[' ldx #49','publish:']
    for i in range(20):
        parts.extend([f'lda ${0x5800+i*50:04x},x',f'sta ${0xd800+i*50:04x},x'])
    parts+=['dex','bpl publish']
    return src[:src.index(' ldx #0',src.index('present:'))]+'\n'.join(parts)+'\n'+src[src.index(' ldx #7',src.index('present:')):]

def walk(T,D,src):
    # For one viewpoint the gaps to the four cell edges are constants.
    # Select them once at entry, along with the rows of the product table.
    T['gapmul']=bytes(g*q for g in range(9) for q in range(16))
    del T['muloff']
    setup=[]
    for coord,other in [('x','y'),('y','x')]:
        for sign in ('minus','plus'):
            setup += ['lda cam'+coord,'and #7']
            if sign=='plus': setup+=['eor #7','clc','adc #1']
            setup+=['sta gap'+coord+sign+'+1','asl','asl','asl','asl','clc',
                    'adc #<gapmul','sta mul'+coord+sign+'+1','lda #>gapmul','adc #0','sta mul'+coord+sign+'+2']
    src=src.replace('nextcol:\n','nextcol:\n'+'\n'.join(setup)+'\n')
    # gapx*ay - gapy*ax. The first term is kept in A across the second
    # sign dispatch. Loads must preserve carry until the subtraction.
    start=src.index('walkray:')
    end=src.index(' lda ax\n asl',start)
    src=src[:start]+'''walkray:
 ldx ay
 ldy stepx
 bmi xminus
gapxplus: lda #0
 sta gapx
mulxplus: lda $ffff,x
 ldy #$e8
 bne gotx
xminus:
gapxminus: lda #0
 sta gapx
mulxminus: lda $ffff,x
 ldy #$ca
gotx:
 sty faststep
 ldx ax
 ldy stepy
 sty rayadvance+1
 sec
 bmi yminus
gapyplus: ldy #0
 sty gapy
mulyplus: sbc $ffff,x
 jmp goty
yminus:
gapyminus: ldy #0
 sty gapy
mulyminus: sbc $ffff,x
goty:
 sta err
'''+src[end:]
    start=src.index(' lda stepy\n sta rayadvance+1')
    end=src.index(' ldx camcell',start)
    return src[:start]+src[end:]
