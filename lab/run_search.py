#!/usr/bin/env python3
"""Night Shift lab. Run from any directory. No network or model needed."""
import argparse,contextlib,io,json,math,multiprocessing as mp,os,sys
from pathlib import Path
from hashlib import sha256
from statistics import mean
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0,str(ROOT/'joy/block'))
import weave
from forge import evolve
from forge.oracle import Oracle,raw
from forge.routes import routes

def normalize(p):
    weave.check(p)
    if p['scope']=='exact':p.update(budget=160,peak=0,penalty=0)
    if p['backend']!='thread':p['run']=12
    return p

def initial(user):
    base=[{},dict(backend='mask',scope='exact',project='call'),dict(backend='ids',scope='exact'),
          dict(scope='exact'),dict(scope='exact',backend='loop',packing='page',project='axial'),
          dict(scope='subset',budget=208,run=18,project='call'),dict(scope='legal',budget=224,run=16),
          dict(scope='subset',budget=192,run=16,penalty=6),dict(scope='legal',budget=176,run=16,peak=8),
          dict(scope='legal',budget=192,run=18,peak=0,packing='page'),dict(backend='loop',budget=208),
          dict(backend='mask',budget=192,packing='page',order='size')]
    return [('proposal',weave.check(x)) for x in user]+[('seed',{**weave.DEFAULT,**x}) for x in base]

def init_build():
    global build
    if 'build' not in globals():
        with contextlib.redirect_stdout(io.StringIO()):
            import build

def compile_one(plan):
    init_build()
    try:
        with contextlib.redirect_stdout(io.StringIO()):prg,s,l,stats=build.link(plan)
        free=sum(x['bytes'] for x in l['unused_in_packing_regions'])
        return (dict(**stats,free=free,packed=len(prg),binary=sha256(prg).hexdigest()),prg,s)
    except weave.Reject as e:
        return dict(status='reject',reason=e.args[0],detail=e.args[1]),None,None

def describe(times,baseline):
    full,road,calls=zip(*times)
    return dict(mean=round(mean(full),3),road=round(mean(road),3),calls=round(mean(calls),3),
                p95=sorted(full)[math.ceil(.95*len(full))-1],worst=max(full),
                regret=max(t-a[0] for t,a in zip(full,baseline)),
                wins=sum(t<a[0] for t,a in zip(full,baseline)))

def flush(path,obj):
    p=path.with_suffix('.partial')
    p.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
    p.replace(path)

def signature():
    paths=[Path('run_search.py'),Path('cpu.py'),Path('core.js'),Path('preview.py'),
           *Path('forge').glob('*.py'),*Path('forge').glob('*.js'),
           *Path('joy/block').glob('*.py'),*Path('joy/block').glob('*.asm'),
           Path('play/block/.build/extracted.prg'),Path('play/block/.build/symbols.json')]
    return sha256(b''.join(str(k).encode()+k.read_bytes() for k in sorted(paths))).hexdigest()

def execute(args):
    if not __debug__:raise SystemExit('Run with Python assertions enabled.')
    user=[]
    if args.propose:
        user=json.loads(Path(args.propose).read_text())
        if not isinstance(user,list):user=[user]
    seeds=initial(user)
    if len(user)>args.size:raise SystemExit('Increase --size to fit the input plans.')
    root=Path(args.out)
    root.mkdir(parents=True,exist_ok=True)
    meta=dict(seed=args.seed,size=args.size,proposals=user,ban=sorted(args.ban),
              minimum_free=args.reserve,packed_limit=args.packed,source=signature(),train=routes('train'))
    manifest=root/'manifest.json'
    if manifest.exists():
        if json.loads(manifest.read_text())!=meta:raise SystemExit('Manifest differs. Use a fresh --out directory.')
    else:flush(manifest,meta)
    init_build()
    baseline,base_prg,_=compile_one(None)
    assert base_prg==raw('play')[0],'Reference must reproduce the exact Glide PRG'
    oldrows=[]
    ctx=mp.get_context('fork' if 'fork' in mp.get_all_start_methods() else 'spawn')
    with ctx.Pool(args.jobs,initializer=init_build) as pool:
        oracle=Oracle(meta['train'])
        try:
            ref=oracle.reference['times']
            baseline.update(describe(ref,ref))
            flush(root/'baseline.json',dict(baseline,times=ref))
            for epoch in range(args.rounds):
                batch=evolve.population(weave.SPACE,normalize,seeds,args.seed,epoch,args.size,oldrows,args.ban)
                done={}
                for spec in batch:
                    f=root/(spec['id']+'.json')
                    if f.exists():
                        r=json.loads(f.read_text())
                        assert all(r[k]==spec[k] for k in spec)
                        done[r['id']]=r
                todo=[r for r in batch if r['id'] not in done]
                for spec,(details,prg,sy) in zip(todo,pool.imap(compile_one,[r['plan'] for r in todo],chunksize=1)):
                    r={**spec,**details}
                    if prg:
                        if r['free']<args.reserve:r.update(status='reject',reason='ram',detail=r['free'])
                        elif r['packed']>args.packed:r.update(status='reject',reason='loader',detail=len(prg))
                        else:
                            observed=oracle.run(prg,sy)
                            if 'error' in observed:
                                r.update(status='reject',reason=observed['error'],witness=observed)
                            else:
                                r.update(status='pass',times=observed['times'],**describe(observed['times'],ref))
                    done[r['id']]=r
                    flush(root/(r['id']+'.json'),r)
                    print(epoch,r['id'],r['plan']['backend'],r.get('mean',r.get('reason')),flush=True)
                oldrows.extend(done[r['id']] for r in batch)
                ranked=sorted((r for r in oldrows if r['status']=='pass'),key=lambda r:(evolve.rank(r),r['id']))
                front=evolve.frontier(oldrows)
                summary=dict(rounds=epoch+1,tried=len(oldrows),passed=len(ranked),
                             frontier=[r['id'] for r in front],order=[r['id'] for r in oldrows],
                             winner=ranked[0]['id'] if ranked else None)
                flush(root/'summary.json',summary)
                print('Batch',epoch+1,'accepted',len(ranked),'of',len(oldrows),'leader',summary['winner'],
                      ranked[0]['mean'] if ranked else '',flush=True)
        finally:oracle.close()
    if not ranked:raise SystemExit('No feasible program. The baseline remains untouched.')
    flush(root/'winner.json',ranked[0]['plan'])
    print('Frozen plan',root/'winner.json','baseline',baseline['mean'],'candidate',ranked[0]['mean'])

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rounds',type=int,default=6)
    p.add_argument('--size',type=int,default=18)
    p.add_argument('--jobs',type=int,default=min(4,os.cpu_count() or 1))
    p.add_argument('--seed',type=int,default=6510)
    p.add_argument('--reserve',type=int,default=128,help='minimum bytes left in the linker regions')
    p.add_argument('--packed',type=int,default=38912,help='maximum PRG bytes, never overrides the native loader ceiling')
    p.add_argument('--out',default='runs/local')
    p.add_argument('--propose',help='JSON proposal or array of proposals')
    p.add_argument('--ban',choices=weave.SPACE['backend'],action='append',default=[])
    args=p.parse_args()
    if min(args.size,args.rounds,args.jobs,args.packed)<1 or args.reserve<0 or set(args.ban)==set(weave.SPACE['backend']):p.error('invalid search bounds')
    try:execute(args)
    except weave.Reject as e:p.error(str(e))
if __name__=='__main__':cli()
