"""Compile conservative visible road-mark sets for all v5 camera samples."""
import numpy as np

def arr(data):
    return np.frombuffer(data,dtype=np.uint8).astype(np.int16)

def trace(T,xx,yy):
    # Compute the v5 map walk including the half-cell return, y-first ties,
    # and the shortcut route for camera-sector pairs the game caches.
    ax,ay=arr(T['absXX']),arr(T['absYY'])
    sx=np.where(arr(T['stepXX'])==1,1,-1)
    sy=np.where(arr(T['stepYY'])==16,16,-16)
    grid=arr(T['city'])
    cell=yy//8*16+xx//8
    raw=np.empty((len(cell),256),dtype=np.int16)
    R=arr(T['rangeaxis']).reshape(16,128)
    vis=arr(T['wallcache']).reshape(16,128)
    face=vis[np.arange(256)//16,arr(T['openindex'])[cell,None]]
    fa=arr(T['faceaxis'])[face]
    edge=arr(T['faceedge'])[face]
    raw[:]=R[np.where(fa,ay,ax),abs(edge-np.where(fa,yy[:,None],xx[:,None]))]
    i,j=np.where(face==0)
    cx=xx[i];cy=yy[i];c=cell[i]
    vx=ax[j];vy=ay[j];dx=sx[j];dy=sy[j]
    gx=np.where(dx>0,8-cx%8,cx%8)
    gy=np.where(dy>0,8-cy%8,cy%8)
    for k in range(32):
        if not len(i):break
        err=gx*vy-gy*vx
        ystep=(vy>0)&(err>=0)
        c=c+np.where(ystep,dy,dx)
        hit=grid[c]!=0
        jamb=(((c==0x4e)&(dy<0))|((c==0x8e)&(dy>0)))&(dx>0)&(err<vy*4)
        glass=np.where(ystep,jamb,grid[c]==6)
        usey=ystep&~glass
        gap=np.where(glass,116-cx,np.where(ystep,gy,gx))
        assert np.all((gap[hit]>=0)&(gap[hit]<128))
        raw[i[hit],j[hit]]=R[np.where(usey,vy,vx)[hit],gap[hit]]
        gx=gx+8*(~ystep);gy=gy+8*ystep
        i,j,c,cx,cy,vx,vy,dx,dy,gx,gy=(a[~hit] for a in (i,j,c,cx,cy,vx,vy,dx,dy,gx,gy))
    assert not len(i)
    return raw

def ordered_sets(T):
    # One group per original zone and heading quadrant. Stay inside each
    # original list to preserve v5's occasional omissions and overdraw order.
    coords=np.arange(128*128,dtype=np.int16)
    y,x=divmod(coords,128)
    ok=(arr(T['city'])[y//8*16+x//8]==0)&~((x>=116)&(y>=40)&(y<64))
    x=x[ok];y=y[ok]
    raw=trace(T,x,y)
    marks=arr(T['pointlist'])
    offsets=T['pointoffs']
    px,py=arr(T['pxs']),arr(T['pys'])
    basis=arr(T['basis'])
    rot=arr(T['rotprod']).reshape(17,256)
    fish=arr(T['fisheye']).reshape(10,128)[np.minimum(np.arange(40),np.arange(39,-1,-1))//2]
    screen=arr(T['xproj']).reshape(-1,48)
    drow=np.array([0]+[i if i<32 else 32+(i-32)//2 if i<64 else 48+(i-64)//4 for i in range(96)])
    lens=arr(T['rayoff'])
    def rotate(q,v):
        q%=64
        return rot[basis[q],(v if q<32 else -v)%256]
    means=[0,0,0]
    groups=[]
    for group in range(64):
        zone,quad=divmod(group,4)
        idx=np.flatnonzero(((x//32+y//32*4)==zone))
        l=marks[offsets[group]:]
        l=l[:np.argmax(l==255)]
        assert list(l)==sorted(set(l))
        dx=px[l]-x[idx,None];dy=py[l]-y[idx,None]
        sub=np.zeros((len(idx),16,len(l)),bool)
        for step in range(16):
            q=(quad*16+step-8)%64
            depth=(rotate(q,dx)+rotate(q+16,dy))%256
            lat=(rotate(q+16,dx)-rotate(q,dy)+128)%256-128
            valid=(depth>=2)&(depth<=96)&(abs(lat)<48)
            dist=screen[drow[np.where(valid,depth,0)],np.where(valid,abs(lat),0)]
            col=(160+np.where(lat<0,-dist,dist))//8
            valid&=(col>=0)&(col<40)
            col=np.where(valid,col,0)
            wall=fish[col,raw[idx[:,None],(q*4+lens[col])%256]]
            sub[:,step,:]=valid&(depth<np.maximum(wall,1))
            means[0]+=valid.size;means[1]+=int(valid.sum());means[2]+=int(sub[:,step,:].sum())
        groups.append((x[idx],y[idx],l,sub))
    print('Checked',len(x)*64,'views at compile time. Original, in frustum, in front of wall per view:',[round(n/(len(x)*64),2) for n in means])
    return groups

def mask(mark_ids):
    return sum(1 << int(j) for j in mark_ids)


def extract(groups, h=4):
    """Pool camera samples into 16-unit squares and bins of four headings."""
    rows = {}
    for group, (x, y, marks, visible) in enumerate(groups):
        quad = group % 4
        cell = x // 16 + y // 16 * 8
        allowed = mask(marks)
        for square in np.unique(cell):
            samples = visible[cell == square]
            for a in range(0, 16, h):
                needed = mask(marks[samples[:, a:a+h, :].any(axis=(0, 1))])
                direction = (quad * 16 + a - 8) % 64 // h
                rows[int(square), int(direction)] = needed, allowed, len(samples)
    return rows


def merge(rows, start, end, limit):
    """Greedily trade a few extra projections for each saved program.

    Every record contains the required bits, permitted bits, number of
    origins and the list of input states. A shared program must include
    every required mark and can contain only marks permitted by both lists.
    """
    import heapq
    bits = (1 << (end - start)) - 1
    groups = {}
    for i, (need, legal, weight) in enumerate(rows.values()):
        required = (need >> start) & bits
        allowed = (legal >> start) & bits
        prev = groups.get(required, (required, bits, 0, []))
        groups[required] = required, prev[1] & allowed, prev[2] + weight, prev[3] + [i]

    heap = []
    live = {}

    def insert(index, record):
        required, legal, weight, _ = record
        for other, (req2, legal2, weight2, _) in live.items():
            if (required & ~legal2) | (req2 & ~legal):
                continue
            cost = (req2 & ~required).bit_count() * weight
            cost += (required & ~req2).bit_count() * weight2
            heapq.heappush(heap, (cost, index, other))
        live[index] = record

    for index, record in enumerate(sorted(groups.values())):
        insert(index, record)
    while len(live) > limit and heap:
        _, b, c = heapq.heappop(heap)
        if b not in live or c not in live:
            continue
        r, allowed, weight, ids = live.pop(b)
        s, other, weight2, ids2 = live.pop(c)
        index += 1
        insert(index, (s | r, allowed & other, weight2 + weight, ids2 + ids))
    return list(live.values())


def emit(T,D,src,capacity=160,groups=None):
    if groups is None:groups=ordered_sets(T)
    rows=extract(groups)
    # Guardrail lamps are part of the rail pass now.
    omit=mask([j for j,v in enumerate(T["pstyle"]) if v==2])
    rows={k:(n&~omit,a&~omit,w) for k,(n,a,w) in rows.items()}
    # Merge only if all remaining visible marks stay available and the
    # new list is legal for every contributing v5 region and quadrant.
    pool=merge(rows,0,120,capacity)
    assert len(pool)<=capacity
    mapping={}
    for g,(points,legal,weight,ids) in enumerate(pool):
        for i in ids:mapping[i]=g
    region={}
    expected=original=0
    for i,((cell,q),(need,allowed,wt)) in enumerate(rows.items()):
        n=mapping[i]
        points=pool[n][0]
        assert need & ~points==0 and points & ~allowed==0
        expected+=wt*points.bit_count()
        original+=wt*allowed.bit_count()
        region.setdefault(cell,[0]*16)[q]=n
    cells=sorted(region)
    T['sceneDispatch']=bytes(k for c in cells for k in region[c])
    print('Mark compiler:',len(pool),'programs,',len(rows),'states. Weighted mark calls retained: %.1f%%'%(100*expected/original))
    for k in range(15):
        T[f'paintmask{k}']=bytes(sum(128>>j for j in range(8) if bits&(1<<(8*k+j))) for bits,_,_,_ in pool)
    addresses=['sceneDispatch+'+str(16*cells.index((i//32)*8+(i%16)//2)) for i,v in enumerate(T['city']) if not v]
    # Unroll 15 mask-byte tests. Every retained point
    # retains its original order; the original project routine still runs.
    D['maskid']=0x2e
    out=['ldx cellid','lda pmlo,x','sta listptr','lda pmhi,x','sta listptr+1',
         'lda angle','lsr','lsr','lsr','lsr','tay','lda (listptr),y','sta maskid','tax']
    for k in range(15):
        out += [f'lda paintmask{k},x',f'beq pempty{k}',f'ldy #{k*8}','jsr paint8','ldx maskid',f'pempty{k}:']
    out+=['rts','pmlo: .byte '+','.join('<'+a for a in addresses),'pmhi: .byte '+','.join('>'+a for a in addresses),'paint8:','sty pointidx']
    for k in range(8):
        out+=['asl',f'bcc pskip{k}','pha','ldx pointidx','jsr markonce','pla',f'pskip{k}:']
        if k<7:out+=['inc pointidx']
    out+=['rts','markonce:']
    src=src[:src.index(' lda camx',src.index('roadpaint:'))]+'\n'+'\n'.join(out)+'\n'+src[src.index(' stx pointid',src.index('roadpaint:')):]
    return src.replace('skipmark:inc pointidx\n jmp nextmark\nendmarks:rts','skipmark:rts')
