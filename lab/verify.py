"""Two independent checks on what reaches the screen in the North Quay build."""
from preview import Build,VIEWS

def roof(b):
    m,s,c,r=b.m,b.s,b.cpu,b.read
    n=0
    seen=set()
    # Reconstruct each of the four 2-dot samples for each scanline directly,
    # independently of the packed masks, cached pointers and final copy.
    for ix,(x,y,h,d) in enumerate(VIEWS*2):
        for k,v in [('px',x),('py',y),('yaw',h),('cyaw',h),('driving',d),('ticks',ix)]:m[s[k]]=v
        b.until(s['geometry'])
        expect={}
        previous=None
        while c.pc!=s['roadpaint']:
            if c.pc==s['drawcolumn']:
                col=r('column')
                top=r('top')
                gap=r('wallgap')
                side=r('side')
                if r('roofcut')==255:
                    previous=None
                else:
                    y=r('roofY')
                    delta=0
                    if previous and previous[:2]==(gap,side):
                        delta=y-previous[2]
                        if abs(delta)>8:delta=0
                    previous=(gap,side,y)
                    if top<r('bot'):
                        pitch=(-5 if delta<-3 else -2 if delta<0 else 0 if delta==0 else 2 if delta<4 else 5)
                        seen.add(pitch)
                        bg=bytes(8)
                        if top<9:
                            code=m[s['panos']+top*128+(r('angle')//2+col)%128]
                            assert code<216
                            bg=m[0x4800+8*code:0x4808+8*code]
                        result=bytearray(8)
                        for j in range(4):
                            boundary=y%8+round((j-1.5)*pitch/4)
                            bit=6-2*j
                            for i in range(8):
                                if i<boundary:result[i]|=bg[i]&(3<<bit)
                                if i==boundary+1:result[i]|=2<<bit
                        expect[col]=result
            c.step()
        b.until(s['mainloop'])
        for col,ref in expect.items():
            start=0x4ec0+col*8
            assert m[start:start+8]==ref,(ix,col,m[start:start+8].hex(),ref.hex())
            n+=1
    assert len(seen)==5
    print(n,'published roof glyphs matched direct scanline clipping, including all five pitches.')

def steering(b):
    m,s,c,r=b.m,b.s,b.cpu,b.read
    rows=[]
    for mode in (0,1):
        for yaw in (-20,-8,0,8,20):
            for k,v in [('px',97),('py',34),('yaw',yaw%256),('cyaw',0),('driving',mode)]:m[s[k]]=v
            b.until(s['headlight'])
            def tiles():
                a=0x4000+((r('backflag')>>4)&15)*1024
                return list(zip(m[a:a+1000],m[0x5800:0x5800+1000]))
            v0=tiles()
            resume=c.WordAt(0x101+c.sp)+1
            assert s['roadpaint']<resume<s['roadpaint']+20
            c.step()
            b.until(resume)
            v1=tiles()
            count=0
            for i,(p,q) in enumerate(zip(v0,v1)):
                if p==q:continue
                count+=1
                j=i%40
                if p[0]!=q[0]:
                    assert i//40>m[s['lanefloor']+j]
                    assert q[1] in (1,3,6)
                else:
                    assert (p[1]<8)==(q[1]<8)
                    assert 0<=m[s['wallfoot']+j]-i//40<=2
            assert bool(count)==bool(mode)
            if mode:rows.append([yaw,r('lampx'),count])
            b.until(s['mainloop'])
    centers=[a[1] for a in rows]
    assert centers==sorted(set(centers)) and centers[2]==20
    print('No headlight writes on foot. The projected pool followed steering at fixed camera angle.')
    print('Heading offset, beam center column, changed cells',rows)

if __name__=='__main__':
    roof(Build('fine'))
    steering(Build('fine'))
