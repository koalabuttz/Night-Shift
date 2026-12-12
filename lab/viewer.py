"""Package the two native drive captures and a controlled steering study for offline viewing."""
from preview import Image,Build,display,PALETTE
import csv
import sys,base64,io,json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

def atlas(build):
    palette=Image.new('P',(16,1))
    palette.putpalette(bytes.fromhex(PALETTE))
    sheet=Image.new('P',(320*12,200*12))
    sheet.putpalette(bytes.fromhex(PALETTE))
    b=Build(build)
    def add(img,i):
        packed=img.quantize(palette=palette,dither=Image.Dither.NONE)
        assert packed.convert('RGB').tobytes()==img.tobytes()
        sheet.paste(packed,(i%12*320,i//12*200))
    for i in range(122):
        add(Image.open(Path('frames')/build/f'{i:03d}.png'),i)
    for i,yaw in enumerate(range(-40,41,4)):
        for k,v in dict(px=97,py=34,yaw=yaw%256,cyaw=0,driving=1,ticks=3,copx=92,copyy=82,copdir=128).items():
            b.m[b.s[k]]=v
        b.cpu.step()
        b.until(b.s['mainloop'])
        assert (b.read('camx'),b.read('camy'),b.read('angle'))==(97,24,0)
        add(display(b),122+i)
    buf=io.BytesIO()
    sheet.save(buf,format='PNG',bits=4)
    return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()

if __name__=='__main__':
    root=Path(sys.argv[1] if len(sys.argv)>1 else 'exports')
    root.mkdir(parents=True,exist_ok=True)
    names=['avenue','fine']
    a,b=[list(csv.DictReader(open(Path('frames')/k/'drive.csv'))) for k in names]
    assert len(a)==len(b)==122
    assert all(all(x[k]==y[k] for k in x if k!='cycles') for x,y in zip(a,b))
    with ProcessPoolExecutor(2) as ex:
        data=list(ex.map(atlas,names))
    html=Path('viewer.template').read_text().replace('/*DATA*/',json.dumps(data))
    (root/'Night-Shift-North-Quay.html').write_text(html)
