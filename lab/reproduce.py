"""Compare the v5 lookup table with forced misses on the same assembled code."""
import csv
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys

from PIL import Image
from py65.devices.mpu6502 import MPU

ARCHIVE = "66fd9e6d791d60dd3f2aa6448d110ca611f699f5f3a1f86480deff9debc0879b"
OUTPUTS = ("side", "wallgap", "mat", "wallbay", "rawdist", "depth", "wallz")
PALETTE = "000000 ffffff 813338 75cec8 8e3c97 56ac4d 2e2c9b edf171 8e5029 553800 c46c71 4a4a4a 7b7b7b a9ff9f 706deb b2b2b2"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decode(screen, memory):
    """Decode 40 x 25 character and color cells into indexed samples before sprites."""
    data = bytearray()
    common = [memory[addr] & 15 for addr in (0xd021, 0xd022, 0xd023)]
    for y in range(200):
        for x in range(40):
            i = (y // 8) * 40 + x
            code = screen[i]
            color = screen[1000+i] & 15
            bits = memory[0x4800 + code*8 + y%8]
            if color & 8:
                colors = common + [color & 7]
                for shift in (6, 4, 2, 0):
                    data.extend([colors[(bits >> shift) & 3]]*2)
            else:
                for shift in range(7, -1, -1):
                    data.append(color if (bits >> shift) & 1 else common[0])
    image = Image.frombytes("P", (320, 200), bytes(data))
    image.putpalette(bytes.fromhex(PALETTE))
    return image


def measure(base, out):
    block = base / "block"
    subprocess.run([sys.executable, "block/build.py"], cwd=base, check=True)
    # Run v5's actual checks. Reuse its exact camera fixtures and loader.
    test = runpy.run_path(str(block / "tests/storefront.py"))
    sy, mem = test["symbols"], test["memory"]
    disk = base / "output/game/night-shift-v5.d64"
    from disk import extract
    program = extract(disk.read_bytes())
    start = int.from_bytes(program[:2], "little")
    memory = bytearray(65536)
    memory[start:start+len(program)-2] = program[2:]
    cpu = MPU(memory=memory, pc=0x080d)

    def until(address, limit=2000000):
        for _ in range(limit):
            if cpu.pc == address:
                return
            cpu.step()
        raise RuntimeError(f"Step limit at {cpu.pc:#06x}")

    until(sy["start"])
    initial = bytes(memory)
    until(sy["mainloop"])
    boot = bytes(memory)
    baseptr = sy["wallcache"]
    lookup = initial[baseptr:baseptr+2048]
    assert lookup == mem[baseptr:baseptr+2048]
    cache_stats = sum(v != 0 for v in lookup)
    open_cells = test["city"].count(0)
    integer_origins = sum(not test["material"](x, y) for y in range(128) for x in range(128))
    print("Grid cells, integer origins, populated entries:", open_cells, integer_origins, cache_stats)

    def restore(snapshot, force):
        memory[:] = snapshot
        cpu.p, cpu.a, cpu.x, cpu.y, cpu.sp = 0x30, 0, 0, 0, 255
        if force:
            memory[baseptr:baseptr+2048] = bytes(2048)

    def trace(force):
        restore(initial, force)
        for x, y in test["poses"]:
            cell = 16*(y//8) + x//8
            idx = memory[sy["openindex"] + cell]
            for ray in range(256):
                col = (ray+x+y) % 40
                off = memory[sy["rayoff"]+col]
                setup = dict(camx=x, camy=y, camcell=cell, cellid=idx,
                             column=col, angle=(ray-off) & 255)
                for key, value in setup.items():
                    memory[sy[key]] = value
                cpu.pc = sy["nextcol"]
                begin = cpu.processorCycles
                until(sy["havewallbay"], 600)
                values = [memory[sy[k]] for k in OUTPUTS[:-1]]
                values.append(memory[sy["wallz"]+col])
                hit = int(lookup[128*(ray//16)+idx] != 0)
                yield [x, y, ray, col, hit, cpu.processorCycles-begin] + values

    normal = list(trace(False))
    forced = list(trace(True))
    with (out / "rays.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["camera_x", "camera_y", "ray", "column", "normally_cached",
                         "v5_cycles", "miss_cycles"] +
                        [prefix+k for prefix in ("v5_", "miss_") for k in OUTPUTS])
        for a, b in zip(normal, forced, strict=True):
            assert a[:5] == b[:5]
            writer.writerow(a[:6]+[b[5]]+a[6:]+b[6:])
    diffs = {key: sum(a[i] != b[i] for a,b in zip(normal,forced))
             for i, key in enumerate(OUTPUTS, 6)}

    def call(label):
        cpu.sp = 255
        cpu.stPushWord(0x6ff)
        cpu.pc = sy[label]
        until(0x700, 150000)

    # This case was selected after inspecting disagreements. It is illustrative.
    def view(force, name):
        restore(boot, force)
        for k,v in dict(sx=95, sy=39, sycam=156, sdrive=1).items():
            memory[sy[k]]=v
        call("camera")
        assert (memory[sy["camx"]], memory[sy["camy"]]) == (101,47)
        call("geometry")
        data = bytes(memory[0x4400:0x4400+1000] + memory[0x5800:0x5800+1000] +
                     memory[0x5350:0x5350+40])
        (out / (name+".bin")).write_bytes(data)
        image = decode(data, memory)
        image.save(out / (name+".png"))
        return data, image.tobytes()

    a, da = view(False, "v5")
    b, db = view(True, "forced-miss")
    summary = dict(original_archive_sha256=ARCHIVE, disk_sha256=sha(disk),
                   open_cells=open_cells, integer_origins=integer_origins,
                   populated_entries=cache_stats, addressable_bins=open_cells*16,
                   samples=len(normal), cached_samples=sum(a[4] for a in normal),
                   nominal_cycles=[sum(a[5] for a in t) for t in (normal,forced)],
                   differences=diffs, example=dict(
                    changed_cells=[[i%40,i//40] for i in range(1000)
                                   if a[i]!=b[i] or a[i+1000]!=b[i+1000]],
                    different_depths=sum(x!=y for x,y in zip(a[2000:], b[2000:])),
                    different_color_indices=sum(x!=y for x,y in zip(da,db))))
    (out / "summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    output = Path("results")
    output.mkdir(exist_ok=True)
    measure(Path("baseline").resolve(), output)
