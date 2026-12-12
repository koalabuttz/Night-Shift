"""Summarize paired CPU runs, treating each sampled pose as one observation."""
import csv
import hashlib
from math import ceil
from statistics import mean, median
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def values(rows, key):
    return [int(row[key]) for row in rows]

def stats(rows, metric, op=mean):
    base,prev,test = [op(values(rows,p+'_'+metric)) for p in ['base','pre','test']]
    return f'{base:11,.1f} {prev:11,.1f} {test:11,.1f} {100*(1-test/base):8.2f}% {100*(1-test/prev):8.2f}%'

def p95(xs):
    return sorted(xs)[ceil(len(xs)*0.95)-1]

def report(label, rows):
    print(f'\n{label} · {len(rows)} matched views')
    print('Nominal cycles          Stock       Reuse    Compiler  vs stock  vs reuse')
    for stat, metric, op in [('Mean geometry','geometry',mean), ('Mean loop','loop',mean),
                             ('Median loop','loop',median), ('P95 loop','loop',p95), ('Max loop','loop',max)]:
        print(f'{stat:17}',stats(rows,metric,op))
    for p in ('base','pre'):
        saves = [a-b for a,b in zip(values(rows,p+'_loop'),values(rows,'test_loop'))]
        j = saves.index(min(saves))
        print(f'Paired savings vs {p}, minimum {saves[j]:,} cycles at sample {rows[j]["idx"]},',
              f'{sum(x<0 for x in saves)} slower, {sum(x==0 for x in saves)} tied.')
    if label=='dev':
        for group in dict.fromkeys(r['group'] for r in rows):
            subset = [r for r in rows if r['group']==group]
            print(f'{group+" loop":17}',stats(subset,'loop'))
            if group=='ramp':
                print(f'{"Ramp terrain":17}',stats(subset,'deck'))
        for metric in 'snapshot camera geometry paint actors present'.split():
            print(f'{metric:17}',stats(rows,metric))

if __name__=='__main__':
    for build in ['baseline','candidate','compiled']:
        disk = (ROOT/build/'output/game/night-shift-v5.d64').read_bytes()
        prg = (ROOT/build/'block/.build/extracted.prg').read_bytes()
        print(build,len(prg),'PRG bytes, disk SHA256',hashlib.sha256(disk).hexdigest())
    combined = []
    for name in ['dev','fresh','north','alley']:
        with (ROOT/'results'/f'{name}.csv').open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows)==(384 if name=='dev' else 250)
        report(name,rows)
        combined.extend(rows)
    print('\nTotal matched views',len(combined),'column checks per comparison',40*len(combined))
