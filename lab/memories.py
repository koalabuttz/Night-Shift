from run import World
from population import encoded,at,decode,commute
from pathlib import Path
b=World();s,m=b.s,b.m
code=bytes(m[0xd000:0xdc00])
for seed in [0x9358,0x3a7c]:
 b.set(seedL=seed&255,seedH=seed>>8)
 m[0xdc00:0xe000]=bytes(1024)
 pairs=set()
 for line in range(32):
    for n in range(0,1024,4):
        uid=encoded(seed,line,n);hi,lo=divmod(uid,256)
        assert decode(seed,uid)==(line,n)
        b.set(identityH=hi,identityL=lo)
        b.call('identify');b.call('recalled')
        ptr=m[16]+256*m[17];bit=b.read('flagbit')
        assert 0xdc00<=ptr<=0xdfff and bit.bit_count()==1 and not b.read('known')
        assert (ptr,bit) not in pairs
        pairs.add((ptr,bit))
        b.set(lastL=lo,lastH=hi,lastDist=1,nearID=0,waitsteps=0)
        b.call('greet');b.set(waitsteps=0)
        assert m[ptr:ptr+1][0]&bit
        t=(commute(seed,uid)+[0,32,144,164,217,30000,32768,32816,32900,50015,65535][uid%11])&65535
        b.set(stime=t&255,dayTick=t>>8)
        b.call('lookup')
        got=tuple(b.read(k) for k in ['activity','objx','objy'])
        assert got==at(seed,t,uid,True)[3:],(got,at(seed,t,uid,True))
 assert bytes(m[0xdc00:0xe000])==b'\xff'*1024 and m[0xd000:0xdc00]==code
 print(hex(seed),len(pairs),'IDs, greeting bits and schedule lookups all matched. Physics memory intact.',flush=True)
