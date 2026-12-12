"""Exercise the native interrupt, simulation and renderer together under py65.

We supply six IRQs per loop at matching program landmarks to keep snapshot
times identical across builds. These interrupts do not simulate VIC-II timing.
"""
import csv
from bench import ROOT, Build, digest

# Joystick bit values after inverting the port. Up, down, left, right, fire.
TAPE = [(2,0), (1,16), (3,0), (1,16), (10,1), (8,9), (8,5), (6,2),
        (3,0), (1,16), (6,5), (7,9), (5,2), (5,6), (4,10), (3,0),
        (1,16), (7,1), (5,8), (6,4), (4,9), (1,0)]
PORTS = [value for count,value in TAPE for _ in range(count)]
STAGES = ('snapshot','camera','geometry','havewallbay','roadpaint','actors')

def step(b, command):
    c,m,s = b.cpu,b.m,b.s
    m[0xdc00] = command ^ 0xff
    for stage in STAGES:
        b.until(s[stage])
        c.irq()
        assert c.pc == s['irq']
        b.until(s[stage])
    b.until(s['mainloop'])
    return (m[0x300:0x332]+m[0x4000:0x52c0]+m[0x5300:0x5350]+m[0x5380:0x53a0]+
            m[0x5400:0x5800+1000]+m[0xd000:0xd030]+m[0xd400:0xd419]+m[0xd800:0xd800+1000]+
            m[s['wallz']:s['wallz']+40])

def compare(rate):
    stock,compiler = Build('baseline'),Build('compiled')
    for b in (stock,compiler):
        b.m[b.s['rate']] = rate
    rows = []
    for i, command in enumerate(PORTS):
        r = step(stock, command)
        z = step(compiler, command)
        assert r == z, (rate,i,command,[(j,x,y) for j,(x,y) in enumerate(zip(r,z)) if x!=y][:10])
        state = {key:stock.read(key) for key in ('px','py','yaw','cyaw','speed','driving','ticks','copx','copyy')}
        rows.append(dict(rate=rate,index=i,buttons=command,**state,output_sha256=digest(r)))
    assert {r['driving'] for r in rows} == {0,1}
    print(rate,len(rows),'matched renders,',len(rows)*len(STAGES),'IRQs per build,',
          len({(r['px'],r['py']) for r in rows}),'distinct positions',flush=True)
    return rows

if __name__=='__main__':
    rows = compare(50)+compare(60)
    (ROOT/'results').mkdir(exist_ok=True)
    with (ROOT/'results'/'replay.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
