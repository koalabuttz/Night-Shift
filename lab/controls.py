"""Negative controls and reproducibility tests. Deliberately corrupt one lighting table."""
from pathlib import Path
import contextlib,io,json,random
from run_search import weave,facet,normalize,initial
from forge.oracle import Oracle,raw
from forge.routes import routes
from forge.evolve import population,frontier
import build

def main():
    p=json.loads(Path('joy/block/facet.json').read_text())
    for bad in [dict(p,beam=-1),dict(p,beam='anything'),dict(p,phase=True),dict(p,code=1),{},None]:
        try:facet.check(bad)
        except weave.Reject:pass
        else:raise AssertionError('schema accepted invalid proposal')
    rng=random.Random(6510)
    for family in ('loop','thread','ids'):
        for _ in range(500):
            a=sorted(rng.sample(range(104),rng.randrange(105)))
            t=dict(p,backend=family,run=rng.choice(weave.SPACE['run']))
            assert list(weave.expand(weave.tokenise(a,t),t))==a
    print('Rejected 6 invalid proposals. Round-tripped 1,500 random programs.')
    a=population(facet.SPACE,normalize,initial([]),6510,0,18,[],['legacy'])
    assert all(x['plan']['beam']!='legacy' for x in a)
    assert a==population(facet.SPACE,normalize,initial([]),6510,0,18,[],['legacy'])
    # Corrupt a projected height without changing the ray depth.
    # It still has real geometry and occlusion. Never export this binary.
    bad=build.T.copy()
    bad['heights']=bytes([0]+[8]*8)
    with contextlib.redirect_stdout(io.StringIO()):
        prg,s,_,_=build.assemble_game(bad,build.D.copy(),build.pointers.copy(),build.src,p,None)
    probe=Oracle(routes('train'))
    try:
        observed=probe.run(prg,s)
        assert observed['error']=='pixel',observed
        print('Incorrect heights stopped by pixel oracle',observed)
        Path('proof/negative.json').write_text(json.dumps(observed,indent=2)+'\n')
        assert 'error' not in probe.run(*raw('joy'))
    finally:probe.close()
    print('Normal build accepted immediately after negative control.')
if __name__=='__main__':main()
