"""Compare nearest-neighbor crops of matching frames. No filters, retouching or color remapping."""
from pathlib import Path
from sys import argv
from PIL import Image, ImageDraw, ImageFont
import os
root=Path(argv[1] if len(argv)>1 else 'exports')
root.mkdir(parents=True,exist_ok=True)
fontdir=Path(os.environ.get('FONTDIR','/usr/share/fonts/truetype/dejavu'))
def font(n,bold=False):
    return ImageFont.truetype(str(fontdir/('DejaVuSansMono'+('-Bold' if bold else '')+'.ttf')),n)
h=font(32,True)
normal=font(21)
sub=font(20,True)
rows=[(0,0,0,144,'01','Hotel windows and roofline'),(34,138,0,104,'02','Corner façades'),(0,100,80,64,'03','Headlights on wet asphalt')]
scale=5
w=120*scale
space=24
bg='#10101b'
fg='#f1edf9'
muted='#c3bdd8'
pink='#ee92b0'
aqua='#75cec8'
img=Image.new('RGB',(2*w+3*space,110+sum(66+scale*q[3] for q in rows)+64),bg)
draw=ImageDraw.Draw(img)
for j,(title,tag,tone) in enumerate([('AFTERGLOW','BEFORE','#a5b2d6'),('PRISM','AFTER',aqua)]):
    x=space+j*(space+w)
    draw.text((x,53),title,font=h,fill=fg,anchor='lm')
    draw.text((x+w,53),tag,font=normal,fill=tone,anchor='rm')
    draw.line([x,92,x+w-1,92],fill=tone,width=4)
y=104
for fr,u,v,n,idx,label in rows:
    draw.text((space,y+31),idx,font=sub,fill=pink,anchor='lm')
    draw.text((space+48,y+30),label,font=normal,fill=fg,anchor='lm')
    draw.text((img.width-space,y+30),f'FRAME {fr+1:03d}',font=normal,fill=muted,anchor='rm')
    y+=62
    for j,name in enumerate(['glow','fine']):
        crop=Image.open(Path('frames')/name/f'{fr:03d}.png').crop((u,v,u+120,v+n))
        img.paste(crop.resize((w,n*scale),Image.Resampling.NEAREST),(space+j*(space+w),y))
    y+=n*scale+4
draw.text((space,y+30),'NIGHT SHIFT   /   COMMODORE 64',font=normal,fill=muted,anchor='lm')
draw.text((img.width-space,y+30),'MATCHED CROPS   /   5×',font=normal,fill=aqua,anchor='rm')
img.save(root/'Night-Shift-Prism-Detail.png')
