from pathlib import Path as P
from cpu import generate
from base64 import b64encode
from preview import PALETTE
import json
base=P('tempo/block/.build') if P('tempo/block/.build').exists() else P('joy/block/.build')
def computer():
 data=b64encode((base/'extracted.prg').read_bytes()).decode()
 s=json.loads((base/'symbols.json').read_text())
 keys='city screened mainloop keylast exitf1 releasef1 ticks clockH speed wanted impact steeringrate slide alarm contact escape proximity arrests stall access px py ride yaw cyaw course driving dents copx copyy broken fleetX fleetY fleetDir autoLane greetsL greetsH lastDist lastL lastH visibleN walkN seenN passgate diskStatus statustime outcount seedH seedL column fresh_ray walkray camx camy rayoff wallgap side stepx stepy ax ay fastpass angle flipstores scaninput pulseRide pulseSlot tempoRole tempoCarID tempoEnabled frames'.split()
 # Observe the native entry instructions, without writing to C64 RAM.
 code=generate()
 # Profile codes are zero for an inherited ray, one for an
 # angular lookup and two for traversal of the street grid.
 for label,kind in [('fresh_ray',1),('walkray',2)]:
    op=(base/'image.bin').read_bytes()[s[label]-4096]
    key='case '+str(op)+':'
    assert code.count(key)==1
    code=code.replace(key,key+'if(pc-1===S.'+label+')profiles[m[S.column]]='+str(kind)+';')
 c=[int.from_bytes(bytes.fromhex(v+'FF'),'little') for v in PALETTE.split()]
 return 'const COST='+json.dumps(__import__('py65.devices.mpu6502',fromlist=['MPU']).MPU.cycletime)+';const S='+json.dumps({k:s[k] for k in keys})+', C='+json.dumps(c)+", program=Uint8Array.from(atob('"+data+"'),c=>c.charCodeAt(0))\n"+P('core.js').read_text().replace('@CPU@',code)
if __name__=='__main__':
 P('runtime.js').write_text(computer()+'\nmodule.exports={S,C,startCity}\n')
 if P('shell.html').exists():P('Night-Shift-Tempo.html').write_text(P('shell.html').read_text().replace('@CORE@',computer()).replace('@PANEL@',P('panel.js').read_text().replace('@TOUR@',P('tour.json').read_text().strip())))
