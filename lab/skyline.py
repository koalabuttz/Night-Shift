"""Separate, opt-in art study. No mutation to builds, saves or the exact track."""
from pathlib import Path
import base64,itertools,json,subprocess
from statistics import mean
from forge.oracle import raw,host
from forge.routes import routes
from machine import Native

def space(v):
    # Vary at most three height units per material with an unchanged total.
    # Contain every wall in the envelope compiled for the original tallest one.
    assert v==[8,13,18,6,10]
    yield v
    for h in itertools.product(*(range(max(6,z-3),min(18,z+3)+1) for z in v)):
        if list(h)!=v and sum(h)==sum(v) and h[3]<h[0]<h[4]<h[1]<h[2]:yield list(h)

def preview(heights,route,frame,filename):
    b=Native('joy')
    k=b.s['heights']+1
    b.m[k:k+5]=bytes(heights)
    times=[]
    for i,st in enumerate(route):
        for name,v in st.items():b.m[b.s[name]]=v
        before=b.cpu.processorCycles
        b.cpu.step()
        b.until(b.s['mainloop'])
        times.append(b.cpu.processorCycles-before)
        if i==frame:b.framepic().save(filename)
    return mean(times)

def main():
    prg,s=raw('joy')
    ref=[8,13,18,6,10]
    poses=routes('train')
    req=dict(prg=base64.b64encode(prg).decode(),symbols=s,train=poses,held=routes('holdout'),
             proposals=list(space(ref)),meanDelta=.010,maxDelta=.040)
    code=host().split('const crypto=')[0]+Path('skyline.js').read_text()
    res=json.loads(subprocess.check_output(['node','-e',code],input=json.dumps(req).encode()))
    choice=res['chosen']
    for k,r in [('original',res['report'][0]),('study',choice)]:
        t=preview(r['heights'],poses,choice['peak'],'proof/'+k+'.png')
        assert abs(t-r['cycles'])<1e-4
    for k,r in zip(['south-original','south-study'],res['validation']):
        t=preview(r['heights'],req['held'],res['validation'][1]['peak'],'proof/'+k+'.png')
        assert abs(t-r['cycles'])<1e-4
    Path('proof/skyline.json').write_text(json.dumps(res,indent=2)+'\n')
    print(len(res['report']),'layouts including original,',sum(r['feasible'] for r in res['report']),'within the exploration limits')
    for rec in [res['report'][0],choice,*res['validation']]:print(rec)
if __name__=='__main__':main()
