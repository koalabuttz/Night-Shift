"""Plot each completed render at its simulated time on a shared 50 Hz timeline.
Run timing_irq.py and video.js/video.py first. Sound is the synthetic tour mix.
"""
from bisect import bisect_right
from pathlib import Path
import json
import subprocess
from PIL import Image, ImageDraw, ImageFont
from timing_irq import buttons
from cadence import stats

W,H=1352,562
root=Path('/usr/share/fonts/truetype/dejavu')
def font(face,size):
    return ImageFont.truetype(str(root/('DejaVuSans'+face+'.ttf')),size)
title=font('-Bold',28)
sub=font('Mono-Bold',18)
count=font('Mono-Bold',21)
regular=font('Mono',18)
paper='#fff6eb'
dim='#b8b1d1'
mint='#86f1d6'
coral='#ff94a1'
canvas=Image.new('RGB',(W,H),'#0c0a17')
draw=ImageDraw.Draw(canvas)
draw.text((26,26),'NIGHT SHIFT',font=title,fill=paper,anchor='lm')
draw.text((257,27),'NORTH QUAY   /   TAXI RUN',font=sub,fill=dim,anchor='lm')
draw.text((W-26,27),'CPU SIMULATION    19,700 CYCLES PER IRQ',font=sub,fill=dim,anchor='rm')
draw.line((26,53,W-26,53),fill='#393452',width=2)
duration=40*len(buttons)
records=[]
for x,key,caption,color in [(26,'play','SWEEP',coral),(686,'joy','COAST',mint)]:
    times=json.loads(Path('proof/'+key+'-ms.json').read_text())
    buf=Path(key+'-frames.rgb').read_bytes()
    stride=320*200*3
    assert len(buf)==len(times)*stride
    frames=[Image.new('RGB',(640,400))]
    for j in range(len(times)):
        img=Image.frombytes('RGB',(320,200),buf[j*stride:(j+1)*stride])
        frames.append(img.resize((640,400),Image.Resampling.NEAREST))
    rows,leg,full,seconds=stats(key,19700)
    assert len(rows)==len(times)
    reuse=[0]
    for row in rows:reuse.append(reuse[-1]+int(row['cached']))
    records.append((x,color,times,frames,reuse,full,seconds))
    draw.rectangle((x,71,x+6,89),fill=color)
    draw.text((x+17,80),caption,font=count,fill=color,anchor='lm')
    draw.rectangle((x-1,103,x+640,504),outline='#443b60')
rate=50
cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
     '-r',str(rate),'-i','-','-i','sound.wav','-c:a','aac','-b:a','128k','-vcodec','libx264',
     '-preset','fast','-crf','15','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart',
     'Night-Shift-Coast-Compare.mp4']
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as video:
    for ms in range(0,duration+3000,1000//rate):
        out=canvas.copy()
        draw=ImageDraw.Draw(out)
        for x,color,times,frames,reuse,full,seconds in records:
            n=bisect_right(times,ms)
            out.paste(frames[n],(x,104))
            if ms<duration:
                draw.text((x+640,80),f'{n-reuse[n]:3} STREET DRAWS   {reuse[n]:2} REUSES',font=count,fill=paper,anchor='rm')
            else:
                draw.text((x+640,80),f'{full:2} STREET DRAWS    {full/seconds:.2f} Hz',font=count,fill=color,anchor='rm')
        if ms>=duration:
            draw.text((W//2,532),'TAXI LEG    /    12.56 SECONDS    /    FULL STREET DRAWS ONLY',font=count,fill=paper,anchor='mm')
        else:
            draw.text((26,532),'SAME JOYSTICK INPUT',font=sub,fill=dim,anchor='lm')
            draw.rectangle((273,529,1079,534),fill='#38324e')
            draw.rectangle((273,529,273+round(806*ms/duration),534),fill=mint)
            draw.text((W-26,532),f'{ms/1000:05.2f} s  /  {duration/1000:.2f} s',font=regular,fill=paper,anchor='rm')
        video.stdin.write(out.tobytes())
    video.stdin.close()
    assert video.wait()==0
