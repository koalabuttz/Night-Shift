"""Controlled CPU comparison for Night Shift v5, using py65 with injected poses."""
import sys, json, hashlib
from pathlib import Path
from py65.devices.mpu6502 import MPU
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'north/block'))
from disk import extract
def digest(data):
    return hashlib.sha256(data).hexdigest()
def cases():
    # Start with the known recessed storefront case, then try full turns
    # on the street, on foot, and from the elevated road.
    for label,x,y,angle,drive in [('shop',95,39,156,1),('intersection',34,23,0,1),
                                ('ramp',65,100,64,1),('on_foot',106,52,128,0)]:
        for i in range(64):
            yield label,x,y,(angle+4*i)%256,drive
    for i in range(64):
        yield 'reversals',97,34,((i%16)*4 + (128 if (i//4)%2 else 0))%256,1
    for i in range(64):
        yield 'drive',32+i,100,64,1
class Build:
    def __init__(self,name):
        self.s=s=json.loads((ROOT/name/'block/.build/symbols.json').read_text())
        self.m=m=bytearray(65536)
        self.disk=(ROOT/name/'output/game/night-shift-v5.d64').read_bytes()
        prg=extract(self.disk)
        self.length=len(prg)
        address=int.from_bytes(prg[:2],'little')
        m[address:address+len(prg)-2]=prg[2:]
        self.cpu=c=MPU(memory=m,pc=0x080d)
        self.until(s['mainloop'],2000000)
        m=self.m
        # Charge each part of geometry for every subroutine it calls. Include
        # column advance in hit testing so sharing pays its own dispatch cost.
        back=m.index(bytes([0x20,s["deck"]&255,s["deck"]>>8,0xe6,s["column"]]),s["geometry"],s["geomdone"])+3
        self.marks={s['nextcol']:1, s['havewallbay']:2, s['havewallbay']+3:3,
                    s['drawcolumn']:4, s['deck']:5, back:1}
        assert m[s['havewallbay']]==0x20
        self.states=('side','wallgap','mat','wallbay','rawdist','depth','rayang')
        self.addrs=[s[k] for k in self.states]
    def read(self,k):return self.m[self.s[k]]
    def until(self,pc,limit=225000):
        c=self.cpu
        for _ in range(limit):
            if c.pc==pc:return
            c.step()
        raise RuntimeError(f'no return to {pc:04x}, stopped at {c.pc:04x}')
    def frame(self,case,n):
        label,x,y,h,drive=case
        m,s,c=self.m,self.s,self.cpu
        assert not m[s['city']+16*(y//8)+x//8] and not(x>=116 and 40<=y<64)
        for k,v in dict(px=x,py=y,yaw=h,cyaw=h,driving=drive,parkedx=97,parkedy=34,
                   ticks=n%256,copyy=80+(n//3)%14,copx=92).items():m[s[k]]=v
        times=[c.processorCycles]
        self.until(s['snapshot'])
        self.until(s['camera'])
        times.append(c.processorCycles)
        self.until(s['geometry'])
        times.append(c.processorCycles)
        # Observe intermediate values after the hit, before any drawing.
        events=[]; projections=0; reuses=0
        end=s['roadpaint']; draw=s['havewallbay']
        no_reuse=s.get('fresh_ray',-1)
        costs=[0]*6; stage=0; entered=c.processorCycles; marks=self.marks
        for _ in range(200000):
            pc=c.pc
            if pc==end:break
            if pc in marks:
                costs[stage]+=c.processorCycles-entered
                stage=marks[pc];entered=c.processorCycles
            if pc==no_reuse:projections+=1
            if pc==draw:
                events.extend(m[a] for a in self.addrs)
            c.step()
        else: raise RuntimeError('geometry never finished')
        costs[stage]+=c.processorCycles-entered
        assert sum(costs)==c.processorCycles-times[-1]
        assert len(events)==40*len(self.addrs)
        if no_reuse!=-1:reuses=40-projections
        times.append(c.processorCycles)
        self.until(s['actors'])
        times.append(c.processorCycles)
        self.until(s['present'])
        times.append(c.processorCycles)
        self.until(s['mainloop'])
        times.append(c.processorCycles)
        t=[b-a for a,b in zip(times,times[1:])]
        # Compare actual data, not the instruction bytes or program counters.
        output={'rays':bytes(events), 'screens':bytes(m[0x4000:0x4800]),
          'colors':bytes(m[0xd800:0xd800+1000]),'staging':bytes(m[0x5800:0x5800+1000]),
          'depth':bytes(m[s['wallz']:s['wallz']+40]), 'vic_writes':bytes(m[0xd000:0xd030]),
          'sprite_data':bytes(m[0x5000:0x52c0]+m[0x5400:0x5800]),'state':bytes(m[0x300:0x332]),
          'actor_data': bytes(m[0x5300:0x5350]+m[0x5380:0x53a0])}
        return t+[sum(t)]+costs,output,reuses
