from pathlib import Path
SIZE=[0]+[21]*17+[19]*7+[18]*6+[17]*5
def offset(t,s):
    assert 1<=t<=35 and 0<=s<SIZE[t]
    return (sum(SIZE[1:t])+s)*256
def write_disk(prg):
    im=bytearray(174848)
    blocks=[(t,(s*10)%n) for t,n in enumerate(SIZE) if t and t!=18 and n==21 for s in range(n)]
    blocks += [(t,s) for t,n in enumerate(SIZE) if t>17 and t!=18 and n!=21 for s in range(n)]
    count=(len(prg)+253)//254;chain=blocks[:count];used={(18,0),(18,1),*chain}
    name=lambda x:x.encode('ascii').ljust(16,b'\xa0')
    for i,(t,s) in enumerate(chain):
        part=prg[i*254:(i+1)*254];o=offset(t,s)
        im[o:o+2]=bytes(chain[i+1] if i+1<count else (0,len(part)+1))
        im[o+2:o+2+len(part)]=part
    o=offset(18,0);im[o:o+4]=bytes([18,1,65,0])
    for t in range(1,36):
        free=[s for s in range(SIZE[t]) if (t,s) not in used]
        v=sum(1<<s for s in free);i=o+4*t;im[i:i+4]=bytes([len(free)])+v.to_bytes(3,'little')
    im[o+144:o+160]=name('NIGHT SHIFT');im[o+160:o+171]=b'\xa0\xa0P9\xa02A\xa0\xa0\xa0\xa0'
    o=offset(18,1);im[o:o+5]=bytes([0,255,0x82,*chain[0]]);im[o+5:o+21]=name('NIGHT SHIFT')
    im[o+30:o+32]=count.to_bytes(2,'little')
    assert len(im)==174848
    return im
def extract(im):
    assert len(im)==174848
    o=offset(18,1);assert im[o+2]==0x82
    t,s=im[o+3:o+5];data=bytearray();seen=set()
    while t:
        assert (t,s) not in seen;seen.add((t,s));o=offset(t,s);t,s=im[o:o+2]
        data.extend(im[o+2:o+256 if t else o+s+1])
    assert len(seen)==int.from_bytes(im[offset(18,1)+30:offset(18,1)+32],'little')
    for t in range(1,36):
        b=offset(18,0)+4*t;bits=int.from_bytes(im[b+1:b+4],'little')
        assert bits.bit_count()==im[b]
        for s in range(SIZE[t]):assert bool(bits&(1<<s))==((t,s) not in seen|{(18,0),(18,1)})
    return data
