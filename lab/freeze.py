"""Promote a chosen run by reproducible build into a separate directory."""
import json,sys,os,shutil,subprocess,tempfile,argparse
from pathlib import Path
from hashlib import sha256
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0,str(ROOT/'joy/block'))
import weave
from forge.evolve import identifier
def freeze(run,dest):
    run=Path(run)
    summary=json.loads((run/'summary.json').read_text())
    uid=summary['winner']
    spec=json.loads((run/(uid+'.json')).read_text())
    plan=weave.check(json.loads((run/'winner.json').read_text()))
    assert identifier(plan)==uid and spec['plan']==plan and spec['status']=='pass'
    out=Path(dest)
    if out.exists():raise SystemExit('Choose an unused output directory.')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as t:
        job=Path(t)/'candidate'
        target=job/'block'
        shutil.copytree('joy/block',target,ignore=shutil.ignore_patterns('.build','__pycache__','selected.json'))
        shutil.copy2(run/'winner.json',target/'selected.json')
        subprocess.run([sys.executable,str(target/'build.py')],check=True)
        assert sha256((target/'.build/extracted.prg').read_bytes()).hexdigest()==spec['binary']
        job.rename(out)
    print('Reproduced',uid,spec['binary'])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run')
    p.add_argument('target')
    a=p.parse_args()
    freeze(a.run,a.target)
