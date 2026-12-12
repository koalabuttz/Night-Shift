from run import World
from persistence import Drive
from pathlib import Path
from population import at,decode
from PIL import Image
import sys
def stamp(b):
    s,m=b.s,b.m
    return bytes(m[0x300:0x30e])+bytes(m[0x360:0x3a3])+bytes([b.read('ticks')])+bytes(m[s['seedL']:s['seedL']+12])+bytes(m[0xdc00:0xe000])
def jump(b,i):
    x,y,*_=b.cars()[i]
    b.set(driving=0,ride=255,px=x,py=y,speed=0,pfx=0,pfy=0,lastbutton=0,stall=0)
    b.tick(16)
    assert b.read('ride')==i and b.read('driving')
    b.tick(0)
def trial():
    b=World()
    d=Drive()
    print('Start',b.state())
    out=Image.new('RGB',(642,402))
    for i in range(4):
        jump(b,i)
        b.set(px=97,py=35,cyaw=0,yaw=0,course=0)
        b.tick()
        b.frame()
        out.paste(b.framepic(),((i%2)*322,(i//2)*202))
        print('Entered',i,b.state())
        assert b.read('wanted')==i
    out.save('styles.png')
    for _ in range(13):b.tick(1)
    b.frame()
    print('greet',b.read('lastDist'))
    d.key(b,1)
    b.m[0xdc00:0xe000]=bytes(range(256))*4
    before=stamp(b)
    print('Save status',d.key(b,64),[(k,len(v))for k,v in d.files.items()])
    assert stamp(b)==before
    assert b.read('diskStatus')==5
    b.tick(1);b.frame()
    later=stamp(b)
    assert d.key(b,64)==5
    b=World()
    code=bytes(b.m[0xd000:0xdc00])
    assert d.key(b,8)==5 and stamp(b)==later
    assert code==b.m[0xd000:0xdc00]
    print('Newest save and banked program exact')
    d.files['NSJOYRIDEB'][55]^=1
    assert d.key(b,8)==5 and stamp(b)==before
    assert code==b.m[0xd000:0xdc00]
    print('Damaged record, older save restored')
    b.tick();b.frame()
    print(b.state())
    b=World()
    for _ in range(37):b.tick(1)
    assert b.read('speed')==7 and b.at('dents',0)==0
    for _ in range(7):b.tick(21)
    print('slide',b.state('px py yaw cyaw course speed slide'))
    assert b.read('slide') and b.read('yaw')!=b.read('course')
    for _ in range(25):b.tick()
    print('grip',b.state('px py yaw cyaw course speed slide'))
    assert b.read('yaw')==b.read('course')
    b.set(px=89,py=51,yaw=0,course=0,speed=5,driving=1,ride=0)
    b.tick(1)
    print('object hit',b.at('broken',0),b.read('wanted'),b.read('impact'))
    assert b.at('broken',0)==1 and b.read('wanted')
    b.set(copx=89,copyy=54,speed=0,py=52,px=89,pfx=0,pfy=0)
    for _ in range(40):b.tick()
    assert b.read('arrests')==1 and not b.read('wanted')
    print('caught',b.state('stall arrests wanted speed'))
    b.set(px=104,py=99,copx=34,copyy=22,wanted=1,stall=0,escape=180)
    for _ in range(180):b.tick()
    assert not b.read('wanted')
    print('escaped')
    b.set(px=96,py=33,yaw=0,course=0,speed=7,impact=0,ride=0,driving=1)
    b.m[b.s['fleetX']+1]=96;b.m[b.s['fleetY']+1]=36
    b.tick(1)
    assert b.read('wanted') and b.at('dents',0) and b.at('stalled',1)
    print('collision',b.cars()[0],b.cars()[1])
if __name__=='__main__':trial()
