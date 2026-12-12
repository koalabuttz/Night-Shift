from machine import Native
from population import *
from collections import Counter
import random
def check(seed,met):
    b=Native('fine')
    b.flat=True
    b.m=b.cpu.memory=bytearray(b.m)
    m,s,c=b.m,b.s,b.cpu
    m[s['seedL']]=seed&255;m[s['seedH']]=seed>>8
    m[0xd000:0xe000]=bytes([255*met])*4096
    c0=c.processorCycles
    states=Counter()
    pairs=set()
    for uid in range(32768):
        day=commute(seed,uid)
        dt=[0,4,20,128,160,176,192,224,252,256,32200,32768,32800,32900,33000,65535][uid%16]
        t=(day+dt)%65536
        m[s['identityL']]=uid&255;m[s['identityH']]=uid>>8
        m[s['stime']]=t&255;m[s['dayTick']]=t>>8
        b.call('lookup')
        got=(b.read('route'),b.read('slotL')+256*b.read('slotH'),b.read('appearance'),b.read('activity'),b.read('objx'),b.read('objy'))
        exp=at(seed,t,uid,met)
        assert exp==got,(hex(uid),t,exp,got,met,b.read('age'),b.read('direction'))
        assert encoded(seed,*got[:2])==uid
        pairs.add(got[:2]);states[got[3]]+=1
    assert len(pairs)==32768
    print(f'{seed:04X} known={met}. {len(pairs)} unique route/slot pairs. Native vs reference match.',dict(states),round((c.processorCycles-c0)/32768,2),'mean lookup cycles')
if __name__=='__main__':
    check(int(sys.argv[1],16),int(sys.argv[2]))
