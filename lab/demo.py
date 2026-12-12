"""Produce standard 35-track test disks containing one bootable PRG and one SEQ."""
from pathlib import Path
import sys
sys.path.insert(0,'north/block')
from disk import offset,extract
def make(version):
    base=Path(version+'/output/game/night-shift-v5.d64').read_bytes()
    prog=extract(base)
    seq=Path(f'results/{version}-4826.seq').read_bytes()
    assert 0<len(seq)<=254
    raw=bytearray(base)
    # Reserve one free sector and add an entry in the existing directory sector.
    track,sector=25,0
    field=offset(18,0)+4*track
    assert raw[field+1]&1 and raw[field]>0
    raw[field+1]&=254;raw[field]-=1
    entry=offset(18,1)+32
    assert not raw[entry+2]
    name=b'NSCITIZENA' if version=='fine' else b'NSCITY16KA'
    raw[entry+2:entry+5]=bytes([129,track,sector])
    raw[entry+5:entry+21]=name.ljust(16,b'\xa0')
    raw[entry+30:entry+32]=bytes([1,0])
    o=offset(track,sector)
    raw[o:o+2]=bytes([0,len(seq)+1]);raw[o+2:o+2+len(seq)]=seq
    assert len(raw)==174848 and raw[o+2:o+1+raw[o+1]]==seq
    assert raw[field]==int.from_bytes(raw[field+1:field+4],'little').bit_count()
    assert len(prog)==len(Path(version+'/block/.build/extracted.prg').read_bytes())
    return bytes(raw)
if __name__=='__main__':
    for kind,label in [('play','16K'),('fine','32K')]:
        prefix='Night-Shift-Residents-'+label
        Path(prefix+'.prg').write_bytes(Path(kind+'/block/.build/extracted.prg').read_bytes())
        Path(prefix+'.d64').write_bytes(Path(kind+'/output/game/night-shift-v5.d64').read_bytes())
        Path(prefix+'-Reunion.d64').write_bytes(make(kind))
        print('Made',label,'disk, program and Reunion disk')
