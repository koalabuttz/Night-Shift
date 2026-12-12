"""Rebuild two local map variations, then compare three native program images."""
import csv
from pathlib import Path
import random
import shutil
import subprocess
import sys
from bench import Build, ROOT, cases, digest

BUILDS = ('baseline', 'candidate', 'compiled')
METRICS = 'snapshot camera geometry paint actors present loop clear hit windows bounds draw deck'.split()
# (y, x) wall and (y, x) open cell to exchange. Preserve the glass recess and ramp.
SWAPS = {
    'north': [((7,6),(3,6)), ((7,7),(3,7)), ((7,8),(3,8))],
    'alley': [((9,5),(8,7)), ((9,6),(8,8)), ((10,5),(9,4))],
}
SEEDS = {'fresh': 651001, 'north': 651002, 'alley': 651003}

def variant(name, build):
    """Copy the sources into a separate build tree and change the same map in each."""
    dest = Path('variants') / name / build
    root = ROOT / dest
    (root/'block/.build').mkdir(parents=True, exist_ok=True)
    (root/'output/game').mkdir(parents=True, exist_ok=True)
    for original in (ROOT/build/'block').iterdir():
        if original.suffix in ('.asm', '.py'):
            shutil.copyfile(original, root/'block'/original.name)
    art = root/'block/art.py'
    src = art.read_text()
    anchor = "    T['city']=blob(g.flat)"
    assert src.count(anchor) == 1
    edit = f"""    for wall, road in {SWAPS[name]!r}:
        assert g[wall] and not g[road]
        g[wall], g[road] = g[road], g[wall]
"""
    art.write_text(src.replace(anchor, edit+anchor))
    subprocess.run([sys.executable, root/'block/build.py'], check=True)
    return dest

def samples(city, seed):
    rng = random.Random(seed)
    points = []
    for cell, material in enumerate(city):
        if material:
            continue
        options = [(cell%16*8+dx,cell//16*8+dy) for dy in range(8) for dx in range(8)]
        options = [(x,y) for x,y in options if not (x>=116 and 40<=y<64)]
        for mode, (x,y) in enumerate(rng.sample(options,2)):
            points.append(('driving' if mode else 'walking', x, y, 4*rng.randrange(64), mode))
    rng.shuffle(points)
    return points

def city_bytes(b):
    a = b.s['city']
    return bytes(b.m[a:a+256])

def compare(name):
    assert name in ['dev', *SEEDS]
    paths = [variant(name, b) for b in BUILDS] if name in SWAPS else BUILDS
    builds = [Build(p) for p in paths]
    city = city_bytes(builds[0])
    for other in builds[1:]:
        assert city_bytes(other) == city
        assert builds[0].m[0x4800:0x5000] == other.m[0x4800:0x5000]
    views = list(cases()) if name=='dev' else samples(city,SEEDS[name])
    print(name, 'views', len(views), 'city sha256', digest(city), flush=True)
    rows = []
    for i, pose in enumerate(views):
        data = [b.frame(pose,i) for b in builds]
        ref = data[0][1]
        for build, (_, output, _) in zip(BUILDS[1:],data[1:]):
            if output != ref:
                for k, v in ref.items():
                    if v!=output[k]:
                        print(build, i, pose, k, [(j,x,y) for j,(x,y) in
                              enumerate(zip(v,output[k])) if x!=y][:8])
                raise AssertionError('observed output differs')
        row = dict(zip(('idx','group','px','py','yaw','drive'), (i,*pose)))
        row.update(camera_x=builds[0].read('camx'),camera_y=builds[0].read('camy'),
                   reuse=data[2][2],outputs_sha256=digest(b''.join(ref.values())))
        for key, (times,_,_) in zip(('base','pre','test'),data):
            row.update(zip([key+'_'+k for k in METRICS],times))
        rows.append(row)
        if (i+1)%64 == 0:
            print(name,i+1,'matched',flush=True)
    (ROOT/'results').mkdir(exist_ok=True)
    with (ROOT/'results'/f'{name}.csv').open('w',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(name,len(rows),'matched')

if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O so checks are enabled.')
    for name in sys.argv[1:] or ['dev',*SEEDS]:
        compare(name)
