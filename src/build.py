from pathlib import Path
from math import *
import json,collections
from art import make,blob
from precalc import extra
from visuals import install
from asm import assemble
from disk import write_disk,extract
ROOT=Path(__file__).resolve().parent
T,g=make();extra(T,g);install(T)
T.pop("skypat")
fish=T["fisheye"];T["fisheye"]=b"".join(fish[i*128:(i+1)*128] for i in range(0,20,2))
def txt(s):return blob((ord(c)-64 if 'A'<=c<='Z' else ord(c)) for c in s)
def label(s):return txt(s.ljust(40)[:40])
T.update(header=label('  NIGHT SHIFT              P I E R   0 9'),route=label('  HARBOR DISTRICT   / '),bottomline=label('  NORTH TO THE DOCKS - LEFT FOR FLYOVER'),dash=label('  DRIVING  SPD 0          HEADING: NE'),footdash=label('  ON FOOT                 HEADING: NE'),drivehelp=label('  UP GAS  DOWN BRAKE/REV   FIRE GET OUT'),foothelp=label('  UP/DOWN WALK  TURN L/R  FIRE GET IN'),names=b''.join(txt(s.ljust(12)) for s in ['FLYOVER','NORTH QUAY','SERVICE LANE','DOCK STREET']), head1=txt('NNEESSWW'),head2=txt(' E S W N'))
T.update(bgchars=bytes([68,69,69,70,71,71,77,80,80,80,80,80,80,80,80,80,80,80,80,80]),bgcolors=bytes([14,14,14,12,12,12,12]+[8]*13),wallcolors=bytes([8,10,15,14,15,12]),roadglyph=bytes([93,84,88,94,88,94,29,30]),roadcolor=bytes([15,9,15,15,9,15,15,11]),actorcolors=bytes([10,14,5,10,7,7]),sizebase=bytes([0,16,32]),maskoffset=blob([-20,-12,-4,4,12,20]),destlo=bytes([0,128,0,128]),desthi=bytes([0x50,0x50,0x51,0x51]),pairmask=bytes([3,12,48,192]),firstbit=bytes([1,4,16,64]),nextbit=bytes([2,8,32,128]))
T['bgcolors']=bytes([14,14,14,12,12,12,12]+[8]*13)
streetprops=[(89,53,4),(109,80,5),(103,96,4),(75,91,5),(48,109,4),(33,82,4),(41,27,4),(103,33,4),(82,69,4),(24,99,4)]
T['furnx']=bytes(x for x,y,k in streetprops);T['furny']=bytes(y for x,y,k in streetprops);T['furnkind']=bytes(k for x,y,k in streetprops)
T['furnlist']=bytes(i for y in range(4) for x in range(4) for i in sorted(range(len(streetprops)),key=lambda i:(streetprops[i][0]-x*32-16)**2+(streetprops[i][1]-y*32-16)**2)[:4])
T['groundrow']=bytes(max(0,min(20,7+(min(124,round(abs(z)*88/d))//4)*(1 if z>=0 else -1))) for z in range(-5,11) for d in T['fdist'])
T['meterfont']=bytes([0,0,0x7e,0x42,0x42,0x7e,0,0,0,0,0x7e,0x7e,0x7e,0x7e,0,0])
T['wallshade']=bytes([8,12,11,12,11,14])
def series(prefix,main,offsets):
    pointers[prefix+'lo']=(main,offsets,0);pointers[prefix+'hi']=(main,offsets,8)
pointers={}
series('fx','floorx',[i*16 for i in range(64)])
series('fy','floory',[i*16 for i in range(64)])
series('range','rangeaxis',[i*128 for i in range(16)])
series('along','along',[i*128 for i in range(16)])
series('fish','fisheye',[(min(i,39-i)//2)*128 for i in range(40)])
series('elev','elev',[i*128 for i in range(16)])
T['ypix']=T['ypix'][:10*128]
series('ypix','ypix',[i*128 for i in range(10)])
xorig=T['xproj']
xdists=list(range(32))+list(range(32,64,2))+list(range(64,96,4))
T['xproj']=b''.join(xorig[i*48:(i+1)*48] for i in xdists)
series('xp','xproj',[(i if i<32 else 32+(i-32)//2 if i<64 else 48+(i-64)//4)*48 for i in range(96)])
series('art','art',T.pop('artoffs'))
series('list','pointlist',T.pop('pointoffs'))
for key,(main,offs,shift) in pointers.items():T[key]=bytes(len(offs))
T['rowlo']=blob((0x4400+(i+2)*40) for i in range(20));T['rowhi']=blob((0x4400+(i+2)*40)>>8 for i in range(20))
D={}
def variables(names,addr):
    for k in names.split():D[k]=addr;addr+=1
    return addr
variables('px py yaw cyaw driving speed parkedx parkedy parkdir copx copyy copdir pfx pfy',0x300)
variables('ticks vframes rate timer joy pressed lastbutton frames spritepage',0x310)
variables('sx sy syaw sycam sdrive sspd sparkx sparky sparkdir scopx scopy scopdir sfx sfy stime',0x320)
variables('i_cell i_tmp i_off i_page i_dx i_dxh i_dy i_dyh i_frac i_new',0xe8)
variables('offx offy tmpcell camx camy camcell eye angle column rayang ax ay stepx stepy gapx gapy err errx erry raycell mat side rawdist depth ucoord tex top bot temp phase paint dx ptemp ltemp objx objy objz objd lateral objpx objpxhi objcol zdelta zone pointidx pointid acount slot enmask expmask xmask atype adir best actorid size doubled tmp offsetx',0x34)
variables('sinmask sinadd cosmask cosadd runleft rleval glyph0 glyph1 glyph2 glyph3 floorlim fxworld fyworld fidx floorz floorstyle fres deckrow deckcol floorflag camfloor copyneeded',0xb1)
for i,n in enumerate('sinptr cosptr cacheptr tabptr listptr destptr srcptr'.split()):D[n]=0x16+i*2
D.update(roofcut=0xca,basecut=0xcb,bandkey=0xcc,propindex=0xcd,curbrow=0xce,curbcut=0xcf,roadhead=0xd0,markrow=0xd1,linex=0xd2,liney=0xd3,endx=0xd4,endy=0xd5,linedx=0xd6,linedy=0xd7,linestepx=0xd8,linestepy=0xd9,lineerr=0xda,lineerr2=0xdb,lineglyph=0xdc,linedepth=0xdd,hudmode=0x31b);D['fpx']=0x26;D['fpy']=0x28;D['sptrval']=0x52c0;D['cacheart']=0x52d0;D['cachebank']=0x52d8;D['backflag']=0x31a;D['linechar']=0x80;D['linecolor']=0x94;D['maskbytes']=0xab;D['wallz']=0x5350
for i,n in enumerate('adepth aby abx abxh akind arot xpos ypos xpos2 scolor'.split()):D[n]=0x5300+i*4
src=(ROOT/'engine.asm').read_text().replace('@storecolumn','\n'.join(f'lda linechar+{j}\nsta ${0x4400+40*(j+2):04x},x\nlda linecolor+{j}\nsta ${0x5800+40*(j+2):04x},x' for j in range(20))).replace('@publish','\n'.join(f'lda ${0x5850+200*j:04x},x\nsta ${0xd850+200*j:04x},x' for j in range(4)))
bg=[]
for arr,base in [('bgchars',0x4400),('bgcolors',0x5800)]:
    for v in sorted(set(T[arr])):
        bg.append('lda #'+str(v))
        for j,z in enumerate(T[arr]):
            if v==z and (base!=0x4400 or j>=7):bg.append(f'sta ${base+40*(j+2):04x},x')
bg += [f'lda pano{j},y\nsta ${0x4400+40*(j+2):04x},x' for j in range(7)]
src=src.replace('@background','\n'.join(bg))
wallcode=[]
for j in range(20):
    wallcode.extend([f'wrow{j}: lda wallbands+{j*70},y','ora tex',f'sta ${0x4400+40*(j+2):04x},x','lda paint',f'sta ${0x5800+40*(j+2):04x},x'])
wallcode+=['wrow20: lda wallbands,y','rts','wlow: .byte '+','.join('<wrow'+str(i) for i in range(21)),'whigh: .byte '+','.join('>wrow'+str(i) for i in range(21))]
src=src.replace('@wallrows','\n'.join(wallcode))
import re
patches=[]
def mark(m):
    if m.group(1).startswith(('sta $47f8','sta $47f9')):return m.group(0)
    name='target'+str(len(patches));patches.append(name);return name+': '+m.group(1)
src=re.sub(r'(?m)^ *(sta \$4[4-7][0-9a-f]{2}(?:\+[0-9]+)?(?:,[xy])?) *$',mark,src)
src += '\nflipstores:\n'+'\n'.join(f'lda {p}+2\neor #4\nsta {p}+2' for p in patches)+'\nldx #19\nfliprow: lda rowhi,x\neor #4\nsta rowhi,x\ndex\nbpl fliprow\nrts\n'
# These HUD stores always target both VIC matrices, independent of the drawing page.
src += """
boothud:
 ldx #15
meterfontcopy:
 lda railfont,x
 sta $49d8,x
 lda glintfont,x
 sta $48e8,x
 lda meterfont,x
 sta $48d8,x
 dex
 bpl meterfontcopy
 ldx #31
minifontcopy:
 lda minifont,x
 sta $4908,x
 lda minifont+32,x
 sta $4948,x
 dex
 bpl minifontcopy
 ldx #39
hudstatic:
 lda header,x
 sta $4000,x
 sta $4400,x
 lda route,x
 sta $4028,x
 sta $4428,x
 lda bottomline,x
 sta $43c0,x
 sta $47c0,x
 lda #1
 cpx #13
 bcc headercolor
 lda #3
headercolor:
 sta $d800,x
 lda #3
 sta $d828,x
 lda #7
 sta $db70,x
 lda #1
 sta $db98,x
 lda #3
 sta $dbc0,x
 dex
 bpl hudstatic
 rts
modehud:
 ldx #39
 lda sdrive
 beq modefoot
modecar:
 lda dash,x
 sta $4370,x
 sta $4770,x
 lda drivehelp,x
 sta $4398,x
 sta $4798,x
 dex
 bpl modecar
 rts
modefoot:
 lda footdash,x
 sta $4370,x
 sta $4770,x
 lda foothelp,x
 sta $4398,x
 sta $4798,x
 dex
 bpl modefoot
 rts
"""
# Pack assets into CPU-visible RAM. VIC bank uses $4000/$4400 matrices, $4800 charset and two sprite banks.
regions=[[0x6000,0xd000],[0xe000,0xffe0],[0x2610,0x4000]]
loc={'glyphs':0x4a00,'props':0x5e00}
for k in sorted((k for k in T if k not in loc),key=lambda k:-len(T[k])):
    a=256 if k in ['rotprod','wallcache'] else 1
    for pair in regions:
        adr=(pair[0]+a-1)//a*a
        if adr+len(T[k])<=pair[1]:
            loc[k]=adr;pair[0]=adr+len(T[k]);break
    else:raise ValueError(('cannot place',k,len(T[k]),regions))
for key,(main,offs,shift) in pointers.items():T[key]=blob((loc[main]+x)>>shift for x in offs)
for k in T:
    src+=f'\n.org ${loc[k]:04x}\n{k}: .asset {k}\n'
mem,sy,end=assemble(src,T,D)
print('code end',hex(sy['present']),'end',hex(end),'unused',[(b-a) for a,b in regions])
# LZ stream is decoded backwards by a BASIC-compatible self-extractor.
def compress(raw):
    data=raw[::-1];hist=collections.defaultdict(lambda:collections.deque(maxlen=40))
    tokens=[];buf=bytearray()
    def flush():
        if buf:tokens.append(bytes([len(buf)])+bytes(buf));buf.clear()
    def insert(i):
        if i+2<len(data):hist[data[i:i+3]].append(i)
    i=0
    while i<len(data):
        best=0;where=0
        for pos in reversed(hist.get(data[i:i+3],())):
            n=0;limit=min(130,len(data)-i)
            while n<limit and data[pos+n]==data[i+n]:n+=1
            if n>best:best=n;where=i-pos
            if best==limit:break
        if best>=4:
            flush();tokens.append(bytes([128+best-3,where&255,where>>8]));span=best
        else:
            buf.append(data[i]);span=1
            if len(buf)==127:flush()
        for j in range(span):insert(i+j)
        i+=span
    flush()
    return (b''.join(tokens)+bytes([0]))[::-1]
packed=compress(bytes(mem[0x1000:end]))
loader=(ROOT/'loader.asm').read_text()
boot,bs,be=assemble(loader,{},dict(last=end-1,packedend=0x900+len(packed)-1))
assert be<=0x900 and len(packed)+0x900<0xa000
prg=b'\x01\x08'+bytes(boot[0x801:0x900])+packed
image=write_disk(prg);assert extract(image)==prg
(ROOT.parent/'output/game/night-shift-v2.d64').write_bytes(image)
(ROOT/'.build/extracted.prg').write_bytes(extract(image));(ROOT/'.build/symbols.json').write_text(json.dumps(sy))
(ROOT/'.build/image.bin').write_bytes(mem[0x1000:end])
print('D64',len(image),'PRG',len(prg),'end of packed data',hex(0x900+len(packed)))
