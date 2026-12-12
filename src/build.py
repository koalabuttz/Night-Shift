from pathlib import Path
from math import *
import json,collections
from art import make,blob
from precalc import extra
from visuals import install
from asm import assemble
from disk import write_disk,extract
ROOT=Path(__file__).resolve().parent
(ROOT/'.build').mkdir(exist_ok=True)
(ROOT.parent/'output/game').mkdir(parents=True,exist_ok=True)
T,g=make();extra(T,g);install(T)
T.pop("skypat")
# Only traversable map cells are used as visibility-cache origins.
free=[i for i,v in enumerate(T['city']) if not v]
assert len(free)<=128
T['openindex']=bytes(free.index(i) if i in free else 0 for i in range(256))
vis=T['wallcache']
T['wallcache']=b''.join(bytes(vis[256*j+i] for i in free).ljust(128,b'\0') for j in range(16))
T['walksign']=T.pop('walkhi')[64:128]
fish=T["fisheye"];T["fisheye"]=b"".join(fish[i*128:(i+1)*128] for i in range(0,20,2))
T.update(bgchars=bytes([64]*9+[80]*16),bgcolors=bytes([6]*5+[4]*4+[8]*16),wallcolors=bytes([8,10,15,14,15,12]),roadglyph=bytes([93,84,88,94,88,94,29,30]),roadcolor=bytes([15,9,15,15,9,15,15,11]),actorcolors=bytes([10,14,5,10,7,7]),sizebase=bytes([0,16,32]),maskoffset=blob([-20,-12,-4,4,12,20]),destlo=bytes([0,128,0,128]),desthi=bytes([0x50,0x50,0x51,0x51]),pairmask=bytes([3,12,48,192]),firstbit=bytes([1,4,16,64]),nextbit=bytes([2,8,32,128]))
T['bgcolors']=bytes([6]*5+[4]*4+[8]*16)
streetprops=[(89,53,4),(109,80,5),(103,96,4),(75,91,5),(48,109,4),(33,82,4),(41,27,4),(103,33,4),(82,69,4),(24,99,4)]
T['furnx']=bytes(x for x,y,k in streetprops);T['furny']=bytes(y for x,y,k in streetprops);T['furnkind']=bytes(k for x,y,k in streetprops)
T['furnlist']=bytes(i for y in range(4) for x in range(4) for i in sorted(range(len(streetprops)),key=lambda i:(streetprops[i][0]-x*32-16)**2+(streetprops[i][1]-y*32-16)**2)[:4])
T['groundrow']=bytes(max(0,min(25,9+(min(124,round(abs(z)*88/d))//4)*(1 if z>=0 else -1))) for z in range(-5,11) for d in T['fdist'])

T['bitval']=bytes(1<<n for n in range(8))
T['activebits']=bytes((1<<n)-1 for n in range(9))
# Foreground ink is the facade paint on coloured buildings. Window colours on
# the stone building still come from its per-room lighting table.
T['facadeink']=bytes([8,10,8,14,13,12,13,8,8])
T['facadebank']=bytes([0,11,0,11,11,11,11,0,0])
T['plinthbank']=bytes([0,4,0,4,4,4,4,8,8])
T['revealchars']=bytes([80])*16
T['flatpaint']=b''.join(bytes([ink])*16 for ink in T['facadeink'])
from night import install_art
install_art(T)
def series(prefix,main,offsets):
    pointers[prefix+'lo']=(main,offsets,0);pointers[prefix+'hi']=(main,offsets,8)
pointers={}




series('pg','paneglyphs',[j*16 for j in range(22)])
series('pc','panecolors',T.pop('pcoffsets'))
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

for key,(main,offs,shift) in pointers.items():T[key]=bytes(len(offs))
T['rowlo']=blob((0x4400+i*40) for i in range(25));T['rowhi']=blob((0x4400+i*40)>>8 for i in range(25))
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
D.update(glyphptr=0x0c,paintptr=0x0e,wallgap=0x347,cellid=0x348,priorplane=0x349,priorbay=0x34a,priormat=0x34b,prioraxis=0x34c,wallplane=0x34d,wallbay=0x34e,winleft=0x34f,winright=0x350,glassstyle=0x351,leftpoint=0x352,rightpoint=0x353,colleft=0x354,xtmp=0x355,jambdepth=0x356,mullion=0x357,openingbank=0x358)
D.update(roofcut=0xca,basecut=0xcb,bandkey=0xcc,propindex=0xcd,curbrow=0xce,curbcut=0xcf,roadhead=0xd0,markrow=0xd1,linex=0xd2,liney=0xd3,endx=0xd4,endy=0xd5,linedx=0xd6,linedy=0xd7,linestepx=0xd8,linestepy=0xd9,lineerr=0xda,lineerr2=0xdb,lineglyph=0xdc,linedepth=0xdd,finepage=0x32f,finepart=0x330,spritecap=0x331,widex=0x332,expmaskx=0x333,prevcurb=0x334,prevside=0x335,prevdepth=0x336,curbindex=0x337,curbvalue=0x338,packedactors=0x339,outcount=0x33a,finalhigh=0x33b,finalwide=0x33c,finaltall=0x33d,oldbit=0x33e,singleid=0x33f,fxpos=0x5380,fypos=0x5388,fptr=0x5390,fcolor=0x5398,lastdeck=0x340,deckcount=0x341,stripidx=0x342,striplimit=0x343,nxsteps=0x26+6,nysteps=0x26+7,striptop=0x53a0,stripend=0x53a8,stripdepth=0x53b0,stripglyph=0x53b8);D['fpx']=0x26;D['fpy']=0x28;D['sptrval']=0x52c0;D['cacheart']=0x52d0;D['cachebank']=0x52d8;D['backflag']=0x31a;D['linechar']=0x80;D['linecolor']=0x94;D['maskbytes']=0xab;D['wallz']=0x5350
for i,n in enumerate('adepth aby abx abxh akind arot xpos ypos xpos2 scolor'.split()):D[n]=0x5300+i*4
src=(ROOT/'engine.asm').read_text().replace('@storecolumn','\n'.join(f'lda linechar+{j}\nsta ${0x4400+40*j:04x},x\nlda linecolor+{j}\nsta ${0x5800+40*j:04x},x' for j in range(25))).replace('@publish','\n'.join(f'lda ${0x5800+250*j:04x},x\nsta ${0xd800+250*j:04x},x' for j in range(4)))
wallcode=[]
for j in range(25):
    wallcode.extend([f'wrow{j}: lda wallbands+{j*84},y','tay','lda (glyphptr),y',f'sta ${0x4400+40*j:04x},x','lda (paintptr),y',f'sta ${0x5800+40*j:04x},x','ldy bandkey'])
wallcode+=['wrow25: lda wallbands,y','rts','wlow: .byte '+','.join('<wrow'+str(i) for i in range(26)),'whigh: .byte '+','.join('>wrow'+str(i) for i in range(26))]
src=src.replace('@wallrows','\n'.join(wallcode))
D.update(wetphase=0xde,laneshine=0xdf,signpos=0xe0,signcount=0xe1,signbase=0xe2)
import streetc,roads
import weave
# Keep the same visibility proof as the reference. Preserve the required
# marks per sector before the old size-limited merging step discards them.
groups=roads.ordered_sets(T)
src=roads.emit(T,D,src,groups=groups)
world=weave.world(T,roads,groups)
del groups
T.pop('pointlist')
T.pop('pointoffs')
src=streetc.visibility(T,D,src)
from quay import emit as span
src=span(T,D,src)
src=streetc.compositor(T,D,src)
src=streetc.profiles(T,D,src)
src=streetc.cameras(T,D,src)
src=streetc.publish(src)
src=streetc.walk(T,D,src)
import prism
src=prism.compress(T,D,pointers,src)
src=prism.perspective(T,D,pointers,src)
import light
src=light.cast(src,T,D)
import stripe
src=stripe.emit(src,D)
from quay import finish
src=finish(src)
import ground
src=ground.emit(src,T,D,pointers)
src=streetc.flip(src)
T['reuse_mask']=bytes(40)
from citizens import adapt
src=adapt(src,T,D,pointers)
import ride
src=ride.drive(src,T,D,pointers)
import footwork
src=footwork.apply(src,T,D,pointers)
import sweep
src=sweep.apply(src,T,D,pointers)
import coast
src=coast.apply(src,T,D,pointers)
import glide
src=glide.apply(src,T,D,pointers)

import facet
streets=json.loads((ROOT/'selected.json').read_text())
def link(proposal=None,output=None):
    return assemble_game(T.copy(),D.copy(),pointers.copy(),src,proposal,output)

def assemble_game(T,D,pointers,src,proposal,output):
    stats={}
    src,_=weave.lower(src,T,D,pointers,world,streets)
    if proposal is not None:
        src=facet.apply(src,T,D,pointers,proposal)

    import pulse25
    src=pulse25.inject(src,T,D)
    import shared
    src=shared.apply(src,T,'flow_wide_loom')
    import tempo
    src=tempo.apply(src,T,D)
    src=tempo.lights(src,T)
    # Zero height projects to zero at every depth. Reuse the existing
    # immutable zero-angle product row, even when the linker moves it.
    assert T['ypix'][:128] == T['rotprod'][:128] == bytes(128)
    T['ypix']=T['ypix'][128:]
    _,trial,_=assemble(src,{},dict(D,**{k:0x8000 for k in T}))
    code_end=trial['mainend']
    print('Simulation end',hex(trial['driveend']))
    assert trial['driveend']<=0xdc00
    print('Ledger end',hex(trial['bookend']))
    print("native code ends",hex(code_end))
    print('Archive end',hex(trial['archiveend']))
    if not (trial['bookend']<=0x6000 and code_end<0x4000 and trial['archiveend']<=0x1000):
        raise weave.Reject('code',code_end)
    # Pack assets into CPU-visible RAM. VIC bank uses $4000/$4400 matrices, $4800 charset and two sprite banks.
    regions=[[0x6800,0xd000],[trial["upperend"],0xffe0],[code_end,0x4000],[trial['archiveend'],0x1000],[trial["bookend"],0x6000]]
    loc={'courier':0x5200,'smallpeds':0x6500,'smallprops':0x6700,'closepeds':0x5800,'glyphs':0x4800,'nearcars':0x6000}
    # Put hot, page-sized tables first. A 6510 indexed read that crosses
    # a page costs an extra cycle. Leave each alignment gap available to
    # smaller assets instead of giving it up permanently.
    def alignment(k):
        if k=='gapmul' and proposal and proposal['beam']!='legacy' and proposal['phase']=='quadrant':return 256
        if k in ('graphX','graphY','pageDispatch','rotprod','wallcache','city','absXX','absYY','gainclass','panecolors',
                 'pow2','groundrise','joints','basis','minscale','mix','stripeimage'):
            return 256
        if k in ('panos','fisheye','ypix','loggap','xlimit') or k.startswith('skycolor'):
            return 128
        if k in ('paneglyphs','rimStroke','wallbands'):return 16
        return 1
    assets=sorted((k for k in T if k not in loc),key=lambda k:(-alignment(k),-len(T[k])))
    for k in assets:
        a=alignment(k)
        for pair in regions:
            adr=(pair[0]+a-1)//a*a
            if adr+len(T[k])<=pair[1]:
                if pair[0]<adr:regions.append([pair[0],adr])
                loc[k]=adr;pair[0]=adr+len(T[k]);break
        else:raise weave.Reject('placement',k)
    for key,(main,offs,shift) in pointers.items():T[key]=blob((loc[main]+x)>>shift for x in offs)
    for label,shift in [('ypixlo',0),('ypixhi',8)]:
        addr=[loc['rotprod']]+[loc['ypix']+i*128 for i in range(9)]
        T[label]=blob(x>>shift for x in addr)
    for k in T:
        src+=f'\n.org ${loc[k]:04x}\n{k}: .asset {k}\n'
    # Pack reuse flags after precalc has finished with the raw direction table.
    # The renderer steps by one or two angle units between adjacent columns.
    def wall_query(a):
        return (a//16, T['absXX'][a], T['absYY'][a])
    lens = T['rayoff']
    deltas = [(b-a)%256 for a,b in zip(lens, lens[1:])]
    assert len(lens)==40 and set(deltas)<={1,2} and max(T['absXX'])<16
    def flagged(a):
        v=T['absXX'][a]
        for step,mask in [(1,128),(2,64)]:
            if wall_query(a) == wall_query((a-step)%256):
                v |= mask
        return v
    T['absXX'] = bytes(flagged(a) for a in range(256))
    T['reuse_mask']=bytes([0]+[128 if d==1 else 64 for d in deltas])
    if output: (output/'.build/compiled.asm').write_text(src)
    mem,sy,end=assemble(src,T,D)
    sweep.validate(sy,T)
    assert sy["stripeimage"] % 256 == 0
    coast.validate(sy,T,mem)
    if 'glidehit' in sy:glide.validate(sy,mem)
    print('Image end',hex(end),'unused by region',[(b-a) for a,b in regions])
    layout = {
        'code': {'address': 0x1000, 'bytes': code_end-0x1000},
        'upper_code': {'address':sy['uppercode'],'bytes':sy['upperend']-sy['uppercode']},
        'assets': {k: {'address': loc[k], 'bytes': len(T[k])} for k in sorted(T, key=loc.get)},
        'unused_in_packing_regions': [{'address': a, 'bytes': b-a} for a,b in regions if a<b],
    }
    if output: (output/'.build/layout.json').write_text(json.dumps(layout,indent=2))
    # LZ stream is decoded backwards by a BASIC-compatible self-extractor.
    from pack import compress
    packed=compress(bytes(mem[0x0a00:end]))
    print("Packed length",len(packed))
    loader=(ROOT/'loader.asm').read_text()
    boot,bs,be=assemble(loader,{},dict(last=end-1,packedend=0x900+len(packed)-1))
    assert be<=0x900
    if len(packed)+0x900>=0xa000: raise weave.Reject('packed',len(packed)+257)
    prg=b'\x01\x08'+bytes(boot[0x801:0x900])+packed
    if not output:return prg,sy,layout,stats
    ROOT_OUT=output
    image=write_disk(prg);assert extract(image)==prg
    (ROOT_OUT.parent/'output/game/night-shift-v5.d64').write_bytes(image)
    (ROOT_OUT/'.build/extracted.prg').write_bytes(extract(image));(ROOT_OUT/'.build/symbols.json').write_text(json.dumps(sy))
    (ROOT_OUT/'.build/image.bin').write_bytes(mem[0x1000:end])
    print('D64',len(image),'PRG',len(prg),'end of packed data',hex(0x900+len(packed)))

    return prg,sy,layout,stats

if __name__=='__main__':
    plan=ROOT/'facet.json'
    link(json.loads(plan.read_text()) if plan.is_file() else None,ROOT)
