"""Compile walking routes and the inverse departure index for Night Shift."""
import json,random
from pathlib import Path
ROOT=Path(__file__).parent
# Each path follows a sidewalk. Walk in X first unless the third cell
# requests Y first. Endpoints represent doors on either side of the trip.
# A turn costs a single comparison at runtime.
paths=[
(90,34,90,78,0),(110,36,110,79,0),(110,38,78,30,1),(110,77,84,89,1),
(89,46,89,89,0),(109,65,109,25,0),(90,70,90,110,0),(110,81,86,94,1),
(38,30,38,72,0),(25,34,25,78,0),(38,53,38,94,0),(25,50,25,93,0),
(26,81,59,90,1),(38,73,67,89,1),(25,41,52,30,1),(38,49,62,30,1),
(12,30,55,30,0),(34,17,78,17,0),(57,30,96,30,0),(66,17,110,17,0),
(10,97,52,97,0),(38,110,80,110,0),(56,90,98,90,0),(68,110,109,110,0),
(12,9,30,30,1),(12,110,33,84,0),(91,9,118,30,1),(89,110,118,97,0),
(38,64,80,64,0),(51,70,90,70,0),(73,65,38,54,0),(52,67,90,60,0)]
def pathcoords(spec):
    x,y,a,b,vertical=spec
    out=[(x,y)]
    for isy in (vertical,1-vertical):
        while (y!=b if isy else x!=a):
            if isy:y+=1 if y<b else -1
            else:x+=1 if x<a else -1
            out.append((x,y))
    return out

def compile_world(T):
    routes=[pathcoords(spec) for spec in paths]
    assert len(routes)==32
    for i,r in enumerate(routes):
        assert len(r)<=49,(i,len(r))
        for x,y in r:
            assert T['city'][y//8*16+x//8]==0 and not (x>=116 and 40<=y<64),(i,x,y)
    # Prefer paths crossing the player's sector. All paths that enter the
    # sector have priority, then those nearest the center of the sector.
    ranks=[]
    for cell in range(64):
        a,b=cell%8*16,cell//8*16
        def key(i):
            return min((max(a-x,x-a-15,b-y,y-b-15,0), (2*x-2*a-15)**2+(2*y-2*b-15)**2,i) for x,y in routes[i])
        ranks.append(sorted(range(32),key=key)[:8])
    T['localindex']=bytes(j for row in ranks for j in row)
    # Original axes can be exchanged to share one evaluator for both shapes.
    arrays=[[] for _ in range(7)]
    for i,(x,y,a,b,vertical) in enumerate(paths):
        if vertical:x,y,a,b=y,x,b,a
        for row,value in zip(arrays,[x,y,abs(a-x),abs(a-x)+abs(b-y),int(a<x),int(b<y),vertical]):
            row.append(value)
    for name,row in zip('doorA doorB bend length negA negB turnaxis'.split(),arrays):
        T[name]=bytes(row)
    mix=list(range(256));random.Random(1977).shuffle(mix)
    T['mix']=bytes(mix)
    T['jackets']=bytes([3,7,10,13,4,14,5,2])
    (ROOT/'.build/city.json').write_text(json.dumps(dict(paths=paths,grid=list(T['city']),ranks=ranks,mix=mix,colors=list(T['jackets']))))
    print('Checked',sum(map(len,routes)),'walking samples,',len(set(sum(ranks,[]))),'routes in district lists')
def adapt(src,T,D,pointers):
    compile_world(T)
    # Save room by sharing the coupe across both vehicles, tinting the
    # patrol car separately. Every human and prop uses one narrow sprite.
    p=T['artlo']
    idx=pointers['artlo'][1]
    T['art']=T['art'][:idx[80]]
    for j,sf in enumerate(('lo','hi')):
        pointers['art'+sf]=('art',idx[:48],8*j)
        T['art'+sf]=bytes(48)
    for k in ('bgchars','bgcolors','wallcolors','props'):T.pop(k)
    # The tail of every lateral projection row saturates at 210.
    pool=bytearray(); rows=[]; limits=[]
    for j in range(56):
        r=T['xproj'][j*48:j*48+48]
        n=next((k for k,x in enumerate(r) if x==210),48)
        assert all(v==210 for v in r[n:])
        rows.append(len(pool));pool.extend(r[:n]);limits.append(n)
    T['xproj']=bytes(pool)
    starts=[j//48 for j in pointers['xplo'][1]]
    for j,sf in enumerate(('lo','hi')):pointers['xp'+sf]=('xproj',[rows[i] for i in starts],8*j)
    T['xlimit']=bytes(limits[i] for i in starts)
    src=src.replace(' lda (tabptr),y\n lsr\n cmp #80',' jsr npcscale\n lsr\n cmp #80').replace(' lda (tabptr),y\n sta ptemp\n ldx lateral',' jsr npcscale\n sta ptemp\n ldx lateral')
    assert src.count('jsr npcscale')==2
    src+=''' 
npcscale:
 tya
 cmp xlimit-1,x
 bcs pastlens
 lda (tabptr),y
 rts
pastlens:
 lda #210
 rts
'''
    for i,k in enumerate('adepth aby abx abxh akind arot'.split()):D[k]=0x400+i*10
    for i,k in enumerate('whoL whoH outfit gait homeID addressL addressH'.split()):D[k]=0x440+i*10
    for i,k in enumerate(('route routeleft direction age distancewalk slotL slotH identityL identityH '
        'appearance firststep secondstep whichpath timeA timeB localnum visitor rankID '
        'farthest rangeidx flagbit known savedX savedY hold traffic qindex').split()):D[k]=0x90+i
    for i,k in enumerate(('seedL seedH clockH dayL dayH waitsteps pauseL pauseH pendingL pendingH '
        'greetsL greetsH density districtN keylast statusbar statustime seenN walkN visibleN '
        'lastL lastH lastDist waiting keynow wanttalk greeting nearID lastRoute lastColor '
        'dayTick resumeKey newroute diskStatus pagekey reserve').split()):D[k]=0x490+i
    D['memoryptr']=0x10
    src=src.replace(' cli\nmainloop:', ' jsr cityinit\n cli\nmainloop:').replace(' jsr present\n jmp mainloop',' jsr present\n jsr controls\n jmp mainloop')
    src=src.replace('physics:\n inc ticks','physics:\n lda waitsteps\n beq freeclock\n dec waitsteps\nfreeclock:\n lda statustime\n beq nopulse\n dec statustime\n bne nopulse\n lda #0\n sta $d020\nnopulse:\n inc ticks\n bne daycontinues\n inc clockH\ndaycontinues:')
    src=src.replace(' sta stime\n cli',' sta stime\n lda clockH\n sta dayTick\n cli')
    # The eight output slots are shared. Reserve paired sprites for cars.
    i=src.index('noavatar:');j=src.index(' lda zone\n ; The point-list zone',i)
    src=src[:i]+'''noavatar:
 jsr residents
'''+src[j:]
    i=src.index(' lda finepage\n beq sortnext'); j=src.index('sortnext:',i)
    src=src[:i]+src[j:]
    i=src.index(' lda akind,x\n cmp #3\n bcc carorpair');j=src.index(' jsr emitsingle',i)
    src=src[:i]+''' lda akind,x
 cmp #2
 bcc carorpair
'''+src[j:]
    i=src.index('actorsource:'); j=src.index('artchosen:',i)
    src=src[:i]+'''actorsource:
 ldx actorid
 ldy size
 lda sizebase,y
 ora arot,x
'''+src[j:]
    src=src.replace(' cmp #3\n bne singleprop',' cmp #4\n bcs singleprop')
    src=src.replace('stepframe:\n sta singleid\n lda stime','stepframe:\n sta singleid\n lda akind,x\n cmp #3\n beq walkerframe\n lda stime')
    src=src.replace(' adc singleid\n jmp singleptr',' adc singleid\n jmp singleptr\nwalkerframe:\n lda gait,x\n and #1\n ora singleid\n jmp singleptr')
    src=src.replace(' lda akind,x\n tax\n lda actorcolors,x\n sta fcolor,y',''' lda akind,x
 cmp #3
 bne fixedpaint
 inc visibleN
 lda outfit,x
 jmp personpaint
fixedpaint:
 tax
 lda actorcolors,x
personpaint:
 sta fcolor,y''')
    src+= (ROOT/'residents.asm').read_text()
    for i,k in enumerate('action verL verH whichfile newest writing diskstack sumA sumB verifyA verifyB runzero savedcount filevalid'.split()):
        D[k]=0x4c0+i
    D.update(record=0x710,restoreplayer=0x748,restoretick=0x757)
    src='.org $0a00\n'+(ROOT/'archive.asm').read_text()+'\narchiveend:\n'+src
    for name,swap in [('@stage',False),('@unstage',True)]:
        lines=[]
        for j in range(16):
            a,b=0xd0+j,(0x40 if j<8 else 0x4c)+j
            if swap:a,b=b,a
            lines.extend([f"lda ${a:02x}00,x",f"sta ${b:02x}00,x"])
        src=src.replace(name,'\n'.join(lines))
    from book import page
    D.update(inquiry=0x4b8,activity=0x4b9)
    src=src.replace('archivecodeend:',(ROOT/'query.asm').read_text()+'\narchivecodeend:')
    src=src.replace('ledger: rts',page())
    src='.org $5e00\n'+(ROOT/'ledger.asm').read_text()+'\nbookend:\n'+src
    return src
