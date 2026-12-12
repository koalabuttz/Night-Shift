"""Compile Joyride into the existing renderer. I/O hidden for the physics call."""
from pathlib import Path
ROOT=Path(__file__).parent
def code(name):return (ROOT/(name+'.asm')).read_text()
def cut(src,start,end,body):
    a=src.index(start);b=src.index(end,a+len(start))
    return src[:a]+body+'\n'+src[b:]
def drive(src,T,D,pointers):
    for n,j in enumerate('fleetX fleetY fleetDir autoLane dents stalled'.split()):
        D[j]=0x360+7*n
    for n,j in enumerate(('ride access slide course steeringrate accel wanted escape impact alarm stall '
                          'contact arrests proximity grace').split()):
        D[j]=0x38a+n
    D['broken']=0x399
    for n,j in enumerate('candidate closest nextX nextY turning caridx oldpx oldpy steeramt topspeed myavenue youravenue targetX targetY theirroad'.split()):
        D[j]=0x3a3+n
    for k in ['fleetX','fleetY','fleetDir','autoLane','ride','dents','broken','wanted','impact','slide','stall','contact','escape','alarm']:
        D['s'+k]=D[k]+0x50
    for n,j in enumerate('drawcar trafficlimit savedtype shadecar passgate huddial pushed'.split()):D[j]=0x4d0+n
    # Reserve 1K under the I/O page for the 8192-bit memory. A route-slot
    # permutation is reversible. Each retained slot is divisible by four.
    src=src.replace(' lda #1\n sta density',' lda #3\n sta density\n dec $01\n jsr initfleet\n inc $01')
    src=cut(src,'recalled:\n',' ldy #0\n php\n sei\n dec $01','''recalled:
 lda whichpath
 lsr
 lsr
 lsr
 lsr
 tax
 lda bitval,x
 sta flagbit
 lda whichpath
 lsr
 lsr
 and #3
 ora #$dc
 sta memoryptr+1
 lda whichpath
 ror
 ror
 ror
 and #$c0
 sta memoryptr
 lda slotL
 lsr
 lsr
 ora memoryptr
 sta memoryptr''')
    src=src.replace(' sta identityH\n jsr recalled\n bne familiar',' sta identityH\n jsr identify\n jsr recalled\n bne familiar')
    # Extend the save header by the mutable fleet record. Roll back untouched
    # slots on a failed check. The compiled world is never read from disk saves.
    D.update(record=0x700,restoreplayer=0x780,restoretick=0x790)
    src=src.replace('cpx #33\n bcc streamhead','cpx #100\n bcc streamhead')
    src=src.replace(' bpl saveseed',''' bpl saveseed
 ldx #66
savefleet:
 lda $0660,x
 sta record+33,x
 dex
 bpl savefleet''')
    src=src.replace(' bpl getseed',''' bpl getseed
 ldx #66
loadfleet:
 lda record+33,x
 sta $0660,x
 dex
 bpl loadfleet''')
    src=cut(src,' cmp #$48\n bne copymore',' bcc pagecopy',' sta diskto+2\n cmp #$44')
    src=src.replace('78,83,67,2','78,83,74,3').replace('48,58,78,83,67,73,84,89,49,54,75','48,58,78,83,74,79,89,82,73,68,69')
    src=src.replace(' sta $d404\n lda #11',' sta $d404\n sta $d40b\n sta $d412\n lda #11')
    # Reuse the fixed-point integrator and exit checks.
    m=src[src.index('motion:\n'):src.index('simtraffic:\n')].replace(' lda yaw',' lda course')
    m=m.replace(' bne simtraffic',' bne blocked').replace(' sta pfy',' sta pfy\n jmp simtraffic')
    m=m.replace(' bne tryymove',' beq freeX\n lda i_dx\n beq tryymove\n jmp blocked\nfreeX:')
    leave=src[src.index(' lda px\n sta parkedx'):src.index('reenter:\n')]
    from trim import trim
    D['painted']=0x3f4
    D['screened']=0x3f5
    sim=code('drive').replace('@trim',trim()).replace('@motion',m).replace('@exit',leave)
    src=cut(src,'daycontinues:\n','snapshot:\n','daycontinues:\n'+code('motor'))
    src=src.replace(' sta dayTick\n cli',''' sta dayTick
 ldx #66
snapfleet:
 lda fleetX,x
 sta sfleetX,x
 dex
 bpl snapfleet
 cli''')
    src=src.replace('mainend:', 'mainend:\n'+sim)
    src=render(src,T,D,pointers)
    return src
def render(src,T,D,pointers):
    src=src.replace(' beq carpark',' beq noplayer',1)
    src=cut(src,'carpark:\n',' lda #0\n sta finepage',"""carangle:
 sta adir
 ldx sride
 lda carink,x
 sta outfit
 jsr offer
noplayer:""")
    src=src.replace(' lda scopdir\n sta adir\n jsr offer',''' lda scopdir
 sta adir
 ldx acount
 lda #14
 sta outfit,x
 lda swanted
 beq cruiselight
 lda stime
 and #4
 beq cruiselight
 lda #2
 sta outfit,x
cruiselight:
 jsr offer''')
    src=src.replace('noavatar:\n jsr residents',code('street'))
    src=src.replace(' ldx furnlist,y',' ldx furnlist,y\n lda sbroken,x\n bne ignoreprop')
    src=src.replace(' inc propindex','ignoreprop:\n inc propindex')
    src=src.replace(' lda akind,x\n tay\n lda actorcolors,y\n ldy slot',' lda outfit,x\n ldy slot')
    src=src.replace(' ldy akind,x\n cmp cacheart,y',' ldy slot\n cmp cacheart,y')
    src=src.replace('usecachedpose:\n ldx actorid\n ldy akind,x','usecachedpose:\n ldx actorid\n ldy slot')
    src=src.replace(' jsr actors\n jsr present',' jsr actors\n jsr dashboard\n jsr present')
    src=src.replace('offerwalker:\n','offerwalker:\n jsr dodge\n')
    src=src.replace(' sta visibleN',' sta visibleN\n sta passgate',1)
    src=src.replace(' ldx visitor\n lda objd',' ldx visitor\n cpx acount\n bcs visitorend\n lda objd')
    src=src.replace('mainend:',code('dashboard')+code('dodge')+'mainend:')
    for label,value in zip('dashwheel dashrev dashempty dashstar dashcrack'.split(),T.pop('hudcells')):D[label]=value
    return src
