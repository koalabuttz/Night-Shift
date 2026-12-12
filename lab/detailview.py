"""Reconstruct the same view from both disks and check every dot after scaling."""
import csv, os, sys
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
out=Path(sys.argv[1] if len(sys.argv)>1 else 'exports')
out.mkdir(exist_ok=True,parents=True)
h=66
plate=Image.new('RGB',(960,2*(600+h)),'#100f1e')
d=ImageDraw.Draw(plate)
fonts=Path(os.environ.get('FONTDIR','/usr/share/fonts/truetype/dejavu'))
title=ImageFont.truetype(str(fonts/'DejaVuSansMono-Bold.ttf'),28)
light=ImageFont.truetype(str(fonts/'DejaVuSansMono.ttf'),23)
pose=[]
for j,(name,build,stage,ink) in enumerate([('avenue','AVENUE','BEFORE','#c6bad8'),('fine','NORTH QUAY','AFTER','#82e3db')]):
    path=Path('frames')/name
    r=list(csv.DictReader((path/'drive.csv').open()))[40]
    pose.append({k:v for k,v in r.items() if k!='cycles'})
    y=j*(h+600)
    d.rectangle((24,y+21,33,y+43),fill=ink)
    d.text((52,y+h//2),build,fill='#fffaff',font=title,anchor='lm')
    d.text((936,y+h//2),stage,fill=ink,font=light,anchor='rm')
    frame=Image.open(path/'040.png').convert('RGB')
    plate.paste(frame.resize((960,600),Image.Resampling.NEAREST),(0,y+h))
    assert plate.crop((0,y+h,960,y+h+600)).resize((320,200),Image.Resampling.NEAREST).tobytes()==frame.tobytes()
assert pose[0]==pose[1]
plate.save(out/'Night-Shift-North-Quay-Detail.png')
print('Verified both captures at sample 41 / 122',pose[0])
