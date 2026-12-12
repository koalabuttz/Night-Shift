"""Plot each completed render at its simulated time on a shared 50 Hz timeline.
Run timing_irq.py and video.js/video.py first. Sound is the synthetic tour mix.
"""
from bisect import bisect_right
from pathlib import Path
import json, csv
from statistics import mean
import subprocess
from PIL import Image, ImageDraw, ImageFont
from timing_irq import buttons
from cadence import stats

W,H=1352,612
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
for x,key,caption,color in [(26,'play','LEAN',coral),(686,'joy','FACET',mint)]:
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
    if key=='joy':
        traces=['.'*40]+[r['profiles'] for r in rows]
        holds=[0]+[int(r['cached']) for r in rows]
    reuse=[0]
    for row in rows:reuse.append(reuse[-1]+int(row['cached']))
    records.append((x,color,times,frames,reuse,full,seconds))
    draw.rectangle((x,71,x+6,89),fill=color)
    draw.text((x+17,80),caption,font=count,fill=color,anchor='lm')
    draw.rectangle((x-1,103,x+640,504),outline='#443b60')
with open('proof/fixed-drive.csv') as f:
    fullrows=[r for r in csv.DictReader(f) if r['old_cache']==r['new_cache']=='0']
old,new=[mean(int(r[k]) for r in fullrows) for k in ['lean','facet']]
result=f'MATCHED TAXI VIEWS    /    {old:,.0f} → {new:,.0f} CYCLES    /    {(1-new/old)*100:.2f}% LESS'
rate=50
cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
     '-r',str(rate),'-i','-','-i','sound.wav','-c:a','aac','-b:a','128k','-vcodec','libx264',
     '-preset','fast','-crf','15','-threads','4','-pix_fmt','yuv420p','-movflags','+faststart',
     'Night-Shift-Facet-Compare.mp4']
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
        draw.line((26,554,W-26,554),fill='#393452',width=2)
        if ms<duration:
            active=traces[n]
            draw.text((26,582),'FACET RAYS',font=sub,fill=dim,anchor='lm')
            for offset,col,label in [(187,mint,'ADJACENT'),(326,'#fff197','MARCHED'),(463,'#787291','CACHED')]:
                draw.rectangle((offset,575,offset+11,587),fill=col)
                draw.text((offset+22,582),label,font=sub,fill=paper,anchor='lm')
            for j,k in enumerate(active):
                x=686+16*j
                draw.rectangle((x+2,572 if k!='.' else 580,x+13,590),fill={'H':mint,'F':'#fff197','.':'#625c7a'}[k])
            if holds[n]:
                draw.rectangle((686,564,1326,600),fill='#0c0a17')
                draw.text((1006,582),'STREET HELD   /   ACTORS UPDATED',font=sub,fill=dim,anchor='mm')
        else:
            draw.text((W//2,582),result,font=count,fill=mint,anchor='mm')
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
