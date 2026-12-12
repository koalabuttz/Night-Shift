from machine import Native
from pathlib import Path
from preview import PALETTE
class World(Native):
    def __init__(self,seed=0x9358):
        super().__init__('joy')
        self.m[self.s['rate']]=50
        self.set(seedL=seed&255,seedH=seed>>8)
    def set(self,**kw):
        for k,v in kw.items():self.m[self.s[k]]=v&255
    def state(self,keys="ticks px py yaw cyaw speed ride contact wanted impact slide copx copyy"):
        return {k:self.read(k) for k in keys.split()}
    def cars(self):
        return [tuple(self.at(k,i) for k in ('fleetX','fleetY','fleetDir','autoLane','dents','stalled')) for i in range(7)]
    def tick(self,key=0):
        self.m.joy=key^255
        c=self.cpu;t=c.processorCycles
        for _ in range(2):
            c.irq()
            assert c.pc==self.s['irq'],hex(c.pc)
            self.until(self.s['mainloop'])
        return c.processorCycles-t
    def frame(self):
        c=self.cpu;t=c.processorCycles
        c.step();self.until(self.s['mainloop'])
        assert self.read('outcount')<=8
        return c.processorCycles-t
if __name__=='__main__':
    b=World()
    print(b.cars())
    for i in range(650):
        t=b.tick(1 if i<120 else 0)
        if i%40==0: print(i,b.state(),b.cars()[3],t)
