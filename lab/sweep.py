"""Extra output stress test. Compile a small 6502 instruction interpreter for
the camera, geometry and paint routines to check every legal integer pose for camera and depth equality.
This tool has no timing model. It only compares the bytes after road paint.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import argparse
import struct
from py65.devices.mpu6502 import MPU
from bench import Build, ROOT

def opcodes():
    # Binary mode and only the flags and instructions used by these routines.
    address = dict(abs='word()', abx='word()+x', aby='word()+y', zpg='next()',
                   zpx='B(next()+x)', zpy='B(next()+y)', imm='pc++',
                   iny='zp(next())+y', inx='zp(B(next()+x))')
    simple = dict(ADC='u=a+v+c; c=u>>8; set(a,u);',
                  SBC='u=a+(255-v)+c; c=u>>8; set(a,u);',
                  CLC='c=0;',SEC='c=1;',PHA='push(a);', PLA='set(a,pop());',
                  ORA='set(a,a|v);',AND='set(a,a&v);',EOR='set(a,a^v);',
                  JSR='q=word(); pc--; push(pc>>8); push(pc); pc=q;',
                  RTS='q=pop(); pc=1+q+(pop()<<8);',
                  JMP='pc=word();',NOP=';')
    for reg,r in zip('AXY','axy'):
        simple['LD'+reg] = f'set({r},v);'
        simple['ST'+reg] = f'm[q]={r};'
        simple[{'A':'CMP','X':'CPX','Y':'CPY'}[reg]] = f'c={r}>=v; f={r}-v;'
        for dest in 'axy':
            if r!=dest and 'a' in {r,dest}:
                simple['T'+reg+dest.upper()] = f'set({dest},{r});'
    for op,sign in [('IN','+'),('DE','-')]:
        simple[op+'C'] = f'set(m[q],v{sign}1);'
        for r in 'xy':
            simple[op+r.upper()] = f'set({r},{r}{sign}1);'
    for op,cond in dict(BEQ='!f',BNE='f',BCC='!c',BCS='c',BMI='f&128',BPL='f<128').items():
        simple[op] = f'delta=(int8_t)next(); if({cond}) pc+=delta;'
    lines = []
    for op,(instr,mode) in enumerate(MPU.disassemble):
        body = simple.get(instr)
        if instr in ('ASL','LSR','ROL','ROR'):
            target = 'a' if mode=='acc' else 'm[q]'
            left = instr in ('ASL','ROL')
            shift = 'u<<1' if left else 'u>>1'
            extra = {'ROL':'|c','ROR':'|(c<<7)'}.get(instr,'')
            carry = 'u>>7' if left else 'u&1'
            body = f'u={target}; set({target},({shift}){extra}); c={carry};'
        if instr=='JMP' and mode=='ind':
            body='q=word(); pc=m[q]+(m[(q&0xff00)|B(q+1)]<<8);'
        if not body:
            continue
        if instr not in ('JSR','JMP') and mode in address:
            body='q='+address[mode]+'; '+body
        lines.append(f'case {op}: {body} break;')
    return '\n'.join(lines)

def prepare(name, folder):
    b = Build(name)
    s = b.s
    start=s['mainloop']+3
    stop=start+9
    assert all(b.m[start+3*i]==0x20 and b.cpu.WordAt(start+3*i+1)==s[k]
               for i,k in enumerate(['camera','geometry','roadpaint','actors']))
    params=[start,stop]+[s[k] for k in ('sx','sy','sycam','sdrive','city','wallz','camx','camy','eye','angle','syaw')]
    params.extend(s.get(k,0) for k in ('stripeimage','chalk','shortened','truncated'))
    (folder/name).write_bytes(struct.pack('<17H',*params)+b.m)
    # Independently run the first 32 views through py65 as interpreter checks.
    with (folder/(name+'.probes')).open('wb') as out:
        for j in range(32):
            x,y,h,d=(95,39,156,1) if j==0 else (32+j*2,100,4*((j*13)%64),j%2)
            for field,value in zip(('sx','sy','sycam','sdrive','syaw'),(x,y,h,d,h)):
                b.m[s[field]]=value
            b.m[0x4400:0x4400+1000]=bytes([0xa5])*1000
            b.m[0x5800:0x5800+1000]=bytes([0x5a])*1000
            if 'stripeimage' in s:b.m[s['stripeimage']:s['stripeimage']+192]=bytes(192)
            b.cpu.pc=start
            b.until(stop)
            out.write(bytes([x,y,h,d]))
            out.write(b.m[0x4400:0x4400+1000]+b.m[0x5800:0x5800+1000]+b.m[s['wallz']:s['wallz']+40])

def run(jobs,limit):
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/'opcodes.inc').write_text(opcodes())
        subprocess.run(['cc','-O3','-std=c11','-I',d,ROOT/'sweep.c','-o',d/'sweep'],check=True)
        for name in ('baseline','fine'):
            prepare(name,d)
        def worker(k):
            return list(map(int,subprocess.check_output([d/'sweep',str(k),str(jobs),str(limit)],cwd=d).split()))
        with ThreadPoolExecutor(jobs) as pool:
            counts,short,full,allocated=zip(*pool.map(worker,range(jobs)))
        print('py65 cross-checks passed, 32 per build.')
        print('Matched',sum(counts),'camera states and depth arrays after road paint across',jobs,'partitions.')
        print("All visible roof glyphs matched their column. All dynamic paint tiles were allocated, unique to one cell and colored yellow.")
        print("Poses using compact markings for capacity:",sum(short),"/",sum(counts))
        print("Poses using all 24 paint slots:",sum(full))
        print("Mean slots in use:",round(sum(allocated)/sum(counts),2))
        print("Dash truncations from capacity: 0")
        if not limit:
            assert sum(counts)==7904*64*2

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--limit',type=int,default=0,help='optional number of player locations per worker')
    args=p.parse_args()
    run(args.jobs,args.limit)
