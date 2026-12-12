"""Side-by-side game output, with native sprite frames on a dark swatch."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from preview import PALETTE
import numpy as np
import subprocess
subprocess.run(['node','crossing.js'],check=True)
frames=np.memmap('compare.rgba',dtype='uint8',mode='r',shape=(128,2,200,320,4))
sheet=Path('sprites.bin').read_bytes()
colors=[tuple(bytes.fromhex(c)) for c in PALETTE.split()]
ink='#f6f2fa';mint='#8af3d5';ink2='#b7b3d3';gold='#ffed93';bg='#0d0b1a'
def f(h):return ImageFont.truetype('DejaVuSansMono-Bold.ttf',h)
def sprite(v,pointer,color):
    addr=v*0x2800+pointer*64
    data=np.frombuffer(sheet[addr:addr+63],dtype='uint8').reshape(21,3,1)
    p=(data>>np.arange(6,-1,-2)&3).reshape(21,12)
    swatch=np.array([(27,23,51),colors[0],colors[color],colors[1]],np.uint8)
    return Image.fromarray(swatch[p]).resize((144,126),0)
def render(pos):
    page=Image.new('RGB',(1316,68+400+26+126+44),bg)
    d=ImageDraw.Draw(page)
    for k,name in enumerate(['JOYRIDE','FOOTWORK']):
        x=12+k*652
        color=[ink2,mint][k]
        d.rectangle((x+4,27,x+15,38),fill=color)
        d.text((x+30,15),name,font=f(28),fill=color)
        d.text((x+624,24),['ORIGINAL','NEW WALK CYCLES'][k],font=f(16),fill=ink2,anchor='ra')
        im=Image.fromarray(frames[pos,k]).convert('RGB').resize((640,400),0)
        page.paste(im,(x,62))
        for n,tag in enumerate(['DRIVER','FRONT','PROFILE','BACK']):
            phase=(pos//4+[0,1,0,2][n])%4
            old=0x98+phase%2
            new=[0x48,0x60,0x68,0x64][n]+phase
            page.paste(sprite(k,[old,new][k],[3,10,7,13][n]),(x+8+n*160,486))
            d.text((x+80+n*160,622),tag,font=f(16),fill=ink2,anchor='ma')
    return page
out=Path('Night-Shift-Footwork-People')
pic=render(18)
pic.save(out.with_suffix('.png'))
pal=pic.quantize(colors=128,dither=Image.Dither.NONE)
# Use the exact 16 game colours on every frame, including uncommon outfits.
pp=pal.getpalette()[:384]+list(bytes.fromhex(PALETTE))
pal.putpalette(pp)
gif=[render(i).quantize(palette=pal,dither=Image.Dither.NONE) for i in range(0,128,2)]
gif[0].save(out.with_suffix('.gif'),save_all=True,append_images=gif[1:],loop=0,duration=80,disposal=1,optimize=False)
del frames
for p in ['sprites.bin','compare.rgba']:Path(p).unlink()
