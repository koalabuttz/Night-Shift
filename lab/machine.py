"""A py65 memory bus with separate hidden RAM, CIA key contacts and I/O."""
from bench import Build
from preview import display
class Bus(bytearray):
    def __init__(self):
        super().__init__(65536)
        self.io=bytearray(4096)
        self.io[0xc00:0xc02]=bytes([255,255])
        self.keys=0
        self.joy=255
    def __getitem__(self,k):
        if isinstance(k,int) and 0xd000<=k<0xe000 and super().__getitem__(1)&7 in (5,6,7):
            if k==0xdc00:return self.joy
            if k==0xdc01:
                scan=self.io[0xc02]^255
                return (self.keys if scan==254 else 16 if scan==127 and self.keys==1 else 0)^255
            return self.io[k-0xd000]
        return super().__getitem__(k)
    def __setitem__(self,k,v):
        if isinstance(k,int) and 0xd000<=k<0xe000 and super().__getitem__(1)&7 in (5,6,7):
            self.io[k-0xd000]=v
        else:super().__setitem__(k,v)
class Native(Build):
    def until(self,pc,limit=225000):
        if not isinstance(self.m,Bus) and not getattr(self,'flat',False):
            data=self.m
            self.m=self.cpu.memory=Bus()
            self.m[:]=data
        super().until(pc,limit)
    def framepic(self):
        m=self.m
        pixels=bytearray(m)
        pixels[0xd000:0xe000]=m.io
        self.m=pixels
        out=display(self)
        self.m=m
        return out
    def pose(self,x=97,y=34,h=0,car=1,t=0):
        for k,v in dict(px=x,py=y,yaw=h,cyaw=h,driving=car,ticks=t%256,clockH=(t>>8)%256).items():
            if k in self.s:self.m[self.s[k]]=v
        c=self.cpu
        a=c.processorCycles
        c.step();self.until(self.s['mainloop'])
        return c.processorCycles-a
    def call(self,fn):
        c=self.cpu
        c.pc=self.s[fn];c.stPushWord(0x6ff)
        a=c.processorCycles
        self.until(0x700,2000000)
        c.pc=self.s['mainloop']
        return c.processorCycles-a
    def at(self,k,i):return self.m[self.s[k]+i]
    def walkers(self):
        return [tuple(self.at(k,i) for k in ('whoL','whoH','homeID','addressL','addressH','gait','outfit')) for i in range(self.read('acount')) if self.at('akind',i)==3]
