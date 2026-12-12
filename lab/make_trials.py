from pathlib import Path
from shutil import copytree,ignore_patterns
import subprocess,sys
from concurrent.futures import ProcessPoolExecutor
def build(mode):
 base=Path(mode)/'block'
 copytree('player/block',base,dirs_exist_ok=True,ignore=ignore_patterns('__pycache__','.build'))
 p=base/'build.py'
 s=p.read_text().replace('    src=pulse25.inject(src,T,D)','    src=pulse25.inject(src,T,D)\n    import shared\n    src=shared.apply(src,T,'+repr(mode)+')')
 p.write_text(s)
 sub=subprocess.run([sys.executable,str(p)],text=True,stderr=subprocess.STDOUT,stdout=subprocess.PIPE)
 print(mode,sub.returncode,sub.stdout[-540:],flush=True)
 sub.check_returncode()
if __name__=='__main__':
 with ProcessPoolExecutor(3)as pool:list(pool.map(build,sys.argv[1:]))
