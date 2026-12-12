import hashlib,json,subprocess
from run import World
from pathlib import Path
from persistence import Drive
data=[]
def capture(b):
 return [hashlib.sha256(b.framepic().tobytes()).hexdigest(),list(b.m[768:782])+list(b.m[0x360:0x3a3])+[b.read('ticks'),b.read('visibleN')]]
b=World()
d=Drive()
# Time-varying controls, 200 instructions for the joystick plus key actions.
keys=[1]*45+[21]*8+[1]*8+[9]*7+[1]*20+[5]*8+[2]*18+[0]*4+[16]+[1]*25+[16]+[5]*15+[9]*17+[1]*23
for i,k in enumerate(keys):
 b.tick(k)
 if i%5==0:
    b.frame()
    data.append(capture(b))
d.key(b,64)
Path('proof/reference.json').write_text(json.dumps(dict(keys=keys,data=data,save=list(d.files['NSJOYRIDEA']))))
subprocess.run(['node','parity.js'],check=True)
