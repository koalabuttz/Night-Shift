from forge.routes import routes,state
from machine import Native
import numpy as np,csv,json
from pathlib import Path
from random import Random
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
def sequence(label):
 if label!='sweep':return routes(label)
 g=json.load(open('flow_wide_loom/block/.build/city.json'))['grid']
 r=Random(73535);rows=[]
 while len(rows)<128:
    x=r.randrange(8,119);y=r.randrange(8,119)
    if g[(x//8)+16*(y//8)] or (x>=116 and 40<=y<64):continue
    h=r.randrange(256);q=state(x,y,h,r.randrange(65536));q['yaw']=(h+r.randint(-28,28))%256
    rows.append(q)
 return rows
def check(label):
    a,b=Native('flow_solo'),Native('flow_wide_loom')
    rows=[]
    for i,pose in enumerate(sequence(label)):
        def run(n):
            m,s,c=n.m,n.s,n.cpu
            for k,v in pose.items():m[s[k]]=v
            t=c.processorCycles;c.step();n.until(s['mainloop'])
            assert n.read('outcount')<=8
            return c.processorCycles-t,bytes(m[s['wallz']:s['wallz']+40]),n.framepic().tobytes(),bytes(m.io[:48])
        f=run(a);h=run(b)
        assert f[1:]==h[1:],(label,i,pose)
        rows.append(dict(route=label,i=i,solo=f[0],combined=h[0],**pose))
    print(label,len(rows),round(mean(r['solo']-r['combined'] for r in rows)),flush=True)
    return rows
def pulse():
    b=Native('flow_wide_loom');s,m=b.s,b.m;seen=set()
    for slot in range(5):
        for x in [4,6,102,136,144,177,178,253]:
            for mask in [0,1,2]:
                m[s['pulseArmSlot']+1]=slot
                m[s['ride']]=m[s['sride']]=1
                m[s['finepage']]=96
                m[s['fxpos']+slot]=x
                addr=s['fptr']+slot
                m[addr:addr+4]=bytes([64 if mask==1 else 128,129,68 if mask==2 else 130,131])
                for pose in [-28,-7,0,7,28]:
                    m[s['yaw']]=pose%256;m[s['cyaw']]=0
                    for base in (0x43f8,0x47f8):m[base:base+8]=b'\xee'*8
                    m.io[:16]=b'\xbb'*16
                    b.call('pulseArm')
                    active=mask==0 and 6<=x<178
                    assert (m[s['pulseRide']+1]==1)==active
                    for i in range(8):
                        if active and slot<=i<slot+4:
                            p=[140,144,128,132,136][[-28,-7,0,7,28].index(pose)]
                            assert m[0x43f8+i]==m[0x47f8+i]==p+i-slot
                            assert m.io[i*2]==x+24*(i-slot)+[-6,-1,0,1,6][[-28,-7,0,7,28].index(pose)]
                        else:
                            assert m[0x43f8+i]==m[0x47f8+i]==238 and m.io[i*2]==187
                        assert m.io[i*2+1]==187
                    b.m[s['ride']]=2;b.m[s['yaw']]=19
                    prev=bytes(m.io[:16])+bytes(m[0x43f8:0x4400]);b.call('pulseTick')
                    assert prev==bytes(m.io[:16])+bytes(m[0x43f8:0x4400])
                    m[s['ride']]=1;seen.add((slot,x,mask,pose))
    print('sprite ownership cases',len(seen),flush=True)
if __name__=='__main__':
 with ProcessPoolExecutor(4)as pool:
    results=pool.map(check,['train','holdout','quay','sweep'])
    pulse()
    rows=sum(results,[])
 with open('data/checks.csv','w')as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
