"""Run the real IRQ and simulation. The tape changes the joystick at simulation
ticks. Sample every three ticks and decode complete screens from RAM."""
import csv
from pathlib import Path
from preview import Build,display,Image

def route():
    return [0]*12+[1]*82+[5]*13+[1]*54+[5]*12+[1]*67+[5]*13+[1]*55+[5]*13+[1]*9+[2]*28+[0]*8

def lap(name,write=True):
    b=Build(name)
    m,c,s=b.m,b.cpu,b.s
    m[s['rate']]=50
    folder=Path('frames')/name
    if write:folder.mkdir(exist_ok=True,parents=True)
    logs=[]
    for i,button in enumerate(route()):
        m[0xdc00]=255^button
        for j in range(2):
            c.irq()
            assert c.pc==s['irq']
            b.until(s['mainloop'])
        assert b.read('ticks')==(i+1)%256
        if i%3!=2:continue
        t=c.processorCycles
        c.step()
        b.until(s['mainloop'])
        state={k:b.read(k) for k in ('px','py','yaw','cyaw','driving','speed','ticks','camx','camy','angle','eye','copx','copyy','copdir')}
        state.update(i=i+1,joy=button,cycles=c.processorCycles-t)
        logs.append(state)
        if write:
            display(b).save(folder/f'{i//3:03d}.png')
    if write:
        with (folder/'drive.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(logs[0]));w.writeheader();w.writerows(logs)
    print(name,len(logs),'rendered',len(route()),'simulation ticks')
    return logs

if __name__=='__main__':
    import sys
    lap(sys.argv[1] if len(sys.argv)>1 else 'glow')
