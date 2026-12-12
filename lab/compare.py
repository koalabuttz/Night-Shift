"""Render actual latched and intermediate CPU frames from a single Tempo drive."""
import csv
from functools import lru_cache
from subprocess import Popen, PIPE

import numpy as np
from PIL import Image, ImageDraw, ImageFont

prefix = 'data/tempo-19700-tour'
data = np.load(prefix+'.npz')
times, rgb = data['times'], data['rgb']
with open(prefix+'-events.csv') as f:
    events = list(csv.DictReader(f))
assert list(times) == [int(e['cycles']) for e in events]
complete = [i for i, e in enumerate(events) if e['kind'] != 'irq']
bold = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
mono = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
title = ImageFont.truetype(bold, 34)
label = ImageFont.truetype(bold, 24)
small = ImageFont.truetype(mono, 19)
pink, mint, dim, white = '#ff8699', '#77f5d2', '#afa9c9', '#f7f4ff'


@lru_cache(maxsize=6)
def frame(i):
    return Image.fromarray(rgb[i]).resize((640,400), Image.Resampling.NEAREST)


def shot(t, chapter, cue, progress):
    i = np.searchsorted(times, t, side='right') - 1
    j = complete[np.searchsorted(complete, i, side='right') - 1]
    bg = Image.new('RGB', (720, 1160), '#100c1e')
    p = ImageDraw.Draw(bg)
    p.text((40,26), 'NIGHT SHIFT', font=title, fill=white)
    p.text((680,26), 'TEMPO', font=title, anchor='ra', fill=pink)
    p.text((40,82), chapter, font=small, fill=mint)
    p.text((680,82), '0.25× SPEED', font=small, anchor='ra', fill=dim)
    for y, text, index, color in ((178, 'Held between views', j, dim),
                                  (652, 'Independent clocks', i, mint)):
        p.text((40,y-44), text, font=label, fill=color)
        p.text((680,y-39), f"TICK {int(events[index]['tick']):03d}", font=small, fill=color, anchor='ra')
        bg.paste(frame(index), (40,y))
        p.rectangle((39,y-1,680,y+400), outline=mint if index!=j else '#453959')
    p.text((40,1072), cue, font=small, fill=white)
    p.text((40,1108), 'C64 CPU replay   /   19,700 cycles per interrupt', font=small, fill=dim)
    p.rectangle((40,1141,680,1144),fill='#322846')
    p.rectangle((40,1141,40+round(640*progress),1144),fill=pink)
    return bg


if __name__ == '__main__':
    clips = [(13, 32, '01   ON FOOT', 'Watch the walkers change stride.'),
             (33, 60, '02   ACCELERATE', 'Watch the rev bar at the top left.'),
             (98, 120, '03   HANDBRAKE', 'Watch the taxi lean into the turn.'),
             (320, 358, '04   PURSUIT', 'Watch the patrol flash red and blue.')]
    cmd = ['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
           '-s','720x1160','-framerate','25','-i','-','-an','-c:v','libx264',
           '-preset','fast','-crf','15','-pix_fmt','yuv420p','-threads','3',
           '-movflags','+faststart','Night-Shift-Tempo.mp4']
    with Popen(cmd,stdin=PIPE) as proc:
        for start, stop, chapter, cue in clips:
            for n in range(4*(stop-start)):
                t = (start*4+n)*9850
                proc.stdin.write(shot(t,chapter,cue,n/(4*(stop-start)-1)).tobytes())
        proc.stdin.close()
        assert proc.wait()==0
