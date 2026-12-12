import re,sys
from functools import lru_cache
@lru_cache(maxsize=32768)
def expression(s):
    return compile(re.sub(r'\$([0-9a-fA-F]+)',r'0x\1',s),'<trusted game asm>','eval')

from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'.build'))
from py65.devices.mpu6502 import MPU
OP={(a,b):i for i,(a,b) in enumerate(MPU.disassemble) if a!='???'}
BR=set('BEQ BNE BCC BCS BMI BPL BVC BVS'.split())
def assemble(src,assets,defs):
    sym=dict(defs); order=[]; mem=bytearray(65536); used=set()
    def val(s,soft=False):
        s=s.strip();lo=s.startswith('<');hi=s.startswith('>')
        if lo or hi:s=s[1:]
        s=expression(s)
        try:v=eval(s,{'__builtins__':{}},sym)
        except NameError:
            if soft:return 0x8000
            raise
        return (v&255 if lo else (v>>8)&255 if hi else v)
    for passno in range(2):
        pc=0x801
        for no,line in enumerate(src.splitlines()):
            line=line.split(';')[0].strip()
            if not line:continue
            try:
                b=[]
                if ':' in line:
                    tag,line=line.split(':',1);tag=tag.strip()
                    if passno==0:
                        assert tag not in sym,tag;sym[tag]=pc
                    else:assert sym[tag]==pc,(tag,sym[tag],pc)
                    line=line.strip()
                if not line:continue
                parts=line.split(None,1);opc=parts[0].upper();s=parts[1] if len(parts)>1 else ''
                if opc=='.ORG':pc=val(s);continue
                if opc=='.ALIGN':pc=(pc+val(s)-1)//val(s)*val(s);continue
                if opc=='.ASSET':b=assets[s]
                elif opc=='.BYTE': b=[val(v,not passno)&255 for v in s.split(',')]
                elif opc=='.WORD':
                    for v in s.split(','):
                        n=val(v,not passno);b.extend((n&255,n>>8&255))
                else:
                    if opc in BR: mode='rel'
                    elif not s:mode='imp' if (opc,'imp') in OP else 'acc'
                    elif s=='a':mode='acc'
                    elif s.startswith('#'): mode='imm';s=s[1:]
                    elif s.startswith('(') and s.endswith('),y'): mode='iny';s=s[1:-3]
                    elif s.startswith('('):mode='ind';s=s[1:-1]
                    else:
                        idx=s[-2:] if s.endswith((',x',',y')) else ''
                        if idx:s=s[:-2]
                        k=val(s,True);mode=({'':'zpg',',x':'zpx',',y':'zpy'} if (0<=k<256 and opc not in ('JMP','JSR')) else {'':'abs',',x':'abx',',y':'aby'})[idx]
                        if (opc,mode) not in OP:mode={'zpy':'aby','zpx':'abx'}.get(mode,mode)
                    b=[OP[opc,mode]]
                    if mode not in ('imp','acc'):
                        n=val(s,not passno)
                        if mode=='rel':
                            n=n-pc-2
                            if passno:assert -128<=n<=127,(line,n)
                        b.append(n&255)
                        if mode in ('abs','abx','aby','ind'):b.append(n>>8&255)
                if passno:
                    for j,v in enumerate(b):
                        assert pc+j not in used,hex(pc+j)
                        used.add(pc+j);mem[pc+j]=v
                pc+=len(b)
            except Exception as e:raise RuntimeError((no+1,hex(pc),line,e)) from e
    return mem,sym,max(used)+1
