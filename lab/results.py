"""Check the run before summarizing either time or writes."""
import csv, json
from pathlib import Path
from statistics import mean
def read(tag):
 with open('data/'+tag+'.csv')as f:
    return [{k:int(v)if k not in ('kind','bg','whole','z','route')else v for k,v in r.items()}for r in csv.DictReader(f)]
def signature(row):return tuple(row[k] for k in ('key','px','py','speed','yaw','cyaw','ride','driving','slide','arrests','contact','impact','wanted'))
def leg(rows):return [r for r in rows if 31<=r['tick']<345]
out={}
for budget in (19700,17200):
    base=read(f'joy-{budget}-tour-ticks')
    results={}
    for name in ('joy','pulse','flow_wide_loom'):
        tag=f'{name}-{budget}-tour-'
        ts=read(tag+'ticks');events=read(tag+'events');frames=leg(read(tag+'frames'))
        assert len(ts)==len(base)==424 and all(signature(a)==signature(b)for a,b in zip(ts,base))
        assert not any(r['cached'] for r in frames)
        turns=[r for i,r in enumerate(ts)if r['key']==21 and ts[i-1]['key']!=21]
        lat=[]
        for t in turns:
            first=next(e for e in events if e['cycles']>=t['begin'] and e['art'] in (144,140))
            assert first['kind']==('irq' if name=='flow_wide_loom' else 'scene')
            lat.append((first['cycles']-t['begin'])*20/budget)
        assert len(lat)==4
        results[name]={'turn_ms':[round(t,3)for t in lat],'mean_ms':round(mean(lat),3),'views':len(frames),'hz':round(len(frames)/12.56,3),'steps':len(leg(ts)),'live_steps':sum(r['live']for r in leg(ts)),'irq_changes':sum(r['change']for r in leg(ts)),'worst_frame':max(r['cycles']for r in frames),'worst_physics_irq':max(r['cycles']for r in ts)}
    out[budget]=results
tours={}
for mode in ('left','right','brief','quick','brake','reverse'):
    a,b=[read(name+'-19700-'+mode+'-ticks')for name in ('wide_loom','flow_wide_loom')]
    assert len(a)==len(b) and all(signature(i)==signature(j)for i,j in zip(a,b))
    events=read('flow_wide_loom-19700-'+mode+'-events')
    e=[x for x in events if 101<=x['tick']<=112]
    if mode in ('brief','quick'):assert all(r['art']==128 for r in e)
    else:
        assert e[0]['tick']==102 and e[0]['kind']=='irq' and e[0]['art']==(144 if mode in ('left','reverse')else 132)
    if mode=='reverse':assert any(r['art']==132 for r in e)
    tours[mode]=[(r['tick'],r['art'])for r in e]
out['targeted']=tours
a=read('flow_solo-fixed');b=read('flow_wide_loom-fixed');ref=read('joy-fixed')
assert len(a)==len(b)==len(ref)==189
assert all(x['whole']==y['whole'] and x['bg']==y['bg']==z['bg'] and x['z']==y['z']==z['z'] for x,y,z in zip(a,b,ref))
out['matched']={k:{field:round(mean(r[field]for r in leg(v)),2) for field in ('cycles','geo','publish','dirty_roofs')}for k,v in zip(['joy','flow_solo','flow_wide_loom'],[ref,a,b])}
tests=read('checks')
assert len(tests)==400
out['checks']={key:round(mean(r['solo']-r['combined']for r in tests if r['route']==key),2)for key in ('train','holdout','quay','sweep')}
s=json.dumps(out,indent=2)
Path('proof/results.json').write_text(s+'\n')
print(out[19700]['flow_wide_loom'],out[17200]['flow_wide_loom'],out['matched'],out['checks'])
