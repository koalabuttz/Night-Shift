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
                assert self.name.startswith(('0:NSCITIZEN','0:NSCITY16K'))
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
def fingerprint(b):
    m,s=b.m,b.s
    return bytes(m[0x300:0x30e])+bytes([b.read('ticks')])+bytes(m[s['seedL']:s['seedL']+12])+bytes(m[0xd000:0xe000])
def main():
    d=Drive()
    b=Native('fine')
    b.pose()
    assert d.key(b,8)==2
    assert b.read('greetsL')==0
    assert b.read('lastDist')<28
    d.key(b,1)
    assert b.read('greetsL')==1
    uid=b.read('pendingL')+256*b.read('pendingH')
    print(f'Wave via keyboard, resident {uid:04X}, memory bits set',int.from_bytes(b.m[0xd000:0xe000],"little").bit_count())
    assert int.from_bytes(b.m[0xd000:0xe000],"little").bit_count()==1
    v1=fingerprint(b)
    assert d.key(b,64)==5
    assert fingerprint(b)==v1
    print('First native save in bytes',len(d.files['NSCITIZENA']))
    Path('results/sample.seq').write_bytes(d.files['NSCITIZENA'])
    b.pose(39,68,64,0,300)
    b.m[b.s['seedL']]=239
    b.m[0xd000:0xe000]=bytes(range(256))*16
    v2=fingerprint(b)
    assert d.key(b,64)==5
    print('Pattern over every banked page in bytes',len(d.files['NSCITIZENB']))
    b=Native('fine')
    assert d.key(b,8)==5
    assert fingerprint(b)==v2
    print('Cold boot, newest record exact, fingerprint',hashlib.sha256(v2).hexdigest())
    d.locked=True
    assert d.key(b,64)==2 and fingerprint(b)==v2
    d.locked=False
    backup=bytes(d.files['NSCITIZENB'])
    d.files['NSCITIZENB'][32]^=4
    assert d.key(b,8)==5 and fingerprint(b)==v1
    d.files['NSCITIZENB']=backup[:-2]
    assert d.key(b,8)==5 and fingerprint(b)==v1
    print('Write protection, altered and truncated latest file tests passed. Older record recovered.')
    d.files['NSCITIZENB']=bytearray(backup)
    b.m[0xd000:0xe000]=b'\xff'*4096
    b.m[b.s['greetsL']]=0;b.m[b.s['greetsH']]=128
    full=fingerprint(b)
    assert d.key(b,64)==5
    assert len(d.files)==2
    b=Native('fine')
    assert d.key(b,8)==5 and fingerprint(b)==full
    print('All 32768 memory bits round-tripped across another cold boot.')
    print('Test uses a KERNAL interface double. IEC, drive ROM, electrical timing and physical media are untested.')
if __name__=='__main__':main()
