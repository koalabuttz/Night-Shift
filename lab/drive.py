"""Run real programs with asynchronous IRQs under py65. Compare published player sprites."""
from machine import Native
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import csv,json,sys,numpy as np
from preview import display
OUT=Path('data')
def write(f,rows):
 with (OUT/f).open('w') as stream:
    w=csv.DictWriter(stream,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def drive(case):
 name,budget,route=case
 b=Native(name)
 m,s,c=b.m,b.s,b.cpu
 for k,v in dict(rate=50,seedL=0x58,seedH=0x93).items():m[s[k]]=v
 keys=[v for v,n in json.loads(Path('tour.json').read_text()) for _ in range(n)]
 if route in ('left','right','quick','brake','reverse','brief'):
    extra={'left':[5]*10,'right':[9]*10,'quick':[5,9]*5,'reverse':[21]*4+[25]*5,'brake':[25]*6,'brief':[5]}
    keys=keys[:100]+extra[route]+[1]*19
 if route=='stress':
    keys=keys[:100]+[21,25]*5+[1]*22+[25]*6+[1]*23+[21]*4+[25]*5+[1]*24
 tag=f'{name}-{budget}-{route}'
 start=last=c.processorCycles;due=start+budget;ints=0
 frames=[];tape=[];changes=[];pixels=[];times=[];step=c.step
 full=0;fig=None;lastpose=None
 loop,post,flip,scan,geo,road=[s[k] for k in 'mainloop postactors flipstores scaninput geometry roadpaint'.split()]
 armed=s.get('pulseRide',-1)+1
 def slot():
    if armed and m[armed]!=255:return m[s['pulseSlot']+1]
    base=0x4000+(m.io[24]>>4)*1024+1016
    for i in range(5):
        if m[base+i] in (128,132,136,140,144) and m[base+i+2]==m[base+i]+2:return i
    return 0
 def state():
    page=0x4000+(m.io[24]>>4)*1024
    base=int(page+1016)+slot()
    return tuple(m[base:base+4]),tuple(m.io[i] for i in range(2*slot(),2*slot()+8,2))
 def event(kind):
    nonlocal fig,lastpose
    h=slot();ptr,x=state()
    elapsed=c.processorCycles-start
    if kind=='irq' and fig is None:return
    if kind=='irq' and live():
        assert live() and 128<=ptr[0]<=144 and list(ptr)==list(range(ptr[0],ptr[0]+4))
        assert list(x)==[x[0]+24*i for i in range(4)]
        assert m[0x43f8+h:0x43fc+h]==m[0x47f8+h:0x47fc+h]
    if kind=='scene' or kind=='cache':
        fig=bytearray(m)
        fig[0xd000:0xe000]=m.io
    else:
        # Keep the most recent complete street while sampling IRQ updates.
        # Avoid interpreting partial VIC writes as a separate scene.
        for base in (0x43f8,0x47f8):fig[base:base+8]=m[base:base+8]
        fig[0xd000:0xd010]=m.io[:16]
        fig[0xd027:0xd02f]=m.io[39:47]
        if meter:
            page=0x4000+(m.io[24]>>4)*1024
            fig[page+2:page+9]=m[page+2:page+9]
            fig[0xd802:0xd809]=m.io[2050:2057]
    lastpose=ptr,x
    changes.append(dict(tick=ints//2,kind=kind,slot=h,cycles=elapsed,art=ptr[0],x=x[0],armed=int(live()),ride=b.read('ride'),speed=b.read('speed'),yaw=b.read('yaw'),camera=b.read('cyaw'),buttons=keys[max(0,ints//2-1)]))
    if budget==19700:
        b.m=fig;pic=np.asarray(display(b));b.m=m
        pixels.append(pic);times.append(elapsed)
 def clocks():
    page=0x4000+(m.io[24]>>4)*1024
    return (bytes(m[page+2:page+9]+m.io[2050:2057]),bytes(m.io[39:47]),bytes(m[0x43f8:0x4400]))
 def live():return bool(armed and m[armed]!=255 and m[armed]==b.read('ride'))
 offset=0;geocost=0;before=0
 while ints<2*len(keys):
    if c.processorCycles>=due and not c.p&4:
        key=keys[ints//2];m.joy=key^255
        pc=c.pc;begin=c.processorCycles
        old=state();layers=clocks()
        c.irq();assert c.pc==s['irq'];b.until(pc)
        ic=c.processorCycles-begin
        assert ic<budget
        offset+=ic;due+=budget;ints+=1
        if ints%2==0:
            assert b.read('ticks')+256*b.read('clockH')==ints//2
            change=int(live() and old!=state())
            after=clocks()
            meter,lamp=[int(layers[j]!=after[j]) for j in (0,1)]
            foot=sum(x!=y and (72<=x<=75 or 96<=x<=111 or 148<=x<=155)
                     for x,y in zip(layers[2],after[2]))
            if change or meter or lamp or foot:event('irq')
            tape.append(dict(tick=ints//2,key=key,begin=begin-start,end=c.processorCycles-start,cycles=ic,change=change,meter=meter,lamp=lamp,foot=foot,live=int(live()),art=state()[0][0],x=state()[1][0],**{k:b.read(k) for k in 'px py speed yaw cyaw ride driving slide arrests contact impact wanted'.split()}))
        else:assert old==state()
        continue
    pc=c.pc
    if pc==geo:before=c.processorCycles-offset
    if pc==road:geocost=c.processorCycles-offset-before
    if pc==flip:event('scene')
    if pc==scan and b.read('fastpass'):event('cache')
    if pc==post and armed:
        assert b.read('outcount')<=8
    step()
    if c.pc==loop:
        now=c.processorCycles
        frames.append(dict(tick=ints//2,stamp=b.read('stime')+256*b.read('dayTick'),cycles=now-last,irq=offset,geometry=geocost,cached=b.read('fastpass'),live=int(live()),frame=len(frames),count=b.read('outcount')))
        if live():
            ptr,xx=state()
            assert ptr[0] in (128,132,136,140,144),ptr
            assert b.read('sdrive') and b.read('sride')==b.read('ride') and b.read('finepage')!=0
            assert (m.io[21]>>slot())&15==15 and (m.io[29]>>slot())&15==0
            assert list(xx)==[xx[0]+24*i for i in range(4)]
        last=now;offset=geocost=0
 for key,rows in [('ticks',tape),('frames',frames),('events',changes)]:write(tag+'-'+key+'.csv',rows)
 if pixels:np.savez_compressed(OUT/(tag+'.npz'),times=times,rgb=pixels)
 leg=[f for f in frames if 31<=f['tick']<345]
 print(tag,len(leg),'views,',sum(f['live'] for f in leg),'live,',sum(r['change'] for r in tape),'independent changes',flush=True)
if __name__=='__main__':
 OUT.mkdir(exist_ok=True)
 cases=[(name,budget,route) for name in sys.argv[1:] or ['flow_wide_loom','tempo'] for budget,route in [(19700,'tour'),(17200,'tour'),(19700,'stress')]]
 with ProcessPoolExecutor(5) as pool:list(pool.map(drive,cases))
