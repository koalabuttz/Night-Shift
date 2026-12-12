"""Release checks for the packed loader and the two matched workloads."""
from pathlib import Path
from random import Random
from collections import defaultdict
from joy.block.pack import compress
import csv

def unpack(packed):
    src=iter(reversed(packed))
    out=bytearray()
    for n in src:
        if n==0:
            assert next(src,None) is None
            return bytes(reversed(out))
        if n<128:
            out.extend(next(src) for _ in range(n))
        else:
            d=next(src)+256*next(src)
            assert 1<=d<=len(out)
            for _ in range(n-125):out.append(out[-d])
    raise AssertionError('missing loader terminator')

def brute(raw):
    data=raw[::-1]
    sizes=[1]*(len(raw)+1)
    for i in range(len(raw)-1,-1,-1):
        best=min(k+1+sizes[i+k] for k in range(1,min(127,len(raw)-i)+1))
        for k in range(3,min(130,len(raw)-i)+1):
            if data[i:i+k] not in data[:i+k-1]:break
            best=min(best,3+sizes[i+k])
        sizes[i]=best
    return sizes[0]

def load(name):
    with open('proof/'+name+'.csv') as f:return list(csv.DictReader(f))

if __name__=='__main__':
    rng=Random(1982)
    examples=[b'',bytes(range(256)),bytes(261),b'123456789'*29]
    for n in range(1,160):
        for a in (2,6,32,256):
            examples.append(bytes(rng.randrange(a) for _ in range(n)))
    for raw in examples:
        packed=compress(raw)
        assert unpack(packed)==raw
        assert len(packed)==brute(raw)
    print(len(examples),'optimal sizes and backward decompressions matched')
    groups=defaultdict(list)
    for row in load('poses'):groups[row['build']].append(row)
    for key in ('geometry','cycles'):
        old,new=groups['play'],groups['joy']
        assert len(old)==len(new)==128
        saved=[]
        for a,b in zip(old,new):
            assert all(a[k]==b[k] for k in ('sample','x','y','angle','driving','tick','wall'))
            saved.append(int(a[key])-int(b[key]))
        print(key,"mean cycles saved",round(sum(saved)/len(saved),2),"faster",sum(i>0 for i in saved))
        print(key,len(saved),'views, min / max cycles saved',min(saved),max(saved))
    drive=[int(r['glide'])-int(r['forge']) for r in load('fixed-drive') if r['old_cache']==r['new_cache']=='0']
    assert len(drive)>=90 and sum(drive)>0
    print('drive',len(drive),'full renders, min / max cycles saved',min(drive),max(drive))
