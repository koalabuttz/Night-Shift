"""Exercise the native clock owners at arbitrary slots and across tick wrap."""
from pathlib import Path
from machine import Native
from py65.devices.mpu6502 import MPU


def unpack():
    game = Path('tempo/block/.build')
    prg = (game / 'extracted.prg').read_bytes()
    image = (game / 'image.bin').read_bytes()
    cpu = MPU(memory=bytearray(65536), pc=0x80d)
    cpu.memory[0x801:0x801+len(prg)-2] = prg[2:]
    for _ in range(2_000_000):
        if cpu.pc == 0x1000:
            break
        cpu.step()
    assert cpu.pc == 0x1000
    assert cpu.memory[0x1000:0x1000+len(image)] == image
    print('Verified unpacked runtime image', len(image), 'bytes')


def clocks():
    b = Native('tempo')
    m, s = b.m, b.s
    role = s['tempoRole']
    m[s['tempoEnabled']+1] = 1
    m[s['ride']] = 255
    m[s['driving']] = 0
    m[s['waitsteps']] = 0
    pages = [0x43f8, 0x47f8]
    count = 0
    for slot in range(8):
        for mask, base in ((1, 148), (1, 150), (3, 96), (3, 108)):
            for phase in range(mask+1):
                for delta in range(1, 5):
                    m[role:role+8] = bytes(8)
                    m[role+slot] = mask
                    original = bytearray([0xbb]*8)
                    original[slot] = base+phase
                    for page in pages:
                        m[page:page+8] = original
                    m[s['ticks']] = 0
                    m[s['tempoPrev']+1] = 64-delta
                    b.call('tempoTick')
                    original[slot] = base+((phase+delta) & mask)
                    assert all(m[page:page+8] == original for page in pages)
                    count += 1
        m[role:role+8] = bytes(8)
        m[role+slot] = 64
        for tick in range(0, 16, 4):
            m[s['ticks']] = tick
            for speed in (0, 3):
                m[s['speed']] = speed
                b.call('tempoTick')
                assert all(m[p+slot] == 72+(tick//4 if speed else 0) for p in pages)
                count += 1
        if slot == 7:
            continue
        m[role+slot] = 0x8e
        for tick in (0, 4):
            for heat in (0, 2):
                m.io[39:47] = bytes([7])*8
                m[s['ticks']], m[s['wanted']] = tick, heat
                b.call('tempoTick')
                expected = bytearray([7])*8
                expected[slot:slot+2] = bytes([2 if heat and tick else 14])*2
                assert m.io[39:47] == expected
                count += 1
    m[role:role+8] = bytes(8)
    m[s['tempoCarID']+1] = m[s['ride']] = 1
    for page in (0x4000, 0x4400):
        m[s['tempoStore']+2] = page >> 8
        for speed in range(-3, 8):
            m[0x4000:0x400a] = m[0x4400:0x440a] = bytes([0xee])*10
            m[s['speed']] = speed & 255
            b.call('tempoTick')
            for j in range(2, 9):
                lit = j-1 <= abs(speed)
                assert m[page+j] == s['dashrev' if lit else 'dashempty']
                assert m.io[2048+j] == ((7 if j>=7 else 3) if lit else 6)
            assert m[page+1] == m[page+9] == 0xee
            assert m[(page^1024)+2:(page^1024)+9] == bytes([0xee])*7
            count += 1
    b.call('pulseOff')
    m[s['speed']] = 0
    m[role] = 64
    before = (bytes(m[0x4000:0x4800]), bytes(m.io))
    b.call('tempoTick')
    assert before == (bytes(m[0x4000:0x4800]), bytes(m.io))
    print(count, 'layer cases plus disarmed state passed')


if __name__ == '__main__':
    unpack()
    clocks()
