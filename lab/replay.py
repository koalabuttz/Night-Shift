from machine import Native
from drive import route
from preview import PALETTE
from PIL import Image
from pathlib import Path
from statistics import mean
import csv
def lap(version):
 b=Native(version)
 m,c,s=b.m,b.cpu,b.s
 m[s['rate']]=50
 out=[]; rows=[]
 pal=Image.new('P',(1,1));pal.putpalette(bytes.fromhex(PALETTE))
 for i,button in enumerate(route()):
    m.joy=255^button
    for j in range(2):
        c.irq()
        assert c.pc==s['irq']
        b.until(s['mainloop'])
    assert b.read('ticks')+256*b.read('clockH')==i+1
    if i%5!=4:continue
    t=c.processorCycles
    c.step(); b.until(s['mainloop'])
    a=c.processorCycles-t
    img=b.framepic().quantize(palette=pal,dither=Image.Dither.NONE)
    out.append(img.resize((960,600),Image.Resampling.NEAREST))
    row={k:b.read(k) for k in ('px','py','yaw','cyaw','driving','speed','ticks','camx','camy','angle','eye','copx','copyy','copdir','visibleN','outcount','seenN','walkN')}
    assert row['outcount']<=8 and row['visibleN']==len(b.walkers())
    row.update(t=i+1,joystick=button,cycles=a)
    rows.append(row)
 with open(f'results/{version}-lap.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print(version,len(out),rows[-1],round(mean(r['cycles'] for r in rows)),max(r['cycles'] for r in rows),flush=True)
 if version=='fine':
    out[0].save('results/drive.gif',save_all=True,append_images=out[1:],duration=200,loop=0,optimize=False,disposal=1)
    thumb=Image.new('RGB',(960,800))
    for j,v in enumerate(out[::6][:12]):thumb.paste(v.resize((320,200),Image.Resampling.NEAREST),(j%3*320,j//3*200))
    thumb.save('frames/lap.png')
if __name__=='__main__':
 for name in ('fine','play'):lap(name)
