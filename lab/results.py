"""Summarize a fixed input tape. Count completed geometry separately from reuse."""
import csv
import json
from pathlib import Path
from statistics import mean


def read(name):
    with open(f'data/{name}.csv') as f:
        return list(csv.DictReader(f))


def leg(rows):
    return [r for r in rows if 31 <= int(r['tick']) < 345]


def compare(rows, other, fields):
    assert len(rows) == len(other)
    for i, (a, b) in enumerate(zip(rows, other)):
        for field in fields.split():
            assert a[field] == b[field], (i, field, a[field], b[field])


def summarize():
    baseline = 'flow_wide_loom'
    out = {}
    fields = 'tick key px py speed yaw cyaw ride driving slide arrests contact impact wanted'
    for budget in (19700, 17200):
        for route in (['tour', 'stress', 'quick', 'brief', 'left', 'right', 'brake', 'reverse']
                      if budget == 19700 else ['tour']):
            suffix = f'-{budget}-{route}-ticks'
            compare(read(baseline + suffix), read('tempo' + suffix), fields)
        out[budget] = {}
        for name in (baseline, 'tempo'):
            tag = f'{name}-{budget}-tour-'
            ticks, events = read(tag+'ticks'), read(tag+'events')
            assert len(ticks) == 424
            moving = leg(read(tag+'frames'))
            full = sum(r['cached'] == '0' for r in moving)
            timings = []
            for i, row in enumerate(ticks):
                if row['key'] == '21' and ticks[i-1]['key'] != '21':
                    start = int(row['begin'])
                    first = next(e for e in events if int(e['cycles']) >= start and
                                 e['armed'] == '1' and int(e['art']) in (144, 140))
                    timings.append(round((int(first['cycles'])-start)*20/budget, 3))
            assert len(timings) == 4
            out[budget][name] = dict(street_redraws=full, hz=round(full/12.56, 3),
                cached=len(moving)-full, turn_ms=timings, mean_turn_ms=round(mean(timings), 3),
                max_physics_irq=max(int(r['cycles']) for r in ticks),
                irq_updates={k:sum(int(r[k]) for r in ticks) for k in ('change','foot','lamp','meter')})
    first, second = read(baseline+'-fixed'), read('tempo-fixed')
    compare(first, second, 'frame stamp bg whole z')
    assert len(first) == 189
    out['matched'] = {key:round(mean(int(r['cycles']) for r in leg(rows)), 2)
                      for key, rows in [('pulse25', first), ('tempo', second)]}
    poses = read('checks')
    assert len(poses) == 400
    out['mean_cycles_saved'] = {
        route:round(mean(int(r['pulse25'])-int(r['tempo']) for r in poses
                         if r['route'] == route), 2)
        for route in ('train', 'holdout', 'quay', 'sweep')}
    return out


if __name__ == '__main__':
    report = json.dumps(summarize(), indent=2)
    Path('proof/results.json').write_text(report+'\n')
    print(report)
