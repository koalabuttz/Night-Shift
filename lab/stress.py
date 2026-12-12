"""Short exploratory turn and countersteer replays from the same approach."""
from machine import Native
import csv, json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
def drive(arg):
    name,steering=arg
    btns=[v for v,n in json.loads(Path('tour.json').read_text()) for _ in range(n)][:100]+steering+[1]*21
    b=Native(name);m,s,c=b.m,b.s,b.cpu
    for k,v in dict(rate=50,seedL=0x58,seedH=0x93).items():m[s[k]]=v
    start=c.processorCycles;due=start+19700;irq=0;rows=[];values=[]
    player=s['noplayer'];flip=s['flipstores'];step=c.step
    while irq<2*len(btns):
        if c.processorCycles>=due and not c.p&4:
            m.joy=btns[irq//2]^255;resume=c.pc
            c.irq();b.until(resume)
            irq+=1;due+=19700
            if irq%2==0:values.append(tuple(b.read(k) for k in 'px py speed yaw cyaw driving ride slide'.split()))
            continue
        if c.pc==player and irq>=194:
            assert b.read('sride')==1 and b.read('acount')
            rot=(b.read('arot')+8)%16-8
        if c.pc==flip and irq>=200:
            rows.append(dict(build=name,tick=irq//2,time_ms=round((c.processorCycles-start-100*39400)/985,2),rotation=rot,art=b.read('finepage'),heading=b.read('yaw'),camera=b.read('angle')))
        step()
    return rows,values
if __name__=='__main__':
    tests={'right':[25]*6,'counter':[21]*4+[25]*5,'tap':[21,25]*5}
    report=[]
    with ProcessPoolExecutor(3) as pool:
        result=iter(pool.map(drive,[(n,t) for t in tests.values() for n in ['joy','pulse']]))
        for label in tests:
            (a,v),(b,w)=next(result),next(result)
            assert v==w
            for rows in [a,b]:
                print(label,rows[0]['build'],[(r['time_ms'],r['rotation'],r['art']) for r in rows])
                report.extend([dict(test=label,**r) for r in rows])
    with Path('data/stress.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(report[0]));w.writeheader();w.writerows(report)
