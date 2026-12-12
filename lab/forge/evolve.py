"""Deterministic, constraint-first evolution. No access to evaluation images here."""
from hashlib import sha256
import json, random
from itertools import count

def encode(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'))

def identifier(x):
    return sha256(encode(x).encode()).hexdigest()[:16]

def frontier(rows):
    """Keep the nondominated designs in mean time, worst time, and occupied RAM."""
    kept=[]
    for r in sorted((r for r in rows if r['status']=='pass'),
                    key=lambda r:(r['mean'],r['worst'],-r['free'],r['id'])):
        if not any(k['worst']<=r['worst'] and k['free']>=r['free'] for k in kept):
            kept.append(r)
    return kept

def rank(r):
    # Pay for sustained cost, slow tail and the largest single regression.
    # RAM and exactness are hard constraints before these terms apply.
    return r['mean']+.15*r['p95']+.08*r['worst']+.08*max(0,r['regret'])

def population(space,coerce,seeds,seed,epoch,size,seen,ban):
    rng=random.Random((seed<<32)+epoch)
    used={r['id'] for r in seen}
    ok=sorted((r for r in seen if r['status']=='pass'),key=lambda r:(rank(r),r['id']))
    parents=ok[:max(3,size//3)]+frontier(ok)
    # Separate niches keep alternate mechanisms alive beyond the first round.
    for family in space['backend']:
        rep=next((r for r in ok if r['plan']['backend']==family),None)
        if rep:parents.append(rep)
    bad=[r for r in seen if r.get('reason') in ('placement','packed','ram','code','loader')]
    def any_plan():
        return {k:rng.choice(v) for k,v in space.items()}
    result=[]
    for trial in range(20000):
        lineage=[]
        if epoch==0 and trial<len(seeds):
            how,p=seeds[trial]
        elif bad and rng.random()<.14:
            a=rng.choice(bad);lineage=[a['id']]
            p=a['plan'].copy()
            p['budget']=rng.choice([x for x in space['budget'] if x<p['budget']] or space['budget'][:1])
            p['run']=rng.choice(space['run'][:3])
            if p['backend']=='ids':p['backend']=rng.choice(['thread','loop'])
            how='repair'
        elif parents and rng.random()<.78:
            a,b=rng.choices(parents,k=2)
            p=a['plan'].copy()
            lineage=[a['id']]
            how='mutation'
            if a!=b and rng.random()<.5:
                how='crossover'
                lineage.append(b['id'])
                for k in space:
                    if rng.random()<.4:p[k]=b['plan'][k]
            for k in rng.sample(list(space),rng.choice([1,1,2,3])):
                p[k]=rng.choice([v for v in space[k] if v!=p[k]])
        else:
            how='fresh'
            p=any_plan()
        p=coerce(p.copy())
        uid=identifier(p)
        if uid in used or p['backend'] in ban:continue
        result.append(dict(id=uid,epoch=epoch,plan=p,origin=how,parents=lineage))
        used.add(uid)
        if len(result)==size:return result
    raise ValueError('not enough distinct proposals for this batch')
