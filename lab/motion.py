"""Matched renders. Compare Coast, Glide with profiles disabled, and Glide.

To switch off temporal profiles alone, replace the startup JSR at geometry
with a four-cycle BIT of the same width. This leaves all three branches
at their boot target (the original projection). No code or data moves.
"""
import csv
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from statistics import mean
from timing_irq import buttons
from machine import Native

# Cross streets, north/south and east/west, and both ramp approaches.
routes=[(92,38,0),(110,101,192),(32,96,128),(26,25,64),
        (32,36,0),(99,94,128),(96,27,192),(30,103,64)]

def boot(name):
    b=Native('play' if name=='coast' else 'joy')
    if name=='off':
        s=b.s
        assert b.m[s['geometry']]==0x20 and b.m[s['postface']]==0xa6
        b.m[s['geometry']]=0x2c
        for n in range(3):
            pc=s['glideroute'+str(n)]
            assert pc+2+b.m[pc+1]==s['glidecold']
    return b

def render(b,label,route,idx):
    m,s,c=b.m,b.s,b.cpu
    start=c.processorCycles
    c.step()
    b.until(s['checkscene'])
    while c.pc not in (s['geometry'],s['actors']):c.step()
    if c.pc==s['actors']:
        assert label=='taxi'
        label='idle'
    counts=Counter()
    t=c.processorCycles
    if label!='idle':
        end=s['roadpaint']
        hit=s.get('glidehit',-1)
        miss=s.get('glidewrite',-1)
        if hit<0:b.until(end)
        else:
            while c.pc!=end:
                if c.pc==hit:counts['hit']+=1
                if c.pc==miss:counts['fill']+=1
                c.step()
            assert m[s['postface']]==0xa6 and m[s['postface']+1]==s['column']
    geom=c.processorCycles-t
    b.until(s['mainloop'])
    dt=c.processorCycles-start
    assert bool(b.read('fastpass'))==(label=='idle')
    return dict(kind=label,route=route,index=idx,x=b.read('camx'),y=b.read('camy'),
                heading=b.read('angle'),eye=b.read('eye'),
                sha256=sha256(b.framepic().convert('RGB').tobytes()).hexdigest(),
                geometry=geom,cycles=dt,hits=counts['hit'],fills=counts['fill'])

def run(name):
    out=[]
    b=boot(name)
    for j,(x,y,h) in enumerate(routes):
        for i in range(22):
            px=x+3*i*((h==64)-(h==192))
            py=y+3*i*((h==0)-(h==128))
            assert not b.m[b.s['city']+py//8*16+px//8]
            for key,val in dict(px=px,py=py,cyaw=h,yaw=h,driving=1,ride=1,
                                ticks=4*i,clockH=0,speed=6,validscene=0).items():
                b.m[b.s[key]]=val
            out.append(render(b,'street',j,i))
    b=boot(name)
    m,s,c=b.m,b.s,b.cpu
    for key,val in dict(rate=50,seedL=0x58,seedH=0x93).items():m[s[key]]=val
    for tick,key in enumerate(buttons,1):
        m.joy=key^255
        for _ in range(2):
            c.irq()
            assert c.pc==s['irq']
            b.until(s['mainloop'])
        if tick%4:continue
        out.append(render(b,'taxi',0,tick))
    return out

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        coast,off,glide=pool.map(run,('coast','off','glide'))
    assert len(coast)==len(off)==len(glide)==282
    rows=[]
    for a,b,c in zip(coast,off,glide):
        row={k:v for k,v in a.items() if k not in ('cycles','geometry','hits','fills')}
        assert all(b[k]==v==c[k] for k,v in row.items()),(a,b,c)
        assert b['hits']==b['fills']==0
        for key,item in zip(('coast','off','glide'),[a,b,c]):
            row[key]=item['cycles']
            row[key+'_geometry']=item['geometry']
        rows.append(dict(**row,hits=c['hits'],fills=c['fills']))
    with open('proof/motion.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open('proof/fixed-drive.csv') as f:
        matched=list(csv.DictReader(f))
    assert len(matched)==106
    for row,orig in zip(rows[176:],matched):
        assert row['index']==int(orig['tick']) and row['sha256']==orig['sha256']
        assert all(row[key]==int(orig[key]) for key in ('coast','glide'))
    for group in ('street','taxi','idle','taxi cardinal','taxi turns'):
        sub=[r for r in rows if r['kind']==group or
             (r['kind']=='taxi' and group==('taxi turns' if r['heading']%64 else 'taxi cardinal'))]
        if not sub:continue
        print(group,len(sub),'hits',sum(r['hits'] for r in sub),'fills',sum(r['fills'] for r in sub))
        for suffix in ['','_geometry']:
            if suffix and group=='idle':continue
            a,b,c=[mean(r[k+suffix] for r in sub) for k in ('coast','off','glide')]
            print(suffix or 'loop','means',round(a),round(b),round(c),'reduction %',round(100*(1-c/a),3),
                  'profile benefit',round(b-c,2),'cycles',round(100*(1-c/b),3),'%')
        if group in ('street','taxi'):
            delta=[r['coast']-r['glide'] for r in sub]
            print('faster',sum(d>0 for d in delta),'of',len(sub),'min/max saved',min(delta),max(delta))
            assert sum(r['hits'] for r in sub)>0
