"""World-specific road compiler. Only integers and enum choices cross the proposal boundary."""
from functools import lru_cache
from itertools import count
import heapq

class Reject(Exception):
    """Candidate outside the target or the proof domain."""

SPACE={
    'backend':['mask','ids','loop','thread'],
    'budget':[112,128,144,160,176,192,208,224,240,255],
    'scope':['exact','subset','legal'],
    'run':[4,8,12,16,18],
    'penalty':[0,1,3,6,12],
    'peak':[0,1,3,8],
    'packing':['pair','page'],
    'project':['call','inline','axial'],
    'order':['address','popular','size'],
}
DEFAULT=dict(backend='thread',budget=160,scope='legal',run=12,penalty=1,
             peak=1,packing='pair',project='inline',order='address')
def check(p):
    if type(p)!=dict or set(p)!=set(SPACE):raise Reject('schema','wrong fields')
    for k,v in p.items():
        if type(v)!=type(SPACE[k][0]) or v not in SPACE[k]:raise Reject('schema',k)
    return p

def world(T,roads,groups):
    rows=roads.extract(groups)
    omit=roads.mask([j for j,v in enumerate(T['pstyle']) if v==2])
    cells=sorted({c for c,q in rows})
    ans=[]
    for i,(c,q) in enumerate((c,q) for c in cells for q in range(16)):
        needed,legal,w=rows[c,q]
        needed&=~omit
        legal&=~omit
        ix=T['sceneDispatch'][i]
        old=sum((1<<k) for k in range(120) if T['paintmask'+str(k//8)][ix]&(128>>(k%8)))
        assert not (needed&~old or old&~legal) and old.bit_length()<=104
        ans.append((needed,legal,old,w))
    mapping=tuple(cells.index((i//32)*8+(i%16)//2) for i,v in enumerate(T['city']) if not v)
    assert len(mapping)==125 and len(ans)==768 and sum(w*4 for _,_,_,w in ans)==505856
    return tuple(ans),mapping

@lru_cache(maxsize=32768)
def ids(bits):
    out=[]
    while bits:
        k=bits&-bits
        out.append(k.bit_length()-1)
        bits-=k
    return tuple(out)

@lru_cache(maxsize=65536)
def spans(bits,width):
    # Backwards shortest path. Adjacent IDs cost one INX, interleaved
    # parallel streets cost two. A singleton can attach to either side.
    seq=ids(bits)
    best=[(0,())]*(len(seq)+1)
    for i in range(len(seq)-1,-1,-1):
        stride=1
        choices=[]
        for j in range(i,min(i+width,len(seq))):
            if j==i+1:stride=seq[j]-seq[i]
            if stride>2 or seq[j]!=seq[i]+(j-i)*stride:break
            c,path=best[j+1]
            choices.append((c+40+(j-i)*2*stride,((seq[i],stride,j-i+1),)+path))
        best[i]=min(choices)
    return best[0][1]

# Merge only compatible programs. Extra projections, fragmented spans
# and high-cost individual sectors compete inside the cost function.
@lru_cache(maxsize=14)
def hierarchy(rows,scope,penalty,peak):
    weight=sum(w for _,_,_,w in rows)//len(rows)
    groups={}
    for i,(need,legal,old,w) in enumerate(rows):
        if scope=='exact':need=old
        if scope!='legal':legal=old
        g=groups.setdefault(need,[legal,0,[]])
        g[0]&=legal
        g[1]+=w
        g[2].append(i)
    if scope=='exact':
        return {160:tuple((n,tuple(g[2])) for n,g in sorted(groups.items()))}
    live={}
    queue=[]
    serial=count()
    def score(mask):
        return 10*mask.bit_count()+penalty*len(spans(mask,18))
    def add(n,a,w,states):
        i=next(serial)
        c=score(n)
        for j,(m,b,v,_,d) in live.items():
            if n&~b or m&~a:continue
            both=score(n|m)
            extra=(both-c)*w+(both-d)*v
            extra+=peak*weight*max(both-c,both-d)//4
            heapq.heappush(queue,(extra,i,j))
        live[i]=n,a,w,states,c
    for n,(a,w,s) in sorted(groups.items()):add(n,a,w,tuple(s))
    snapshots={}
    while len(live)>=min(SPACE['budget']):
        if len(live) in SPACE['budget']:
            snapshots[len(live)]=tuple((v[0],v[3]) for v in live.values())
        if not queue:break
        _,i,j=heapq.heappop(queue)
        if i not in live or j not in live:continue
        n,a,w,p,_=live.pop(i)
        m,b,v,q,_=live.pop(j)
        add(n|m,a&b,w+v,p+q)
    return snapshots

def plan(domain,p):
    check(p)
    rows,mapping=domain
    index=hierarchy(rows,p['scope'],p['penalty'],p['peak'])
    cap=p['budget'] if p['scope']!='exact' else 160
    if cap not in index:raise Reject('incompatible',cap)
    pool=index[cap]
    if p['order']=='popular':pool=sorted(pool,key=lambda r:-sum(rows[i][3] for i in r[1]))
    if p['order']=='size':pool=sorted(pool,key=lambda r:(r[0].bit_count(),r[0]))
    programs=[ids(n) for n,_ in pool]
    dispatch=[None]*len(rows)
    calls=total=0
    for k,(bits,states) in enumerate(pool):
        for i in states:
            must,legal,old,w=rows[i]
            if must&~bits or bits&~legal or (p['scope']!='legal' and bits&~old):
                raise Reject('unsafe',i)
            assert dispatch[i] is None
            dispatch[i]=k
            calls+=w*bits.bit_count()
            total+=w
    assert None not in dispatch
    return programs,bytes(dispatch),mapping,dict(programs=len(pool),mean_calls=round(calls/total,4),
        peak_calls=max(map(len,programs)),states=len(rows),views=total*4)

def tokenise(seq,p):
    if p['backend']=='ids':return bytes(seq)+b'\xff'
    width=p['run'] if p['backend']=='thread' else 120
    tokens=bytearray()
    for start,step,n in spans(sum(1<<x for x in seq),width):
        code=(width-n)*(5+step) if p['backend']=='thread' else start+(n-1)*step
        assert 0<=code<127
        tokens.extend((code|((step-1)<<7),start))
    tokens.append(255)
    return bytes(tokens)

def expand(stream,p):
    i=0
    while stream[i]!=255:
        code=stream[i]
        if p['backend']=='ids':
            yield code
            i+=1
            continue
        first=stream[i+1]
        step=1+(code>>7)
        stop=code&127
        if p['backend']=='thread':
            assert not stop%(5+step)
            stop=first+step*(p['run']-1-stop//(5+step))
        yield from range(first,stop+1,step)
        i+=2
    assert i+1==len(stream)

def decode(p):
    # The JS host and the C64 both run the generated 6502. No host callback
    # may decide visibility. markonce leaves the ID in zero page pointid.
    pre=['ldx cellid','lda angle','lsr','lsr','lsr','lsr']
    if p['packing']=='pair':
        pre+=['tay','lda pmlo,x','sta listptr','lda pmhi,x','sta listptr+1','lda (listptr),y','tax']
    else:
        pre+=['ora pmlo,x','tay','lda pmhi,x','sta weavepage+2','weavepage: lda $ff00,y','tax']
    if p['backend']=='mask':return pre
    pre+=['lda programlo,x','sta listptr','lda programhi,x','sta listptr+1','ldy #0',
          'weaveread: lda (listptr),y','cmp #255','bne weaveitem','rts','weaveitem:']
    if p['backend']=='ids':
        return pre+['tax','iny','sty pointidx','jsr markonce','ldy pointidx','jmp weaveread']
    pre+=['iny','tax','bmi weavetwo']
    for step in [1,2]:
        if step==2:pre+=['weavetwo: and #127']
        label='weavego'+str(step)
        pre+=['sta '+label+'+1','lda (listptr),y','tax','iny','sty pointidx']
        # INY leaves N clear because each stream is below 128 bytes.
        if p['backend']=='thread':
            pre+=[label+': bpl weavebody'+str(step),'weavebody'+str(step)+':']
            pre+=(['jsr markonce','ldx pointid']+['inx']*step)*(p['run']-1)
            pre+=['jsr markonce','ldy pointidx','jmp weaveread']
        else:
            again='weavestep'+str(step)
            pre+=[again+': jsr markonce','ldx pointid',label+': cpx #0','beq weaveresume']+['inx']*step+['jmp '+again]
        if step==1 and p['backend']=='thread':
            # The long chain can exceed the range of BMI. Branch around JMP.
            i=pre.index('bmi weavetwo')
            pre[i:i+1]=['bpl weaveone','jmp weavetwo','weaveone:']
    if p['backend']=='loop':pre+=['weaveresume: ldy pointidx','jmp weaveread']
    return pre

def lower(src,T,D,pointers,domain,p):
    programs,dispatch,mapping,stats=plan(domain,p)
    T['sceneDispatch']=dispatch
    pre=decode(p)
    # Two equivalent ways of reaching a 16-heading row.
    if p['packing']=='pair':
        for k,shift in [('pmlo',0),('pmhi',8)]:
            T[k]=bytes(len(mapping))
            pointers[k]=('sceneDispatch',[16*r for r in mapping],shift)
    else:
        T['pmlo']=bytes((r*16)&255 for r in mapping)
        T['pmhi']=bytes(len(mapping))
        pointers['pmhi']=('sceneDispatch',[16*r for r in mapping],8)
        T['pageDispatch']=T.pop('sceneDispatch')
        pointers['pmhi']=('pageDispatch',pointers['pmhi'][1],8)
    i=src.index('ldx cellid\nlda pmlo,x',src.index('roadpaint:'))
    if p['backend']=='mask':
        for k in range(13):
            T['paintmask'+str(k)]=bytes(sum(128>>(j%8) for j in prog if j//8==k) for prog in programs)
        j=src.index('sta maskid',i)
        src=src[:i]+'\n'.join(pre)+'\n'+src[j:src.index('pmlo: .byte',j)]+src[src.index('paint8:',j):]
        stats['stream_bytes']=len(programs)*13
    else:
        for k in range(13):del T['paintmask'+str(k)]
        stream=bytearray()
        offsets=[]
        for prog in programs:
            token=tokenise(prog,p)
            if tuple(expand(token,p))!=prog:raise Reject('encoding',len(offsets))
            if len(token)>=128:raise Reject('span',len(token))
            offsets.append(len(stream))
            stream.extend(token)
        T['programs']=bytes(stream)
        stats['stream_bytes']=len(stream)
        for k,shift in [('programlo',0),('programhi',8)]:
            T[k]=bytes(len(offsets))
            pointers[k]=('programs',offsets,shift)
        src=src[:i]+'\n'.join(pre)+'\n'+src[src.index('markonce:',i):]
    return specialise(src,p),stats

def specialise(src,p):
    if p['project']=='call':return src
    # Share the projection tail with ordinary objects. The main entry
    # remains available for the second end of a dash.
    src=src.replace('objectview: jsr rotate0\n','objectview: jsr rotate0\nweaveproject:\n')
    if p['project']=='inline':
        # Skip a nested JSR by tail-calling a fresh copy of the common
        # projection with local return paths. Share the rotation selector.
        src=src.replace(' sta objectview+1',' sta weaveview+1\n sta objectview+1').replace(' sta objectview+2',' sta weaveview+2\n sta objectview+2')
        i=src.index(' jsr project\n',src.index('markonce:'))
        j=src.index('autojmp0skipmark:',i)
        block=src[src.index('objectview: jsr rotate0'):src.index('projfail:sec')]
        for label in ['objectview','weaveproject','qprojectpoint','projectleft','projcol','projfail']:
            block=block.replace(label,'weaveview' if label=='objectview' else 'inline'+label)
        src=src[:i]+block.replace(' cmp wallz,x\n rts',' cmp wallz,x\n bcc autojmp0skipmark\ninlineprojfail: rts')+src[j:]
    else:
        # Compile four camera-axis variants, with a general fallback.
        # The lateral/forward subtractions are exact for the four street
        # bearings. Keep both original endpoints for near dash refinement.
        init=[' ldx #4',' lda angle',' and #63',' bne weavechoose',' lda angle',' asl',' rol',' rol',' and #3',' tax',
              'weavechoose: lda weavevec,x',' sta weavejmp+1']
        src=src.replace('roadpaint:\n','roadpaint:\n'+'\n'.join(init)+'\n')
        body=['weavejmp: bpl weaveN','weaveN:']
        # Dispatch via a patched branch. The caller guarantees N clear
        # with LDX pointid (0..103). The general entry also uses project.
        body=[' ldx pointid']+body
        for idx,(tag,x,y) in enumerate([('N','objx','objy'),('E','objy','objx'),('S','objx','objy'),('W','objy','objx')]):
            if idx:body+=['weave'+tag+':']
            for coord,rev,target in [(x,idx in (1,2),'lateral'),(y,idx in (2,3),'objd')]:
                a,b=coord,'cam'+coord[-1]
                if rev:a,b=b,a
                body+=[' lda '+a,' sec',' sbc '+b,' sta '+target]
            body+=[' jsr weaveproject',' jmp weavetested']
        body+=['weaveG: jsr project','weavetested: bcc autojmp0skipmark',' rts','weavevec: .byte '+','.join('weave'+k+'-weaveN' for k in 'NESWG')]
        src=src.replace(' jsr project\n bcc autojmp0skipmark\n rts','\n'.join(body))
    return src
