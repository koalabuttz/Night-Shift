"""Recheck a frozen build on fresh routes and audit every ray."""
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
        if which=='quay':assert min(y for x,y,h,e in a['cameras'])>=80
        print(which,len(poses),describe(a['times'],a['times']),describe(b['times'],a['times']),flush=True)
        for name,result in [('play',a),(tree,b)]:
            pycheck(name,poses,result)
        with (out/(which+'.csv')).open('w') as f:
            w=csv.writer(f)
            w.writerow('view camX camY bearing eye lean leanRoad leanGeometry candidate candidateRoad candidateGeometry rgba'.split())
            for i,(cam,ref,now,sha) in enumerate(zip(a['cameras'],a['times'],b['times'],b['hashes'])):
                w.writerow([i,*cam,*ref,*now,sha])
    finally:o.close()
    return a,b

def verify(tree,out):
    from all_rays import audit
    out.mkdir(parents=True,exist_ok=True)
    cameras={}
    for name in ('train','holdout','quay'):
        ref,now=matched(tree,name,out)
        cameras[name]={tuple(p) for p in ref['cameras']}
    assert not cameras['train'] & cameras['holdout']
    print('Two CPU hosts agree on every cycle total, geometry and road stage, and RGBA hash.',flush=True)
    report=audit(tree)
    (out/'rays.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report)
    
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree',nargs='?',default='joy')
    parser.add_argument('--out',default='proof')
    args=parser.parse_args()
    verify(args.tree,Path(args.out))
