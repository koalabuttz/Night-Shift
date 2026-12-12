"""Decode the game's completed VIC bank and register snapshot into a preview."""
from bench import Build
import numpy as np
from PIL import Image
import sys
PALETTE='000000 FFFFFF 813338 75CEC8 8E3C97 56AC4D 2E2C9B EDF171 8E5029 553800 C46C71 4A4A4A 7B7B7B A9FF9F 706DEB B2B2B2'
def display(b):
 m=b.m
 reg=m[0xd000:0xd030]
 screen=0x4000+((reg[24]>>4)&15)*1024
 ch=0x4000+(reg[24]&14)*1024
 raw=np.frombuffer(m,dtype=np.uint8)
 fonts=raw[ch:ch+2048].reshape(256,8)
 cells=raw[screen:screen+1000]
 color=raw[0xd800:0xd800+1000,None,None]&15
 dots=fonts[cells,:,None]
 hi=dots>>np.arange(7,-1,-1)&1
 lo=dots>>np.repeat(np.arange(6,-1,-2),2)&3
 mm=np.where(lo==3,color&7,np.array([*reg[33:36],0])[lo])
 out=np.where(color<8,np.where(hi,color,reg[33]),mm).reshape(25,40,8,8).transpose(0,2,1,3).reshape(200,320)
 for i in reversed(range(8)):
    f=1<<i
    if not reg[21]&f:continue
    x=reg[2*i]+256*bool(reg[16]&f)-24
    y=reg[2*i+1]-50
    ptr=0x4000+64*m[screen+1016+i]
    assert reg[28]&f
    dat=raw[ptr:ptr+63].reshape(21,3,1)
    pic=(dat>>np.arange(6,-1,-2)&3).reshape(21,12)
    pic=np.repeat(np.repeat(pic,1+bool(reg[23]&f),0),2+2*bool(reg[29]&f),1)
    iy,ix=np.nonzero(pic)
    good=(iy+y>=0)&(iy+y<200)&(ix+x>=0)&(ix+x<320)
    iy,ix=iy[good],ix[good]
    out[iy+y,ix+x]=np.array([0,reg[37],reg[39+i],reg[38]])[pic[iy,ix]]
 img=Image.fromarray(out.astype('uint8'));img.putpalette(bytes.fromhex(PALETTE));return img.convert('RGB')
VIEWS=[(97,34,0,1),(95,39,156,1),(34,23,64,1),(65,100,64,1),(100,52,64,0),(96,68,128,1),(48,100,76,1),(32,58,0,1),(97,34,224,1),(99,94,180,1),(27,18,64,1),(78,68,212,0)]
def test(name,views=VIEWS,scale=1,cols=3):
 b=Build(name)
 out=Image.new('RGB',(cols*324-4,((len(views)+cols-1)//cols)*204-4),'#16161e')
 for i,v in enumerate(views):
    times,_,_=b.frame(('preview',*v),i)
    print(v,times[6],b.read('camx'),b.read('camy'))
    out.paste(display(b),((i%cols)*324,(i//cols)*204))
 out.resize(tuple(s*scale for s in out.size),Image.Resampling.NEAREST).save(name+'.png')
if __name__=='__main__':test(sys.argv[1])
