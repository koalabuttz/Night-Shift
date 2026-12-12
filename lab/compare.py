"""Synchronized, held-pixel comparison. Frames and switch times come from drive.py."""
import csv
import numpy as np
from PIL import Image, ImageFont, ImageDraw
from pathlib import Path
from subprocess import Popen, PIPE
from functools import lru_cache
out='Night-Shift-Pulse25.mp4'
W,H=720,1160
def font(size,mono=False):
 path='/usr/share/fonts/truetype/'
 file='dejavu/DejaVuSansMono-Bold.ttf' if mono else 'liberation/LiberationSans-Bold.ttf'
 return ImageFont.truetype(path+file,size)
mint='#84efce';pink='#ffa2bb';dim='#b0aec9';white='#faf8ff';yellow='#fff29a'
@lru_cache(None)
def source(tag):
    base='data/'+tag+'-19700-tour'
    d=dict(np.load(base+'.npz'))
    ticks=list(csv.DictReader(open(base+'-ticks.csv')))
    events=list(csv.DictReader(open(base+'-events.csv')))
    assert [int(e['cycles'])for e in events]==list(d['times'])
    frames=[Image.fromarray(v).resize((640,400),Image.Resampling.NEAREST)for v in d['rgb']]
    return d['times'],frames,ticks,events
big=font(38);med=font(27);small=font(21,True);sm=font(18,True)
def shot(turn,ms,slow):
    sample=(101,170,263,337)[turn]
    bg=Image.new('RGB',(W,H),'#0c0c19');p=ImageDraw.Draw(bg)
    p.text((40,24),'NIGHT SHIFT',font=big,fill=white)
    p.text((680,32),'WYŁOM   /   C64',font=small,fill=mint,anchor='ra')
    p.line((40,82,680,82),fill='#433a57',width=2)
    p.text((40,97),('CORNER 0'+str(turn+1)+'    '+('¼ SPEED' if slow else 'REAL TIME')),font=small,fill=dim)
    p.text((680,97),('LEFT + FIRE' if 0<=ms<240 else 'THROTTLE'),font=small,fill=yellow if 0<=ms<240 else dim,anchor='ra')
    for y,tag,title,color in [(178,'pulse','Pulse  /  previous build',pink),(646,'flow_wide_loom','Pulse 25  /  live steering',mint)]:
        times,frames,ticks,events=source(tag)
        start=int(ticks[sample-1]['begin'])
        end=next(int(e['cycles']) for e in events if int(e['tick'])>=sample and int(e['art']) in [144,140])
        dt=(end-start)/985
        ix=np.searchsorted(times,start+ms*985,side='right')-1
        p.text((40,y-45),title,font=med,fill=color)
        msg='READY' if ms<0 else 'WAITING' if ms<dt else 'TURN  '+str(round(dt))+' ms'
        p.text((680,y-42),msg,font=small,fill=color if ms>=dt else dim,anchor='ra')
        bg.paste(frames[ix],(40,y))
        p.rectangle((39,y-1,680,y+400),outline=color if 0<=ms-dt<112 else '#35324e',width=2)
    p.text((40,1069),'Steering sample',font=small,fill=white)
    p.text((680,1069),f'{int(ms):+d} ms',font=small,fill=white,anchor='ra')
    p.text((40,1111),'CPU simulation   /   19,700 cycles per interrupt',font=sm,fill=dim)
    return bg
if __name__=='__main__':
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-framerate','50','-i','-','-c:v','libx264','-preset','fast','-threads','3','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',out]
    proc=Popen(cmd,stdin=PIPE)
    for turn in range(4):
        for ms in range(-480,1280,20):proc.stdin.write(shot(turn,ms,False).tobytes())
        for ms in range(-120,510,5):proc.stdin.write(shot(turn,ms,True).tobytes())
    proc.stdin.close();assert proc.wait()==0
