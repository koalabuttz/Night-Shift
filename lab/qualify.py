"""Build a snapshot and run the exact-picture and CPU release tests in isolation."""
import argparse,csv,json,subprocess,sys
from statistics import mean
from pathlib import Path
from freeze import freeze,ROOT
from run_search import flush

def score(path):
    with path.open() as f:rows=list(csv.DictReader(f))
    a,b=([int(r[k]) for r in rows] for k in ('lean','candidate'))
    return dict(count=len(rows),wins=sum(x>y for x,y in zip(a,b)),
                mean_saved=round(mean(a)-mean(b),4),worst_saved=max(a)-max(b),
                largest_loss=max(0,max(y-x for x,y in zip(a,b))))

def gate(path):
    results={tag:score(path/(tag+'.csv')) for tag in ('train','holdout','quay')}
    if (results['train']['count'],results['holdout']['count'],results['quay']['count'])!=(48,128,96):
        raise ValueError('incomplete routes')
    reasons=[]
    for tag,r in results.items():
        if r['mean_saved']<=0:reasons.append(tag+' mean fails to improve')
        if r['worst_saved']<0:reasons.append(tag+' maximum increases')
    return dict(passed=not reasons,reasons=reasons,cycles=results)

def qualify(run,output):
    if not __debug__:raise SystemExit('Use Python with assertions enabled.')
    snapshot=output/'candidate'
    proof=output/'proof'
    output.mkdir(exist_ok=False,parents=True)
    proof.mkdir()
    spec=json.loads((run/'summary.json').read_text())
    decision=dict(plan=spec['winner'],passed=False,stage='build')
    report=proof/'decision.json'
    flush(report,decision)
    freeze(run,snapshot)
    for stage,cmd in [('validate',[sys.executable,'validate.py',str(snapshot),'--out',str(proof)]),
                      ('streets',['node','streets.js',str(snapshot.resolve().relative_to(ROOT))])]:
        decision.update(stage=stage)
        flush(report,decision)
        with (proof/(stage+'.txt')).open('w') as f:
            subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
    decision.update(stage='finished',**gate(proof))
    flush(report,decision)
    print(json.dumps(decision,indent=2))
    if not decision['passed']:raise SystemExit('Performance criteria missed. Inspect '+str(report))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run',type=Path)
    p.add_argument('output',type=Path,help='new directory under the project root')
    args=p.parse_args()
    if not args.output.resolve().is_relative_to(ROOT):p.error('Use a new subdirectory of the project.')
    qualify(args.run,args.output)
