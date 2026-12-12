"""Hold poses fixed, trigger all physics steps on the same tape between renders."""
from machine import Native
import csv,json,sys,hashlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
def replay(name):
 b=Native(name);m,s,c=b.m,b.s,b.cpu
 for k,v in dict(rate=50,seedL=0x58,seedH=0x93).items():m[s[k]]=v
 keys=[v for v,n in json.loads(Path('tour.json').read_text()) for _ in range(n)]
 tick=0;rows=[]
 for q in csv.DictReader(open('data/joy-19700-tour-frames.csv')):
    stamp=int(q['stamp'])
    while tick<stamp:
        m.joy=255^keys[tick]
        for j in range(2):
            c.irq();b.until(s['mainloop'])
        tick+=1
    points={};start=c.processorCycles;c.step()
    b.until(s['checkscene'])
    for _ in range(256):
        if c.pc in (s['actors'], s['renderall']):break
        c.step()
    else:raise RuntimeError('missing scene decision')
    phases=['geometry','roadpaint','actors','present','postactors'] if not b.read('fastpass') else ['actors','postactors']
    for k in phases:
        b.until(s[k]);points[k]=c.processorCycles
        if k=='present':count=b.read('rimdirty')
    if 'present' not in points:count=0
    b.until(s['mainloop']);duration=c.processorCycles-start
    pic=b.framepic()
    digest=lambda a:hashlib.sha256(a).hexdigest()[:16]
    body=digest(pic.tobytes())
    reg=m.io[21];m.io[21]=0;bg=digest(b.framepic().tobytes());m.io[21]=reg
    rows.append(dict(frame=q['frame'],tick=int(q['tick']),stamp=stamp,cycles=duration,cached=b.read('fastpass'),geo=points.get('roadpaint',0)-points.get('geometry',0),publish=points['postactors']-points.get('present',points['postactors']),dirty_roofs=count,bg=bg,whole=body,z=digest(m[s['wallz']:s['wallz']+40])))
 with open('data/'+name+'-fixed.csv','w')as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 leg=[r for r in rows if 31<=r['tick']<345]
 print(name,[(key,round(mean(r[key]for r in leg))) for key in ['geo','publish','cycles']],flush=True)
if __name__=='__main__':
 with ProcessPoolExecutor(4)as pool:list(pool.map(replay,sys.argv[1:]))
