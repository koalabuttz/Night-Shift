"""Differential test of the final street, including active colour and glyphs."""
from machine import Native
from capacity import poses
from statistics import mean
from pathlib import Path
import csv
def screen(b):
    m=b.m
    base=0x4000+(m.io[24]>>4)*1024
    font=0x4000+(m.io[24]&14)*1024
    return [bytes(m[font+c*8:font+c*8+8])+bytes([m.io[2048+i]&15]) for i,c in enumerate(m[base:base+1000])]
def trial(sets):
    a=Native('play')
    b=Native('joy')
    rows=[]
    for kind,points in sets:
        start=len(rows)
        for j,p in enumerate(points):
            times=[]
            for w in (a,b):
                w.m[w.s['ride']]=0 if p[3] else 255
                times.append(w.pose(*p))
            l,r=screen(a),screen(b)
            diff=[i for i,(x,y) in enumerate(zip(l,r)) if x!=y]
            if diff:
                print(p,kind,j,len(diff),[(i%40,i//40,l[i].hex(),r[i].hex()) for i in diff[:6]],flush=True)
                a.framepic().resize((960,600),0).save('oldissue.png')
                b.framepic().resize((960,600),0).save('newissue.png')
                raise AssertionError('Street mismatch')
            assert a.walkers()==b.walkers()
            for k in ['outcount','visibleN','acount','camx','camy','eye','angle']:
                assert a.read(k)==b.read(k),(k,p)
            for k,n in [('wallz',40),('fxpos',b.read('outcount')),('fypos',b.read('outcount')),('fcolor',b.read('outcount'))]:
                assert [a.at(k,i) for i in range(n)]==[b.at(k,i) for i in range(n)],(k,p)
            rows.append([kind,j,*p,*times,b.read('fastpass') if 'fastpass' in b.s else 0])
        stats=rows[start:]
        old,new,hit=[mean(k[i] for k in stats) for i in (-3,-2,-1)]
        print(kind,len(stats),round(old),round(new),'reduction',round((1-new/old)*100,2),'%',round(hit*len(stats)),'reused',flush=True)
    with open('proof/comparison.csv','w') as f:
        w=csv.writer(f);w.writerow('sample index x y heading driving tick joyride footwork reused'.split());w.writerows(rows)
if __name__=='__main__':
    trial([('views',poses()),('parked',[(97,34,0,1,j*3) for j in range(75)]),('walkers',[(90,43,0,0,j*2) for j in range(75)])])
