"""Check the shipped ray and collision routines against a half-cell reference map."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / '.build'), str(ROOT)]
from disk import extract
from py65.devices.mpu6502 import MPU

symbols = json.loads((ROOT / '.build/symbols.json').read_text())
memory = bytearray(65536)
program = extract((ROOT.parent / 'output/game/night-shift-v5.d64').read_bytes())
load_address = int.from_bytes(program[:2], 'little')
memory[load_address:load_address + len(program) - 2] = program[2:]
cpu = MPU(memory=memory, pc=0x080d)
for _ in range(2_000_000):
    if cpu.pc == symbols['start']:
        break
    cpu.step()
else:
    raise AssertionError('disk loader never reached the game')
city = memory[symbols['city']:symbols['city'] + 256]

def material(x, y):
    if x >= 116 and 40 <= y < 64:
        return 6
    return city[16 * (y // 8) + x // 8]

def run_until(target):
    for _ in range(600):
        if cpu.pc == target:
            return
        cpu.step()
    raise AssertionError(hex(cpu.pc))

for x in range(108, 122):
    for y in range(36, 68):
        for routine in ('cell_sim', 'cell_view'):
            cpu.a, cpu.x, cpu.pc = x, y, symbols[routine]
            cpu.sp = 0xff
            cpu.stPushWord(0x6ff)
            run_until(0x700)
            assert bool(cpu.a) == bool(material(x, y)), (routine, x, y, cpu.a)
            if routine == 'cell_view' and cpu.a == 0:
                assert cpu.x == (y // 8) * 16 + x // 8

def reference(x, y, vx, vy):
    # Walk four-unit half-cells, with the same y-first equality convention as
    # the game. No special case for the recess is needed in the reference ray.
    ix, iy = x // 4, y // 4
    sgx, sgy = (1 if vx >= 0 else -1), (1 if vy >= 0 else -1)
    gx = 4-x%4 if sgx>0 else x%4
    gy = 4-y%4 if sgy>0 else y%4
    while True:
        if vx == 0 or (vy != 0 and gy * abs(vx) <= gx * abs(vy)):
            iy += sgy
            axis, gap = 1, gy
            gy += 4
        else:
            ix += sgx
            axis, gap = 0, gx
            gx += 4
        mat = material(4*ix, 4*iy)
        if mat:
            return axis, gap, mat

def read(key): return memory[symbols[key]]

poses = [(x,y) for x in (89,96,101,108,111,112,114,115) for y in (32,39,40,41,47,50,55,58,62,63,64,65,72) if not material(x, y)]
faces = set()
for x, y in poses:
    cell = (y // 8) * 16 + x // 8
    for heading in range(256):
        # Cover all visibility bins and both ends of the lens.
        col = (heading + x + y) % 40
        off = memory[symbols['rayoff']+col]
        data = dict(camx=x, camy=y, camcell=cell, cellid=memory[symbols['openindex']+cell], column=col, angle=(heading-off)&255)
        for var, value in data.items():
            memory[symbols[var]] = value
        cpu.pc=symbols['nextcol']
        run_until(symbols['havewallbay'])
        vx=read('ax')*(1 if read('stepx')<128 else -1)
        vy=read('ay')*(1 if read('stepy')==16 else -1)
        expected=reference(x,y,vx,vy)
        actual=(read('side'), read('wallgap'), read('mat'))
        if actual[2] in (6,7,8):
            faces.add(actual[2])
        # The two exposed sides carry special shade IDs but the same solids.
        assert (*actual[:2], {7:2,8:1}.get(actual[2],actual[2])) == expected, (x,y,heading,actual,expected)
assert faces == {6,7,8}
print(f'{len(poses)*256:,} ray comparisons, both shop returns, and 896 camera/player collision probes passed.')
