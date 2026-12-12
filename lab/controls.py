"""Negative controls and reproducibility tests. Deliberately corrupt one lighting table."""
from pathlib import Path
import contextlib,io,json,random
from run_search import weave,normalize,initial
from forge.oracle import Oracle,raw
from forge.routes import routes
from forge.evolve import population,frontier
import build

def main():
    p=json.loads(Path('joy/block/selected.json').read_text())
    for bad in [dict(p,run=-1),dict(p,project='anything'),dict(p,run=True),dict(p,code=1),{},None]:
        try:weave.check(bad)
        except weave.Reject:pass
        else:raise AssertionError('schema accepted invalid proposal')
    rng=random.Random(6510)
    for family in ('loop','thread','ids'):
        for _ in range(500):
            a=sorted(rng.sample(range(104),rng.randrange(105)))
            t=dict(p,backend=family,run=rng.choice(weave.SPACE['run']))
            assert list(weave.expand(weave.tokenise(a,t),t))==a
    print('Rejected 6 invalid proposals. Round-tripped 1,500 random programs.')
    a=population(weave.SPACE,normalize,initial([]),6510,0,18,[],['mask'])
    assert all(x['plan']['backend']!='mask' for x in a)
    assert a==population(weave.SPACE,normalize,initial([]),6510,0,18,[],['mask'])
    # This copy intentionally paints road marks in the wrong ink.
    # It still has real geometry and occlusion. Never export this binary.
    bad=build.T.copy()
    bad['markink']=bytes([2])*len(bad['markink'])
    with contextlib.redirect_stdout(io.StringIO()):
        prg,s,_,_=build.assemble_game(bad,build.D.copy(),build.pointers.copy(),build.src,p,None)
    probe=Oracle(routes('train'))
    try:
        observed=probe.run(prg,s)
        assert observed['error']=='pixel',observed
        print('Incorrect ink stopped by pixel oracle',observed)
        Path('proof/negative.json').write_text(json.dumps(observed,indent=2)+'\n')
        assert 'error' not in probe.run(*raw('joy'))
    finally:probe.close()
    print('Normal build accepted immediately after negative control.')
if __name__=='__main__':main()
