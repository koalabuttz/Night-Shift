"""Generate a cycle-counted fast host with the same py65 cost tables as the project.
The CPU itself comes from the offline viewer. The independent check boots py65.
"""
import base64, json, subprocess
from pathlib import Path
from py65.devices.mpu6502 import MPU
from cpu import opcode
from preview import PALETTE

def host():
    cases=[]
    for opnum,(op,mode) in enumerate(MPU.disassemble):
        text=opcode(op,mode)
        if not text:continue
        if mode=='rel':
            text=text.replace(')pc=(pc+','){let base=pc;pc=(pc+')+';ticks+=1+(((base^pc)&65280)!==0)}'
        elif MPU.extracycles[opnum]:
            base,index={'abx':('word()','x'),'aby':('word()','y'),'iny':('zp(m[pc++])','y')}[mode]
            old='('+base+'+'+index+')&65535'
            assert old in text
            text=text.replace(old,'cross('+base+','+index+')')
        cases.append('case '+str(opnum)+':ticks+='+str(MPU.cycletime[opnum])+';'+text+';break;')
    src=Path('core.js').read_text().replace('@CPU@','\n'.join(cases))
    src=src.replace(' const profiles=',""" let ticks=0,roadStart=0,road=0,calls=0,geo=0
 function cross(base,idx){ticks+=((base&255)+idx)>>8;return (base+idx)&65535}
 const profiles=""")
    src=src.replace('switch(m[pc++])',"""if(pc===S.geometry)geo=ticks; if(pc===S.roadpaint){roadStart=ticks;calls=ticks-geo}
      if(pc===S.actors)road=ticks-roadStart
      
      switch(m[pc++])""")
    src=src.replace('   profiles.fill(0)','   ticks=roadStart=road=calls=0;profiles.fill(0)')
    src=src.replace('return {m,io,profiles','return {time:()=>[ticks,road,calls],m,io,profiles')
    colors=[int.from_bytes(bytes.fromhex(v+'FF'),'little') for v in PALETTE.split()]
    return "'use strict'\nconst C="+json.dumps(colors)+"\nfunction load(S,program){\n"+src+"\nreturn startCity()\n}\n"+Path('forge/worker.js').read_text()

def raw(tree):
    base=Path(tree)/'block/.build'
    return (base/'extracted.prg').read_bytes(),json.loads((base/'symbols.json').read_text())

class Oracle:
    def __init__(self,poses):
        self.p=subprocess.Popen(['node','-e',host()],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
        self.reference=self.run(*raw('play'),poses=poses)
        if 'error' in self.reference:raise RuntimeError(self.reference)
    def run(self,prg,s,**extra):
        req=dict(prg=base64.b64encode(prg).decode(),symbols=s,**extra)
        self.p.stdin.write(json.dumps(req)+'\n')
        self.p.stdin.flush()
        line=self.p.stdout.readline()
        if not line:raise RuntimeError('CPU worker exited')
        return json.loads(line)
    def close(self):
        self.p.stdin.close()
        assert self.p.wait(timeout=10)==0

def pycheck(tree,poses,results):
    from machine import Native
    from hashlib import sha256
    b=Native(tree)
    c,m,s=b.cpu,b.m,b.s
    for n,state in enumerate(poses):
        for k,v in state.items():m[s[k]]=v
        start=c.processorCycles
        c.step()
        b.until(s['geometry'])
        g=c.processorCycles
        b.until(s['roadpaint'])
        assert c.processorCycles-g==results['times'][n][2]
        t=c.processorCycles
        b.until(s['actors'])
        road=c.processorCycles-t
        b.until(s['mainloop'])
        dt=c.processorCycles-start
        digest=sha256(b.framepic().convert('RGBA').tobytes()).hexdigest()
        assert [dt,road]==results['times'][n][:2],(tree,n,dt,road,results['times'][n])
        assert digest==results['hashes'][n],(tree,n,'pixel mismatch between CPU hosts')
