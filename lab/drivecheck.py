"""Measure exactly the same snapshots, even when the faster code would finish sooner."""
from timing_irq import buttons
from machine import Native
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
from hashlib import sha256
import csv

def run(name):
    b=Native(name)
    m,s,c=b.m,b.s,b.cpu
    for key,val in dict(rate=50,seedL=0x58,seedH=0x93).items():
        m[s[key]]=val
    records=[]
    for tick,key in enumerate(buttons,1):
        m.joy=key^255
        for _ in range(2):
            c.irq()
            assert c.pc==s['irq']
            b.until(s['mainloop'])
        if tick%4:continue
        t=c.processorCycles
        c.step()
        b.until(s['checkscene'])
        b.until(s['actors'])
        b.until(s['mainloop'])
        dt=c.processorCycles-t
        records.append(dict(tick=tick,px=b.read('px'),py=b.read('py'),
                           yaw=b.read('yaw'),ride=b.read('ride'),cached=int(bool(b.read('fastpass'))),
                           sha256=sha256(b.framepic().convert('RGB').tobytes()).hexdigest(),cycles=dt))
    return records

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        old,new=pool.map(run,('play','joy'))
    assert len(old)==len(new)==len(buttons)//4
    with open('proof/fixed-drive.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=[k for k in old[0] if k!='cycles']+['footwork','sweep'])
        w.writeheader()
        for a,b in zip(old,new):
            row={k:v for k,v in a.items() if k!='cycles'}
            assert all(v==b[k] for k,v in row.items()),(a,b)
            w.writerow(dict(**row,footwork=a['cycles'],sweep=b['cycles']))
    for key in (0,1):
        a=[r['cycles'] for r in old if r['cached']==key]
        b=[r['cycles'] for r in new if r['cached']==key]
        if a:print('cached' if key else 'full',len(a),'mean',round(mean(a)),round(mean(b)),'max',max(a),max(b),'saved %',round(100*(1-mean(b)/mean(a)),2))
