"""Replay the released Facet tape in py65, observing only. Check every main loop against the saved trace."""
from machine import Native
import numpy as np
from pathlib import Path
import csv, json
def raw(data):
    return np.frombuffer(bytes(data),np.uint8).copy()
def capture(case):
    late,budget=case
    prefix='' if budget==19700 else '17200-'
    buttons=[v for v,n in json.loads(Path('tour.json').read_text()) for _ in range(n)]
    with open('baseline.csv' if budget==19700 else 'baseline-17200.csv') as f: gold=list(csv.DictReader(f))
    b=Native('pulse' if late else 'joy')
    m,s,c=b.m,b.s,b.cpu
    site=s['carangle']-6
    assert m[site:site+4]==bytes([0xad])+s['yaw' if late else 'syaw'].to_bytes(2,'little')+bytes([0x4c])
    assert (s['yaw']>>8)==(s['syaw']>>8)
    m[s['rate']]=50
    m[s['seedL']]=0x58
    m[s['seedH']]=0x93
    due=c.processorCycles+budget
    last=start=c.processorCycles
    ticks=0
    step=c.step
    rows=[];sim=[];drawn=0
    def view(reg):return 0x4000+1024*(reg>>4)
    def codes(reg):
        addr=view(reg)
        return raw(m[addr:addr+1000])
    def font(reg):
        addr=0x4000+(reg&14)*1024
        return raw(m[addr:addr+2048]).reshape(256,8)
    def ink():return raw(m.io[0x800:0x800+1000])&15
    loop,flip,geom,paint,post,present,actors,camera=[s[k] for k in 'mainloop flipstores geometry roadpaint postactors present actors camera'.split()]
    player=s['noplayer'];body=s['carangle']
    offset=0
    while ticks<len(buttons)*2:
        if c.processorCycles>=due and not c.p&4:
            key=buttons[ticks//2]
            m.joy=255^key
            resume=c.pc;t=c.processorCycles
            c.irq();assert c.pc==s['irq']
            b.until(resume)
            ticks+=1;due+=budget
            offset+=c.processorCycles-t
            if ticks%2==0:
                tick=ticks//2
                assert b.read('ticks')+256*b.read('clockH')==tick
                sim.append(dict(tick=tick,key=key,time=t-start,end=c.processorCycles-start,**{k:b.read(k) for k in 'px py speed yaw cyaw driving ride slide'.split()}))
            continue
        pc=c.pc
        if pc==loop:
            row=dict(begin=c.processorCycles-start,rot=-1,body=-1,bodytick=-1,bodytime=-1,active=-1)
            offset=0; stages={}
            drawn=0
        elif pc==camera:
            row['stamp']=b.read('stime')+256*b.read('dayTick')
            row['snap']=c.processorCycles-start
        elif pc==geom:
            reg=b.read('backflag')
            row.update(back=codes(reg),front=codes(m.io[24]),prevfont=font(reg),prevink=ink(),prevpal=raw(m.io[33:36]),buffer=view(reg))
            stages['geo']=c.processorCycles-offset
        elif pc==paint:stages['road']=c.processorCycles-offset
        elif pc==actors:stages['actors']=c.processorCycles-offset
        elif pc==body:
            row.update(body=c.a,bodytick=ticks//2,bodytime=c.processorCycles-start,active=b.read('ride'))
        elif pc==player and b.read('sdrive') and b.read('acount'):
            row.update(rot=b.read('arot'))
            assert row['rot']==((row['body']-b.read('angle')+8)&255)//16
        elif pc==present:stages['present']=c.processorCycles-offset
        elif pc==post:stages['post']=c.processorCycles-offset
        elif pc==flip:
            drawn=c.processorCycles-start
            assert view(m.io[24])==row['buffer']
        step()
        if c.pc==loop:
            dt=c.processorCycles-last;last=c.processorCycles
            check={k:b.read(k) for k in 'px py speed yaw driving ride wanted impact slide arrests outcount visibleN'.split()}
            check.update(tick=ticks//2,cycles=dt,cached=int(bool(b.read('fastpass'))))
            if not late:
                match=gold[len(rows)]
                for k,v in check.items():assert v==int(match[k]),(k,v,match[k],len(rows))
            reg=m.io[24]
            if not drawn:
                assert check['cached']
                row.update(back=codes(reg^16),front=codes(reg),prevfont=font(reg),prevink=ink(),prevpal=raw(m.io[33:36]),buffer=view(reg))
            row.update(check,seq=len(rows),show=drawn or last-start,end=last-start,irq=offset,
                codes=codes(reg),font=font(reg),ink=ink(),pal=raw(m.io[33:36]),image=np.array(b.framepic()),**{k:b.read(k) for k in 'finepage camx camy angle eye sx sy syaw sycam sdrive sride'.split()})
            for i,j in [('geo','road'),('road','actors'),('actors','present'),('present','post')]:
                row[i]=stages[j]-stages[i] if drawn else -1
            rows.append(row)
    if not late:assert len(rows)==len(gold)
    tag=prefix+('late-' if late else '')
    out=Path('data');out.mkdir(exist_ok=True)
    np.savez_compressed(out/(tag+'drive.npz'),**{k:np.stack([r[k] for r in rows]) for k in rows[0]})
    with (out/(tag+'physics.csv')).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(sim[0]));w.writeheader();w.writerows(sim)
    print(tag or 'baseline',len(rows),'frame records,',len(sim),'physics steps.')
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as pool:list(pool.map(capture,[(late,budget) for budget in [19700,17200] for late in [False,True]]))
