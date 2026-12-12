"""Controlled CPU comparison for Night Shift v5, using py65 with injected poses."""
import sys, json, hashlib
from pathlib import Path
from py65.devices.mpu6502 import MPU
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'joy/block'))
from disk import extract
class Build:
    def __init__(self,name):
        self.s=s=json.loads((ROOT/name/'block/.build/symbols.json').read_text())
        self.m=m=bytearray(65536)
        self.disk=(ROOT/name/'output/game/night-shift-v5.d64').read_bytes()
        prg=extract(self.disk)
        self.length=len(prg)
        address=int.from_bytes(prg[:2],'little')
        m[address:address+len(prg)-2]=prg[2:]
        self.cpu=c=MPU(memory=m,pc=0x080d)
        self.until(s['mainloop'],2000000)
    def read(self,k):return self.m[self.s[k]]
    def until(self,pc,limit=225000):
        c=self.cpu
        for _ in range(limit):
            if c.pc==pc:return
            c.step()
        raise RuntimeError(f'no return to {pc:04x}, stopped at {c.pc:04x}')
