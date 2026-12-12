"""Boot the packed game. Execute the actual archive code; intercept only
the KERNAL jump table, substituting a tiny in-memory sequential drive."""
from machine import Native
from population import *
from pathlib import Path
import hashlib
class Drive:
    def __init__(self):
        self.files={}
        self.locked=False
    def rom(self,b):
        m,c=b.m,b.cpu
        pc=c.pc
        def fail():
            c.p|=1
            m[0x90]=128
        c.p&=254
        if pc==0xffbd:
            ptr=c.x+c.y*256
            self.name=bytes(m[ptr:ptr+c.a]).decode('ascii')
        elif pc==0xffba:
            self.chan=c.a;assert c.x==8
        elif pc==0xffc0:
            self.i=0
            if self.chan==15:
                assert self.name.startswith('S0:')
                if not self.locked:self.files.pop(self.name[3:],None)
            else:
                assert self.name.startswith(('0:NSCITIZEN','0:NSCITY16K','0:NSJOYRIDE'))
                self.file=self.name[2:-4]
                if self.name.endswith(',S,W'):
                    if self.locked or self.file in self.files:fail()
                    else:self.files[self.file]=bytearray()
                elif self.name.endswith(',S,R'):
                    if self.file not in self.files:fail()
                else:raise ValueError(self.name)
        elif pc==0xffd2:self.files[self.file].append(c.a)
        elif pc==0xffcf:
            f=self.files[self.file]
            if self.i<len(f):
                c.a=f[self.i];self.i+=1
                if self.i==len(f):m[0x90]=64
            else:fail()
        else:assert pc in (0xff8a,0xff90,0xffc9,0xffc6,0xffcc,0xffc3),hex(pc)
        # KERNAL may change X and Y. The program must restore them.
        c.x=153;c.y=41
        c.pc=c.stPopWord()+1
    def key(self,b,key):
        m,c,s=b.m,b.cpu,b.s
        m[s['keylast']]=0;m.keys=key
        c.pc=s['controls'];c.stPushWord(0x6ff)
        for _ in range(1400000):
            if c.pc==0x700:break
            if c.pc>=0xff80:self.rom(b)
            else:c.step()
        else:raise RuntimeError(hex(c.pc))
        assert m[1]==0x35
        m.keys=0
        c.pc=s['mainloop']
        return b.read('diskStatus')
