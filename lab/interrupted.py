"""Exercise live IRQ interleaving and time rollover inside rendering loops.
The injected intervals are synthetic CPU instruction budgets, not raster timings."""
from machine import Native
from population import at
from drive import route
from concurrent.futures import ProcessPoolExecutor
def test(args):
    profile,rate,interval=args
    b=Native(profile);c,s,m=b.cpu,b.s,b.m
    t0=65494
    m[s['ticks']]=t0%256;m[s['clockH']]=t0>>8
    m[s['rate']]=rate
    tape=route()
    due=c.processorCycles+interval
    irq=frames=walkers=0
    while irq<rate*3:
        if c.processorCycles>=due and not c.p&4:
            m.joy=255^tape[irq*25//rate]
            c.irq();assert c.pc==s['irq']
            due+=interval;irq+=1
        c.step()
        if c.pc==s['mainloop']:
            frames+=1
            assert b.read('outcount')<=8
            tick=b.read('stime')+256*b.read('dayTick')
            for lo,hi,r,x,y,phase,coat in b.walkers():
                p=at(0x9358,tick,lo+256*hi)
                assert p[0]==r and p[3]>=2 and p[-2:]==(x,y),(args,tick,p,r,x,y)
                walkers+=1
    b.until(s['mainloop'])
    assert b.read('clockH')*256+b.read('ticks')==(t0+75)%65536
    return (profile,rate,interval,irq,frames,walkers)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        for result in pool.map(test,[(p,h,v) for p in ['play','fine'] for h,v in [(50,19000),(60,16000)]]):
            print('Build, rate, synthetic cycle interval, IRQs, completed views before last IRQ, verified pedestrians',*result)
