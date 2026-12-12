"""Matched full-loop CPU costs and observer events at six population densities."""
import csv,json
from statistics import mean
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from machine import Native
from population import *
def poses():
    for x,y,h,mode in [(97,34,0,1),(97,34,0,0),(100,50,0,0),(97,68,192,1),(100,68,128,0),(94,26,32,0),(101,97,192,1),(73,100,192,1),(65,100,192,0),(34,26,64,1),(34,46,0,0),(34,99,64,1),(32,72,192,0),(59,68,64,1),(25,26,64,0),(84,25,64,0)]:
        for j,dt in enumerate([0,311,1151,5083,16779,35685,49153,65516]):
            yield x,y,(h+[0,4,-8,0,64,-64,128,24][j])%256,mode,dt

def run(pop):
    b=Native('play' if pop==16384 else 'fine' if pop else 'north')
    m,s,c,r=b.m,b.s,b.cpu,b.read
    if pop:
        m[s['density']]=32768//pop-1
    rows=[]
    for j,(x,y,h,mode,t) in enumerate(poses()):
        for k,v in dict(px=x,py=y,yaw=h,cyaw=h,driving=mode,ticks=t%256,clockH=t>>8,parkedx=97,parkedy=34).items():
            if k in s:m[s[k]]=v
        a=c.processorCycles
        c.step();b.until(s['actors'])
        aa=c.processorCycles
        event=0;seen=walks=ns=0
        if pop:
            b.until(s['residents'])
            stop=c.WordAt(0x101+c.sp)+1
            a1=c.processorCycles
            b.until(stop)
            event=c.processorCycles-a1
            seen,walks=r('seenN'),r('walkN')
            assert seen<=48 and walks<=seen
        b.until(s['present'])
        a2=c.processorCycles
        b.until(s['mainloop'])
        if pop:
            group=b.walkers()
            ns=len(group)
            assert r('outcount')<=8 and ns==r('visibleN') and ns<=8,(pop,j,r('outcount'),ns,r('visibleN'),b.walkers())
            assert len(set(g[:2] for g in group))==ns
            for lo,hi,line,tx,ty,phase,color in group:
                exp=at(0x9358,t,lo+hi*256)
                assert (exp[0],*exp[-2:])==(line,tx,ty) and exp[3]>=2,(j,exp,group)
        rows.append(dict(population=pop,view=j,x=x,y=y,heading=h,drive=mode,tick=t,cycles=c.processorCycles-a,actors=a2-aa,query=event,slots=seen,walking=walks,shown=ns,sprites=r('outcount'),wall=bytes(m[s['wallz']:s['wallz']+40]).hex()))
    print('measured',pop,flush=True);return rows
if __name__=='__main__':
    groups=[0,1024,2048,4096,8192,16384,32768]
    with ProcessPoolExecutor(6) as pool:records=list(pool.map(run,groups))
    for each in zip(*records):assert len({r['wall'] for r in each})==1
    with open('results/trials.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0][0]))
        w.writeheader()
        for rows in records:w.writerows(rows)
    report=[]
    for pop,rows in zip(groups,records):
        vals=lambda k:[r[k] for r in rows]
        item=dict(N=pop,cycles=round(mean(vals('cycles'))),p95=sorted(vals('cycles'))[121],maxCycles=max(vals('cycles')))
        for metric in ['actors','query','slots','walking','shown','sprites']:
            item[metric]=round(mean(vals(metric)),2)
            item[metric+'Max']=max(vals(metric))
        item['maxCar']=max(r['shown'] for r in rows if r['drive'])
        item['maxFoot']=max(r['shown'] for r in rows if not r['drive'])
        item['blank']=sum(1 for r in rows if not r['shown'])
        item['emptyRatio']=item['blank']/len(rows)
        report.append(item)
        print(item)
    Path('results/capacity.json').write_text(json.dumps(report,indent=2))
