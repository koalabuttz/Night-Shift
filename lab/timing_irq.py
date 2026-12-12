"""Interrupt mainline code mid-instruction stream. No VIC or IEC emulation.
Two CPU budgets per interrupt, plus the original Joyride program."""
from run import World
from machine import Native
import json,csv
from pathlib import Path
from statistics import mean
from concurrent.futures import ProcessPoolExecutor
buttons=[v for v,n in json.loads(Path('tour.json').read_text()) for _ in range(n)]
def trial(arg):
 from PIL import Image
 from preview import PALETTE
 pal=Image.new('P',(1,1));pal.putpalette(bytes.fromhex(PALETTE))
 gif=[];times=[]
 name,budget=arg
 b=World() if name=='joy' else Native('play')
 m,s,c=b.m,b.s,b.cpu
 m[s['rate']]=50
 due=c.processorCycles+budget
 cycles=[];shots=[];irqs=[];ticks=0
 last=c.processorCycles
 step=c.step
 while ticks<len(buttons)*2:
    if c.processorCycles>=due and not c.p&4:
        m.joy=255^buttons[ticks//2]
        resume=c.pc
        t=c.processorCycles
        c.irq();assert c.pc==s['irq']
        b.until(resume)
        irqs.append(c.processorCycles-t)
        ticks+=1;due+=budget
        continue
    step()
    if c.pc==s['mainloop']:
        dt=c.processorCycles-last;cycles.append(dt);last=c.processorCycles
        shots.append({k:b.read(k) for k in 'px py speed yaw driving ride wanted impact slide arrests outcount visibleN'.split() if k in s}|dict(tick=ticks//2,cycles=dt))
        assert b.read('outcount')<=8
        if name=='joy' and budget==19700:
            gif.append(b.framepic().quantize(palette=pal,dither=Image.Dither.NONE).resize((960,600),Image.Resampling.NEAREST))
            times.append(round(c.processorCycles/9850)*10)
 assert b.read('ticks')+256*b.read('clockH')==len(buttons)
 with open(f'proof/{name}-{budget}.csv','w') as f:
    w=csv.DictWriter(f,fieldnames=list(shots[0]));w.writeheader();w.writerows(shots)
 assert b.read('ride')==1 and b.read('arrests')==1
 if gif:
    lengths=[end-begin for begin,end in zip(times,times[1:])]+[170]
    gif[0].save('Night-Shift-Footwork.gif',save_all=True,append_images=gif[1:],loop=0,duration=lengths,disposal=1,optimize=False)
 return dict(version=name,synthetic_cycles_per_irq=budget,game_ticks=ticks//2,redraws=len(cycles),mean_hz=round(len(cycles)*50/ticks,2),main_with_irqs=round(mean(cycles)),max_with_irqs=max(cycles),mean_irq=round(mean(irqs)),peak_irq=max(irqs))
if __name__=='__main__':
 with ProcessPoolExecutor(3) as pool:
    for r in pool.map(trial,[('joy',19700),('joy',17200),('play',19700),('play',17200)]):print(json.dumps(r),flush=True)
