"""Measure the chosen screen heights at the center of the 40 wall rays on the drive."""
from math import sin,cos,pi,ceil
from pathlib import Path
from statistics import mean
import csv
def load(k,name):
    with (Path('frames')/k/(name+'.csv')).open() as f:return [{k:int(v) for k,v in r.items()} for r in csv.DictReader(f)]
def height(r,field,sub):
    return 200 if r[sub]==255 else 8*r[field]+2*r[sub]
def error(r,w):
    a=r['angle']*pi/128
    u=8*r['column']-156
    normal=abs(176*cos(a)-u*sin(a)) if r['side'] else abs(176*sin(a)+u*cos(a))
    gap=r['wallgap']-w
    exact=min(200,76+r['eye']*normal/gap) if gap>0 else 200
    got=height(r,'curbrow','curbcut') if w else height(r,'bot','basecut')
    return abs(got-exact),exact
if __name__=='__main__':
    a,b=[load(k,'projections') for k in ['avenue','fine']]
    assert len(a)==len(b)==122*40
    for x,y in zip(a,b):
        assert all(x[k]==y[k] for k in ('angle','column','eye','wallgap','side','mat'))
        assert height(y,'bot','basecut')<=height(y,'curbrow','curbcut')
    for which in ['Wall base', 'Curb']:
        print(which,'against each build’s target plane, measured before graphics and occlusion')
        for k,rows,w in [('Avenue',a,2),('North Quay',b,2)]:
            values=[error(r,0 if which=='Wall base' else (6 if r['mat']==6 else w)) for r in rows if r['mat']<7]
            visible=sorted(err for err,exact in values if exact<200)
            print(k, len(visible),'visible central samples, MAE',round(mean(visible),3),'px, P95',round(visible[ceil(.95*len(visible))-1],3),'px')
    budget=load('fine','budget')
    assert len(budget)==122
    print('Frames using 24 slots',sum(r['allocated']==24 for r in budget))
    print('Frames using small stamps for capacity',sum(r['compact']>0 for r in budget))
    print('Shortened marks on the drive',sum(r['compact'] for r in budget))
