"""One factor at a time, using only the training poses. Includes placement effects."""
import csv,json
from pathlib import Path
from run_search import compile_one,describe,normalize,facet,Oracle,routes
from forge.evolve import identifier
def run():
    p=json.loads(Path('runs/facet/winner.json').read_text())
    main=[('Lean',facet.ORIGINAL),('Winner',p),('Grid walk',dict(p,beam='legacy')),
        ('Graph, per ray',dict(p,phase='per-ray')),
        ('Graph only',dict(facet.ORIGINAL,beam='graph')),
        ('Graph + quadrant',dict(facet.ORIGINAL,beam='graph',phase='quadrant'))]
    main.extend(('Disable '+k,dict(p,**{k:v})) for k,v in facet.ORIGINAL.items() if p[k]!=v and k not in ('beam','phase'))
    o=Oracle(routes('train'))
    try:
        with Path('proof/ablate.csv').open('w') as f:
            w=csv.writer(f)
            w.writerow('case id mean geometry p95 worst free PRG'.split())
            for name,plan in main:
                a,g,s=compile_one(normalize(plan))
                if g is None:
                    w.writerow([name,identifier(plan),a['reason']]);continue
                data=o.run(g,s)
                assert 'error' not in data,data
                d=describe(data['times'],o.reference['times'])
                w.writerow([name,identifier(plan),d['mean'],d['geometry'],d['p95'],d['worst'],a['free'],a['packed']])
    finally:o.close()
if __name__=='__main__':run()
