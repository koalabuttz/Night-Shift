"""Charge every geometry instruction to one address range, including helpers.
Compare each sum to the independent end-to-end stage timer in measure.py.
"""
import csv
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from machine import Native
from capacity import poses

ranges=[
 ('camera setup','geometry','fresh_ray'),
 ('visibility and DDA','fresh_ray','project_column'),
 ('distance and surface','project_column','windowcolumn'),
 ('windows','windowcolumn','projectface'),
 ('projection and slopes','projectface','postface'),
 ('signs and column loop','postface','drawcolumn'),
 ('panorama','drawcolumn','nosky'),
 ('wet street','nosky','noground'),
 ('wall setup','noground','skiprim'),
 ('base and pavement','skiprim','wrow0'),
 ('wall rows','wrow0','windowend'),
 ('window endpoints','windowend','objectview'),
 ('projection helpers','objectview','roadpaint'),
 ('roof edges','trimroof','headlight')]
def measure(name):
    b=Native(name)
    c,m,s=b.cpu,b.m,b.s
    regions=['other helpers']*65536
    pairs=list(ranges)
    if 'neonsign' in s:
        pairs[pairs.index(('base and pavement','skiprim','wrow0'))]=('base and pavement','skiprim','neonsign')
        pairs.append(('signs and column loop','neonsign','wrow0'))
        if 'glidearm' in s:pairs.append(('projection and slopes','glidearm','upperend'))
        if 'setquadrant' in s:pairs.append(('visibility and DDA','setquadrant','upperend'))
    for label,start,end in pairs:
        lo,hi=s[start],s[end]
        assert hi>lo and set(regions[lo:hi])=={'other helpers'}
        regions[lo:hi]=[label]*(hi-lo)
    if 'roofentry0' in s:
        regions[s['roofentry0']:s['checkscene']]=['roof edges']*(s['checkscene']-s['roofentry0'])
    rows=[]
    for n,(x,y,h,car,t) in enumerate(poses()):
        for k,v in dict(px=x,py=y,yaw=h,cyaw=h,driving=car,ride=0 if car else 255,
                        ticks=t&255,clockH=t>>8,parkedx=97,parkedy=34,validscene=0).items():
            m[s[k]]=v
        c.step()
        b.until(s['geometry'])
        counts=Counter()
        stop=s['roadpaint']
        while c.pc!=stop:
            group=regions[c.pc]
            t0=c.processorCycles
            c.step()
            counts[group]+=c.processorCycles-t0
        rows.append(counts)
        b.until(s['mainloop'])
    return rows

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        a,b=pool.map(measure,['play','joy'])
    with open('proof/poses.csv') as f:
        reference=list(csv.DictReader(f))
    assert len(a)==len(b)==128 and len(reference)==256
    for row,expected in zip(a+b,reference):
        assert sum(row.values())==int(expected['geometry'])
    with open('proof/columns.csv','w') as f:
        w=csv.writer(f)
        w.writerow(['region','lean','facet','cycles_saved'])
        for label in [t[0] for t in ranges]+['other helpers']:
            u,v=(sum(r[label] for r in rows)/len(rows) for rows in (a,b))
            w.writerow([label,round(u,2),round(v,2),round(u-v,2)])
