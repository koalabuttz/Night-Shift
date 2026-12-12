"""Publish a completely offline readout of the first experiment."""
from brief import read
from collections import Counter
from forge.evolve import rank
from run_search import weave
from pathlib import Path
import json,base64,csv,io
from PIL import Image

def one(path):return json.loads(Path(path).read_text())
def holds(name):
    with Path('proof/'+name+'holdout.csv').open() as fp:
        return [[int(r[k]) for k in ('glide','candidate','glideRoad','candidateRoad','camX','camY','bearing')] for r in csv.DictReader(fp)]
def art(name):
    if name=='drive':
        with Image.open('Night-Shift-Forge.gif') as frames:
            frames.seek(min(frames.n_frames-1,82))
            buf=io.BytesIO()
            frames.convert('RGB').resize((320,200),Image.Resampling.NEAREST).save(buf,'PNG')
            content=buf.getvalue()
    else:content=Path('proof/'+name+'.png').read_bytes()
    return 'data:image/png;base64,'+base64.b64encode(content).decode('ascii')

def compile_data():
    base,meta,summary,rows=read(Path('runs/first'))
    def trim(r):
        return {k:v for k,v in r.items() if k not in ('times','binary')}
    good=sorted((r for r in rows if r['status']=='pass'),key=lambda r:(rank(r),r['id']))
    bad=Counter(r['reason'] for r in rows if r['status']!='pass')
    assert good[0]['id']==summary['winner']
    lean=one('runs/lean/summary.json')['winner']
    report=one('proof/skyline.json')
    dispatch=[]
    for a,b in zip(one('proof/programs.json'),one('proof/lean/programs.json'),strict=True):
        assert a['cell']==b['cell'] and a['heading']==b['heading'] and a['original']==len(b['ids'])
        def bits(q):return format(sum(1<<k for k in q['ids']),'x')
        dispatch.append([a['program'],a['required'],bits(b),bits(a)])
    assert len(dispatch)==2000
    data=dict(base=trim(base),rounds=summary['rounds'],count=len(rows),good=list(map(trim,good)),bad=bad,front=summary['frontier'],lean=lean,
              fastHold=holds(''),leanHold=holds('lean/'),dispatch=dispatch,sky=[report['chosen'],report['validation'][1]],
              art={n:art(n) for n in ('drive','original','study','south-original','south-study')})
    return json.dumps(data,separators=(',',':')).replace('<',r'\u003c')
if __name__=='__main__':
    Path('Night-Shift-Forge-Explorer.html').write_text(Path('explorer.html.in').read_text().replace('@DATA@',compile_data()))
