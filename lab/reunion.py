from persistence import *
def visit(b):
    t=b.read('ticks')+256*b.read('clockH')
    b.pose(b.read('px'),b.read('py'),b.read('yaw'),b.read('driving'),t)
    group=b.walkers()
    i=next(i for i,g in enumerate(group) if g[0:2]==(0x26,0x48))
    p=group[i]
    print('street',t,'#4826',p,'known in city',b.read('greetsL'),'player',b.read('px'),b.read('py'))
    return p[3:5],b.framepic()
def encounter(kind):
    print(kind)
    d=Drive();b=Native(kind)
    b.pose(97,34,0,0,0)
    d.key(b,32)
    xy,before=visit(b);assert xy==(109,48)
    d.key(b,32)
    xy,first=visit(b);assert xy==(109,42)
    assert b.read('lastL')==0x26 and b.read('lastH')==0x48
    d.key(b,1);assert b.read('greetsL')==1
    frozen=fingerprint(b)
    assert d.key(b,64)==5
    print('files',[(k,len(v)) for k,v in d.files.items()])
    Path(f'results/{kind}-4826.seq').write_bytes(next(iter(d.files.values())))
    b.pose(34,68,64,0,16384)
    assert all((g[0],g[1])!=(0x26,0x48) for g in b.walkers())
    b=Native(kind)
    assert d.key(b,8)==5 and fingerprint(b)==frozen
    xy,loaded=visit(b);assert xy==(109,42)
    d.key(b,32)
    xy,after=visit(b);assert xy==(109,42)
    print('PASS. After the disk reload and F3 the familiar resident is six walking steps behind the control.')
    if kind=='fine':
        for name,img in zip(('outbound','restored','control','later'),(first,loaded,before,after)):
            img.save('results/'+name+'.png')
if __name__=='__main__':
 for k in ('play','fine'):encounter(k)
