"""Re-rank only the scored training cases under tighter RAM and PRG ceilings."""
import json, argparse, shutil
from pathlib import Path
from forge.evolve import rank
from run_search import flush

def choose(root,target,reserve,packed):
    read=lambda k:json.loads((root/(k+'.json')).read_text())
    s=read('summary')
    b=read('baseline')
    if reserve is None:reserve=b['free']
    if packed is None:packed=b['packed']
    feasible=[r for r in map(read,s['order']) if r['status']=='pass' and r['free']>=reserve and r['packed']<=packed]
    if not feasible:raise SystemExit('No passing candidate fits these limits.')
    win=min(feasible,key=lambda r:(rank(r),r['id']))
    target.mkdir(parents=True,exist_ok=False)
    flush(target/'selection.json',dict(source=str(root),minimum_free=reserve,packed_limit=packed,
         feasible=len(feasible),training_only=True))
    flush(target/'summary.json',dict(winner=win['id']))
    flush(target/'winner.json',win['plan'])
    shutil.copyfile(root/(win['id']+'.json'),target/(win['id']+'.json'))
    print(len(feasible),'fit. Selected',win['id'],win['origin'],win['mean'],'cycles',win['free'],'free',win['packed'],'PRG bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run',type=Path)
    p.add_argument('target',type=Path)
    p.add_argument('--reserve',type=int)
    p.add_argument('--packed',type=int)
    a=p.parse_args()
    choose(a.run,a.target,a.reserve,a.packed)
