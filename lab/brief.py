"""A proposal handoff for a person, script or language model. Training data only."""
import argparse, json
from collections import Counter
from pathlib import Path
from forge.evolve import rank
from run_search import weave

def read(root):
    load=lambda s:json.loads((root/(s+'.json')).read_text())
    summary=load('summary')
    return load('baseline'),load('manifest'),summary,[load(s) for s in summary['order']]

def brief(root):
    baseline,manifest,summary,rows=read(root)
    passing=sorted((r for r in rows if r['status']=='pass'),key=lambda r:(rank(r),r['id']))
    bad=[r for r in rows if r['status']!='pass']
    reasons=Counter(r['reason'] for r in bad)
    def compact(r):return {k:v for k,v in r.items() if k not in ('times','binary')}
    def sample(reason):
        group=[r for r in bad if r['reason']==reason]
        return compact(next((r for r in group if 'witness' in r),group[0]))
    return dict(
        request='Return a JSON array of up to %d NEW plans for --propose. Include all nine keys. Use only the allowed values. No prose, source code or IDs.'%manifest['size'],
        goal='Preserve every pixel, camera, depth byte and tested state. Minimize full cycles + 0.15*p95 + 0.08*worst + 0.08*max(0, largest per-view regression). Save RAM on the Pareto frontier.',
        space=weave.SPACE, constraints={k:manifest[k] for k in ('minimum_free','packed_limit','ban')},
        meaning=dict(backend='mask bits, raw ids, loop over constant-stride spans, or thread into unrolled native code',
                     scope='exact retains Glide IDs. subset may drop redundant tests. legal may also add safe tests for sharing.',
                     budget='Number of shared programs. exact normalizes budget to 160 and peak and penalty to 0.',
                     peak='Cost of worst local merge',penalty='Cost of fragmented spans',
                     run='Maximum unroll for thread. Other backends normalize to 12.',
                     packing='Dispatch by pointer pair or aligned page',order='Sort by address, popularity or size',
                     project='Original call, inline the common case, or specialize the axes'),
        baseline=compact(baseline),winner=compact(passing[0]) if passing else None,
        frontier=[compact(r) for r in passing if r['id'] in summary['frontier']],
        failures=reasons,examples={k:sample(k) for k in reasons},
        tested_fields=list(weave.SPACE),tested=[[r['plan'][k] for k in weave.SPACE] for r in rows])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run',type=Path)
    print(json.dumps(brief(p.parse_args().run),indent=2))
