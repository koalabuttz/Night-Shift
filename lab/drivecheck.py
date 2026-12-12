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
        fields=[k for k in old[0] if k not in ('cycles','cached')]
        w=csv.DictWriter(f,fieldnames=fields+['sweep','coast','old_cache','new_cache'])
        w.writeheader()
        for a,b in zip(old,new):
            row={k:a[k] for k in fields}
            assert all(v==b[k] for k,v in row.items()),(a,b)
            w.writerow(dict(**row,sweep=a['cycles'],coast=b['cycles'],old_cache=a['cached'],new_cache=b['cached']))
    for key in ('both full','both cached','new hit','lost hit','total'):
        choice=[(a['cycles'],b['cycles']) for a,b in zip(old,new) if key=='total' or (('both full','new hit'),('lost hit','both cached'))[a['cached']][b['cached']]==key]
        if choice:
            a,b=zip(*choice)
            print(key,len(a),'mean',round(mean(a)),round(mean(b)),'max',max(a),max(b),'saved %',round(100*(1-mean(b)/mean(a)),2))
