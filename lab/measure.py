"""Boot the actual disk program, exercise native IRQs and measure matched views."""
import csv,json
from statistics import mean
from pathlib import Path
from run import World
from machine import Native
from capacity import poses
from population import at
def bench(version):
 b=World() if version=='joy' else Native('play')
 out=[]
 for n,(x,y,h,car,t) in enumerate(poses()):
    for k,v in dict(px=x,py=y,yaw=h,cyaw=h,driving=car,ticks=t&255,clockH=t>>8,parkedx=97,parkedy=34,ride=0 if car else 255).items():
        if k in b.s:b.m[b.s[k]]=v
    if 'validscene' in b.s:b.m[b.s['validscene']]=0
    c=b.cpu;st=c.processorCycles;c.step()
    timing=[]
    for k in ('geometry','roadpaint','actors','present','mainloop'):
        b.until(b.s[k]);timing.append(c.processorCycles)
    assert b.read('outcount')<=8
    if version=='joy':
        assert b.read('seenN')==12
        for lo,hi,r,u,v,_,_ in b.walkers():
            p=at(0x9358,t,lo+256*hi)
            assert (p[0],*p[-2:])==(r,u,v),(n,p,r,u,v)
    data=dict(build=version,sample=n,x=x,y=y,angle=h,driving=car,tick=t,cycles=timing[-1]-st,geometry=timing[1]-timing[0],road=timing[2]-timing[1],actors=timing[3]-timing[2],publish=timing[4]-timing[3],sprites=b.read('outcount'),walkers=b.read('visibleN'),vehicles=sum(b.at('akind',i)<2 for i in range(b.read('acount'))),wall=bytes(b.m[b.s['wallz']:b.s['wallz']+40]).hex())
    out.append(data)
 return out
if __name__=='__main__':
 from concurrent.futures import ProcessPoolExecutor
 with ProcessPoolExecutor(2) as pool:a,b=pool.map(bench,['play','joy'])
 with open('proof/poses.csv','w') as f:
    w=csv.DictWriter(f,fieldnames=list(a[0]));w.writeheader();w.writerows(a+b)
 for i,j in zip(a,b):assert i['wall']==j['wall']
 for rows in [a,b]:
    print(rows[0]['build'],len(rows),'matched probes')
    for key in list(a[0])[7:-1]:
        v=sorted(r[key] for r in rows)
        print(key,round(mean(v),2),v[121],v[-1])
 print('40 depth bytes matched at every probe. CPU counts exclude IRQ and VIC stalls.')
