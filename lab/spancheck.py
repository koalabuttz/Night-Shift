"""Check the projected North Quay grade and final frame under fixed joystick input."""
import csv
from math import cos,sin,pi,ceil
from pathlib import Path
from statistics import mean
from bench import Build
from PIL import Image
from preview import PALETTE

def check_projection(track):
    game=Build('fine')
    m,s,c,get=game.m,game.s,game.cpu,game.read
    delta=[]
    samples=[]
    slopes=set()
    count=0
    for j in range(31,57):
        row=track[j]
        for k in ('px','py','yaw','cyaw','driving','ticks','copx','copyy','copdir','speed'):
            m[s[k]]=row[k]
        c.step()
        game.until(s['geometry'])
        a=row['angle']*pi/128
        while c.pc!=s['roadpaint']:
            if c.pc==s['qwrite']:
                assert c.x<25 and get('column')<40
                count+=1
            if c.pc==s['qsilhouette'] and get('qhit')!=255:
                u=8*get('column')-156
                dx=176*sin(a)+u*cos(a)
                dy=176*cos(a)-u*sin(a)
                assert get('camx')==row['camx'] and get('camy')==row['camy']
                assert 92<get('camy')<108
                g=dy/((108 if dy>0 else 92)-get('camy'))
                fx=get('camx')+dx/g
                z=max(0,min(5,(fx-48)/3,(82-fx)/3))
                slopes.add(1 if fx<63 else -1 if fx>67 else 0)
                for kind,h in (('qybase',0),('qycap',4/3)):
                    projected=min(208,max(0,76+(get('eye')-z-h)*g))
                    err=abs(get(kind)-projected)
                    delta.append(err)
                    samples.append([j+1,get('column'),kind,round(fx,4),round(projected,4),get(kind),round(err,4)])
            c.step()
        game.until(s['mainloop'])
    assert len(slopes)==3
    with open('results/rail-samples.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow('sample column edge x_exact y_exact y_native abs_error'.split());w.writerows(samples)
    print(count,'rail writes inside screen bounds on crossing.')
    print('Before tile selection and crest clipping, accepted hits only.')
    print(len(delta),'projected heights on three planes. Mean absolute error',round(mean(delta),3),'px, p95',round(sorted(delta)[ceil(.95*len(delta))-1],3),'px, max',round(max(delta),3),'px.')

def connected_rail(img,start,end):
    # Require a cyan edge across the requested x range. For every pixel
    # column, at least one pixel must touch the connected set to its left.
    cyan=tuple(bytes.fromhex(PALETTE.split()[3]))
    connected=None
    for x in range(start,end):
        ys={y for y in range(64,160) if img.getpixel((x,y))==cyan}
        if connected is not None:
            ys&={q+d for q in connected for d in (-1,0,1)}
        if not ys:return x-start
        connected=ys
    return end-start

if __name__=='__main__':
    def read(name):
        with open('frames/'+name+'/drive.csv') as f:
            return [{k:int(v) for k,v in r.items()} for r in csv.DictReader(f)]
    a,b=read('avenue'),read('fine')
    assert len(a)==len(b)==122
    assert all(x[k]==y[k] for x,y in zip(a,b) for k in x if k!='cycles')
    for lo,hi in [(0,122),(31,57),(36,46),(40,41)]:
        u,v=[[r['cycles'] for r in run[lo:hi]] for run in (a,b)]
        print('Samples %d to %d | mean %.1f -> %.1f (%+.2f%%) | max %d -> %d' % (lo+1,hi,mean(u),mean(v),100*(sum(v)/sum(u)-1),max(u),max(v)))
    check_projection(b)
    img=Image.open(Path('frames/fine/040.png')).convert('RGB')
    spans=[connected_rail(img,*lr) for lr in [(0,112),(216,320)]]
    print('Connected cyan runs at sample 41, left and right',spans)
    assert spans==[112,104]
