"""Measure full main loops. Only geometry, placement and simulation
should be identical. Art, glyphs, palette and sprites are intentionally new."""
from bench import Build,cases,digest,ROOT
from statistics import mean
from math import ceil
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import csv

builds=('baseline','compiled','glow')
metrics='snapshot camera geometry paint actors present loop'.split()

def measure(name):
    b=Build(name)
    results=[]
    for i,view in enumerate(cases()):
        t,d,reuse=b.frame(view,i)
        regs=d['vic_writes']
        # Positions, enables, x/y expansion, priority and screen selection.
        same=(d['state']+d['rays']+d['depth']+regs[:32]+
              bytes(b.read(k) for k in ('camx','camy','angle','eye')))
        results.append((digest(same),dict(zip([name+'_'+k for k in metrics],t[:7]))))
    return results

def compare():
    with ProcessPoolExecutor(3) as executor:
        reports=list(executor.map(measure,builds))
    rows=[]
    for i,view in enumerate(cases()):
        row=dict(zip(('index','group','x','y','heading','driving'),(i,*view)))
        for data in reports:
            assert data[i][0]==reports[0][i][0],(i,view)
            row.update(data[i][1])
        row['geometry_state_sha256']=reports[0][i][0]
        rows.append(row)
    Path('results').mkdir(exist_ok=True)
    with open('results/bench.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    def stats(title,subset,metric='loop',fn=mean):
        vs=[fn([r[name+'_'+metric] for r in subset]) for name in builds]
        a,b,c=vs
        print(f'{title:14s} {len(subset):4d} {a:10.1f} {b:10.1f} {c:10.1f}   {100*(1-c/a):6.2f}%   {100*(c/b-1):6.2f}%')
    print('Nominal cycles   N         v5   Compiler  Afterglow   Saved/v5   Added/compiler')
    stats('Mean loop',rows)
    stats('P95 loop',rows,fn=lambda x:sorted(x)[ceil(.95*len(x))-1])
    stats('Max loop',rows,fn=max)
    for group in dict.fromkeys(r['group'] for r in rows):
        stats(group,[r for r in rows if r['group']==group])
    for metric in metrics[:-1]:stats(metric,rows,metric)
    print('Full loops beating stock v5',sum(r['glow_loop']<r['baseline_loop'] for r in rows))
    print('Smallest paired saving', min(r['baseline_loop']-r['glow_loop'] for r in rows))
    print('Matched all checked wall, camera, sprite placement and simulation data.')
if __name__=='__main__':compare()
