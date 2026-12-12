"""Reproduce the compact release from a portable plan and exercise its native PRG."""
from pathlib import Path
from tempfile import TemporaryDirectory
from choose import choose
from freeze import freeze
import argparse,shutil,subprocess,sys

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--verify',action='store_true')
    args=p.parse_args()
    with TemporaryDirectory(dir='.') as d:
        root=Path(d)
        pick=root/'pick'
        game=root/'game'
        choose(Path('runs/first'),pick,None,None)
        assert (pick/'winner.json').read_bytes()==Path('runs/lean/winner.json').read_bytes()
        freeze(pick,game)
        for source,name in [('block/.build/extracted.prg','Night-Shift-Forge-Lean.prg'),
                           ('output/game/night-shift-v5.d64','Night-Shift-Forge-Lean.d64')]:
            if args.verify:
                assert (game/source).read_bytes()==Path(name).read_bytes()
            else:shutil.copyfile(game/source,name)
        if args.verify:
            out=Path('proof/lean')
            out.mkdir(exist_ok=True,parents=True)
            with (out/'validate.txt').open('w') as f:
                subprocess.run([sys.executable,'validate.py',str(game),'--out',str(out)],stdout=f,check=True)
            with (out/'streets.txt').open('w') as f:
                subprocess.run(['node','streets.js',str(game)],stdout=f,check=True)
if __name__=='__main__':main()
