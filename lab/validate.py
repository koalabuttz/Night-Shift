"""Recheck a frozen build in a disjoint district and audit every dispatch entry."""
import os,sys,hashlib,json,csv
from pathlib import Path
from statistics import mean
from collections import Counter
from forge.oracle import raw,Oracle,pycheck
from forge.routes import routes
from machine import Native
from run_search import describe
def matched(tree,which,out):
    poses=routes(which)
    o=Oracle(poses)
    try:
        a=o.reference
        b=o.run(*raw(tree),full=True)
        if 'error' in b:raise AssertionError(b)
        assert a['hashes']==b['hashes']
        if which=='train':assert max(y for x,y,h,e in a['cameras'])<80
        else:assert min(y for x,y,h,e in a['cameras'])>=80
        print(which,len(poses),describe(a['times'],a['times']),describe(b['times'],a['times']),flush=True)
        for name,result in [('play',a),(tree,b)]:
            pycheck(name,poses,result)
        with (out/(which+'.csv')).open('w') as f:
            w=csv.writer(f)
            w.writerow('view camX camY bearing eye glide glideRoad glideCalls candidate candidateRoad candidateCalls rgba'.split())
            for i,(cam,ref,now,sha) in enumerate(zip(a['cameras'],a['times'],b['times'],b['hashes'])):
                w.writerow([i,*cam,*ref,*now,sha])
    finally:o.close()
    return a,b

def audit(tree,out):
    # Exercise the *linked* dispatch in the packed program. Stub out only
    # the paint call itself. Poison registers between calls and compare the
    # observed ID sequence to the required and permitted sets at every entry.
    import build,weave
    p=json.loads((Path(tree)/'block/selected.json').read_text())
    prgs,disp,indices,info=weave.plan(build.world,p)
    b=Native(tree)
    s,c,m=b.s,b.cpu,b.m
    entry=s['roadpaint']
    # First instruction after STA zone is the start of the generated routine.
    sig=bytes([0x85,s['zone'],0xae,s['cellid']&255,s['cellid']>>8])
    start=m.index(sig,entry,s['markonce'])+2
    m[s['markonce']]=0x60
    samples=0
    report=[]
    for j,region in enumerate(indices):
        for q in range(16):
            m[s['angle']]=16*q
            m[s['cellid']]=j
            c.pc=start
            orig=c.sp
            c.stPushWord(0x6ff)
            got=[]
            for _ in range(5000):
                if c.pc==0x700:break
                if c.pc==s['markonce']:
                    got.append(c.x)
                    m[s['pointid']]=c.x
                    c.a,c.x,c.y,c.p=123,201,255,0xa5
                c.step()
            else:raise RuntimeError('decoder did not terminate')
            key=16*region+q
            expect=prgs[disp[key]]
            assert c.sp==orig and tuple(got)==expect,(j,q,got,expect)
            samples+=1
            must,legal,old,wt=build.world[0][key]
            now=sum(1<<k for k in got)
            assert not (must&~now or now&~legal)
            if p['scope']!='legal':assert now&~old==0
            report.append(dict(cell=j,heading=16*q,program=disp[key],required=must.bit_count(),
                original=old.bit_count(),selected=len(got),ids=got))
    (out/'programs.json').write_text(json.dumps(report,separators=(',',':')))
    print(samples,'native decoder traces matched',info)
    return report

def verify(tree,out):
    out.mkdir(parents=True,exist_ok=True)
    for name in ('train','holdout'):matched(tree,name,out)
    print('Two CPU implementations agree on every total, road-stage cycle count and RGBA hash.')
    audit(tree,out)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree',nargs='?',default='joy')
    parser.add_argument('--out',default='proof')
    args=parser.parse_args()
    verify(args.tree,Path(args.out))
