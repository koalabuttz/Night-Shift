"""Run the real IRQ and simulation. The tape changes the joystick at simulation
ticks. Sample every three ticks and decode complete screens from RAM."""
import csv
from pathlib import Path
from preview import Build,display,Image

def route():
    return [0]*12+[1]*82+[5]*13+[1]*54+[5]*12+[1]*67+[5]*13+[1]*55+[5]*13+[1]*9+[2]*28+[0]*8

def lap(name,write=True):
    b=Build('fine' if name=='forced' else name)
    prism = 'stagechars' in b.s
    m,c,s=b.m,b.cpu,b.s
    m[s['rate']]=50
    folder=Path('frames')/name
    if write:folder.mkdir(exist_ok=True,parents=True)
    logs=[]
    samples=[]
    budget=[]
    for i,button in enumerate(route()):
        m[0xdc00]=255^button
        for j in range(2):
            c.irq()
            assert c.pc==s['irq']
            b.until(s['mainloop'])
        assert b.read('ticks')==(i+1)%256
        if i%3!=2:continue
        if name=='forced':
            m[s['lastmask']:s['lastmask']+40]=bytes([255])*40
        t=c.processorCycles
        c.step()
        if prism:
            # Read each ground boundary before artwork or actors can hide it.
            for j in range(40):
                b.until(s['drawcolumn'])
                assert b.read('column')==j
                samples.append({k:b.read(k) for k in ('angle','column','eye','wallgap','side','mat','bot','basecut','curbrow','curbcut')})
                c.step()
            b.until(s['actors'])
            if 'chalk' in s:
                n=b.read('chalk')
                assert n<=24 and not b.read('truncated')
                budget.append(dict(frame=i//3+1, allocated=n, compact=b.read('shortened')))
                start=s['stripeimage']
                paint=m[start:start+n*8]
                assert not any(m[start+n*8:start+192])

            begin=s['stagechars']
            edges=m[begin:begin+320]
            b.until(s['present'])
            assert edges==m[begin:begin+320], 'Actor touched staging area'
        b.until(s['mainloop'])
        if prism:
            assert edges==m[0x4ec0:0x5000], 'Staging mismatch'
            if 'chalk' in s:
                assert paint==m[0x4e00:0x4e00+n*8], 'Stripe mismatch'
                assert not any(m[start:start+192]), 'Stale line image'
                screen=0x4000+((m[0xd018]>>4)&15)*1024
                for k,code in enumerate(m[screen:screen+1000]):
                    if 192<=code<216:
                        assert code<192+n and m[0xd800+k]==7
                        assert any(m[0x4800+8*code:0x4808+8*code])

        state={k:b.read(k) for k in ('px','py','yaw','cyaw','driving','speed','ticks','camx','camy','angle','eye','copx','copyy','copdir')}
        state.update(i=i+1,joy=button,cycles=c.processorCycles-t)
        logs.append(state)
        if write:
            display(b).save(folder/f'{i//3:03d}.png')
    if write:
        for key,rows in [('projections',samples),('budget',budget)]:
            if rows:
                with (folder/(key+'.csv')).open('w',newline='') as f:
                    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        with (folder/'drive.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(logs[0]));w.writeheader();w.writerows(logs)
    print(name,len(logs),'rendered',len(route()),'simulation ticks')
    return logs

if __name__=='__main__':
    import sys
    lap(sys.argv[1] if len(sys.argv)>1 else 'fine')
