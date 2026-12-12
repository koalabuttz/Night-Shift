"""Build a self-contained, offline replay with no interpolated pictures."""
import numpy as np, json, csv, base64, io
from PIL import Image
from pathlib import Path
from preview import PALETTE
data=Path('data')
palette=Image.new('P',(1,1));palette.putpalette(bytes.fromhex(PALETTE))
def png(pic):
    buf=io.BytesIO()
    im=Image.fromarray(pic).quantize(palette=palette,dither=Image.Dither.NONE)
    assert np.array_equal(np.asarray(im.convert('RGB')),pic)
    im.save(buf,format='PNG',bits=4)
    return base64.b64encode(buf.getvalue()).decode()
with (data/'pulse.csv').open() as f:events=list(csv.DictReader(f))
tracks={}
for budget,tag in [(19700,''),(17200,'17200-')]:
    turns=[[],[],[],[]];tracks[budget]=turns
    for label,prefix in [('facet',''),('pulse','late-')]:
        with np.load(data/(tag+prefix+'drive.npz'))as d:
            imgs=d['image'];shows=d['show']
            for j,e in enumerate([e for e in events if int(e['budget'])==budget and e['build']==label]):
                ms=(shows-int(e['event']))/(budget/20)
                ids=range(int(np.searchsorted(ms,-100,side='right')-1),int(np.searchsorted(ms,720,side='right')))
                turns[j].append(dict(delay=float(e['delay_ms']),frames=[[round(float(ms[i]),2),png(imgs[i])] for i in ids]))
out=Path('Night-Shift-Parallel.html')
out.write_text(Path('viewer.in').read_text().replace('TAPE_JSON',json.dumps(tracks,separators=(',',':'))))
