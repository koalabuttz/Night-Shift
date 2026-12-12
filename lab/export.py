"""Pack exact in-game screen reconstructions into a GIF and a comparison clip."""
import csv
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from preview import PALETTE
from sys import argv
import os

root=Path(argv[1] if len(argv)>1 else 'exports')
root.mkdir(parents=True,exist_ok=True)
sets=['avenue','fine']
views=[sorted(Path('frames',name).glob('*.png')) for name in sets]
data=[list(csv.DictReader(open(Path('frames',name,'drive.csv')))) for name in sets]
assert len(views[0])==len(views[1])==len(data[0])==len(data[1])==122
for a,b in zip(*data):
    assert {k:v for k,v in a.items() if k!='cycles'}=={k:v for k,v in b.items() if k!='cycles'}
palette=Image.new('P',(16,1))
palette.putpalette(bytes.fromhex(PALETTE))
def scaled(file):
    return Image.open(file).convert('RGB').resize((960,600),Image.Resampling.NEAREST)
def indexed(file):
    original=Image.open(file).convert('RGB')
    img=original.quantize(palette=palette,dither=Image.Dither.NONE)
    assert img.convert('RGB').tobytes()==original.tobytes()
    return img.resize((960,600),Image.Resampling.NEAREST)
frames=[indexed(file) for file in views[1][31:57]]
gif=root/'Night-Shift-North-Quay.gif'
frames[0].save(gif,save_all=True,append_images=frames[1:],loop=0,duration=180,disposal=1,optimize=False)
# Adjacent identical frames may coalesce in GIF. Verify the decoded sequence
# including the duration of each hold against the original native pixels.
with Image.open(gif) as f:
    index=0
    for j in range(f.n_frames):
        f.seek(j)
        for q in range(f.info['duration']//180):
            assert f.convert('RGB').tobytes()==frames[index].convert('RGB').tobytes()
            index+=1
    assert index==len(frames)==26
print('GIF raster and durations verified')
if '--gif-only' in argv:raise SystemExit
fontdir=Path(os.environ.get('FONTDIR','/usr/share/fonts/truetype/dejavu'))
head=ImageFont.truetype(str(fontdir/'DejaVuSansMono-Bold.ttf'),30)
small=ImageFont.truetype(str(fontdir/'DejaVuSansMono.ttf'),21)
base=Image.new('RGB',(1920,740),'#0d0d19')
pen=ImageDraw.Draw(base)
for x,name,tag,c in [(0,'AVENUE','BEFORE','#9ea7c7'),(960,'NORTH QUAY','AFTER','#75cec8')]:
    pen.rectangle([x+32,24,x+42,45],fill=c)
    pen.text((x+60,35),name,font=head,fill='#f7f5fe',anchor='lm')
    pen.text((x+924,36),tag,font=small,fill=c,anchor='rm')
    pen.line((x,68,x+959,68),fill=c,width=2)
pen.text((32,703),'NIGHT SHIFT   /   COMMODORE 64',font=small,fill='#e9d9ec',anchor='lm')
pen.text((960,703),'SAME JOYSTICK INPUT',font=small,fill='#b7b0cc',anchor='mm')
pen.text((1888,703),'RAM PREVIEW',font=small,fill='#b7b0cc',anchor='rm')
clip=root/'Night-Shift-North-Quay-Comparison.mp4'
with subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1920x740',
                       '-r','25','-i','pipe:0','-an','-vf','fps=25','-pix_fmt','yuv420p','-c:v','libx264',
                       '-threads','4','-crf','13','-preset','fast','-movflags','+faststart',str(clip)],
                       stdin=subprocess.PIPE) as ff:
    for n,i in enumerate(list(range(31,57))+list(range(122))):
        l,r=views[0][i],views[1][i]
        im=base.copy()
        im.paste(scaled(l),(0,70))
        im.paste(scaled(r),(960,70))
        bar=ImageDraw.Draw(im)
        if n<26:
            bar.rectangle((607,682,1303,735),fill='#0d0d19')
            bar.text((960,703),'NORTH QUAY   /   SLOW REPLAY',font=small,fill='#f7d9ab',anchor='mm')
        bar.rectangle((0,670,((n+1)*1920//26 if n<26 else (i+1)*1920//122),673),fill='#ee8cae')
        if n==66:im.save('results/comparison.png')
        data=im.tobytes()
        for j in range(5 if n<26 else 3):ff.stdin.write(data)
    ff.stdin.close()
    assert ff.wait()==0
print('Wrote',clip)
