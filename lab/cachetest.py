"""Check roof publication against forced regeneration using the same joystick tape."""
from drive import lap
from pathlib import Path
from statistics import mean
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        warm,cold=pool.map(lap,['fine','forced'])
    assert len(warm)==len(cold)==122
    for i,(a,b) in enumerate(zip(warm,cold)):
        assert all(a[k]==b[k] for k in a if k!='cycles')
        path=Path('frames')/'fine'/f'{i:03d}.png'
        ref=Path('frames')/'forced'/path.name
        assert Image.open(path).tobytes()==Image.open(ref).tobytes(),i
    print('All 122 reconstructed screens match after forcing regeneration of every roof.')
    for k,g in [('Cache',warm),('Forced',cold)]:
        print(k,'mean nominal cycles',round(mean(t['cycles'] for t in g),1))
    print('Mean cycles saved on this input by allowing reuse of roof tiles',round(mean(b['cycles']-a['cycles'] for a,b in zip(warm,cold)),1))
