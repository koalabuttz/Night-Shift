"""Three independent tests. No CPU speed inference from similarity or byte counts."""
import csv,json,numpy as np
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import linear_sum_assignment
DATA=Path('data')
def load(tag=''):
    with np.load(DATA/(tag+'drive.npz')) as z:return {k:z[k] for k in z.files if k!='image'}
def segment(d):return np.where((d['tick']>=31)&(d['tick']<345))[0]
def save(name,rows):
    with (DATA/(name+'.csv')).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def tiles(codes,font,ink):return np.column_stack((font[codes],ink)).reshape(25,40,9)
def continuum():
    d=load();rows=[];maps=[]
    for i in segment(d):
        assert d['cached'][i]==0 and (d['pal'][i]==d['prevpal'][i]).all()
        cur=tiles(d['codes'][i],d['font'][i],d['ink'][i])
        old=tiles(d['front'][i],d['prevfont'][i],d['prevink'][i])
        assert (d['back'][i]==d['codes'][i-2]).all()
        keep=(cur==old).all(axis=2);maps.append(keep)
        same=(d['codes'][i]==d['back'][i]).reshape(25,40)
        anycol=(cur[:,:,None,:]==old[:,None,:,:]).all(axis=(0,3)).any(axis=1)
        col=keep.all(axis=0)
        runs=np.count_nonzero((~same)&np.column_stack((np.ones(25,bool),same[:,:-1])))
        rows.append(dict(seq=i,tick=d['tick'][i],turned=int(d['angle'][i]!=d['angle'][i-1]),same_cells=keep.sum(),same_columns=col.sum(),any_columns=anycol.sum(),same_back_codes=same.sum(),same_back_columns=same.all(axis=0).sum(),write_runs=runs,geometry_cycles=d['geo'][i]))
    np.save(DATA/'same.npy',np.array(maps))
    save('continuum',rows)
    return {label:{k:round(float(np.mean([r[k] for r in sub])),3)for k in list(rows[0])[3:]}|dict(n=len(sub)) for label,sub in [('overall',rows),('steady',[r for r in rows if not r['turned']]),('turning',[r for r in rows if r['turned']])]}
def place(want,base,font,fixed):
    # Exactly one slot per distinct visible bitmap. Assignments minimize writes this frame.
    shapes,inverse,count=np.unique(want,axis=0,return_inverse=True,return_counts=True)
    inverse=inverse.reshape(-1)
    hits=np.bincount(256*inverse+base,minlength=256*len(shapes)).reshape(-1,256)
    diff=(shapes[:,None,:]!=font[None,:,:]).sum(axis=2)
    cost=count[:,None]-hits+diff
    cost[:,:fixed][diff[:,:fixed]>0]=1000000
    r,c=linear_sum_assignment(cost)
    assert np.array_equal(r,np.arange(len(shapes))) and cost[r,c].max()<1000000
    glyphs=font.copy();glyphs[c]=shapes
    page=c[inverse].astype(np.uint8)
    assert (glyphs[page]==want).all() and (glyphs[:fixed]==font[:fixed]).all()
    screenwrites=(base!=page).sum();glyphwrites=(glyphs!=font).sum()
    assert screenwrites+glyphwrites==cost[r,c].sum()
    return page,glyphs,screenwrites,glyphwrites
def loom():
    d=load();rows=[];ids=segment(d)
    for fixed in [192,0]:
        pages={int(d['buffer'][i]):d['back'][i].copy() for i in ids[:2]}
        font=d['prevfont'][ids[0]].copy()
        for j,i in enumerate(ids):
            key=int(d['buffer'][i]);old=pages[key]
            want=d['font'][i,d['codes'][i]]
            pages[key],font,screen,glyph=place(want,old,font,fixed)
            if fixed==192:
                mat=(d['codes'][i]!=d['back'][i]).sum()
                ink=(d['ink'][i]!=d['prevink'][i]).sum()
                ch=(d['font'][i]!=d['prevfont'][i]).sum()
                rows.append(dict(seq=i,tick=d['tick'][i],ink=ink,facet_screen=mat,facet_glyph=ch,facet_total=mat+ink+ch,loom_screen=screen,loom_glyph=glyph,loom_total=screen+glyph+ink))
            else:rows[j].update(free_screen=screen,free_glyph=glyph,free_total=screen+glyph+rows[j]['ink'])
    save('loom',rows)
    return {k:round(float(np.mean([r[k] for r in rows])),3)for k in list(rows[0])[2:]}
def pulse():
    out={};turns=[]
    for budget,prefix in [(19700,''),(17200,'17200-')]:
        runs={};states=[]
        for label,tag in [('facet',prefix),('pulse',prefix+'late-')]:
            d=load(tag)
            with (DATA/(tag+'physics.csv')).open() as f:sim=[{k:int(v)for k,v in x.items()}for x in csv.DictReader(f)]
            states.append([[x[k]for k in 'key px py speed yaw cyaw driving ride slide'.split()]for x in sim])
            starts=[x for j,x in enumerate(sim) if x['key']==21 and sim[j-1]['key']!=21]
            assert len(starts)==4
            dt=budget*50/1000;delays=[]
            for x in starts:
                # Start at the IRQ that consumes this physics sample, end just after page selection.
                t=x['time']
                pos=np.searchsorted(d['show'],t)
                assert d['rot'][pos-1]==0 and d['finepage'][pos-1]==96
                i=next(n for n in range(pos,len(d['show'])) if d['rot'][n]>0)
                assert d['finepage'][i] in [99,100] and d['sride'][i]==1 and d['active'][i]==1
                ms=(d['show'][i]-t)/dt
                turns.append(dict(budget=budget,build=label,onset=x['tick'],event=t,initial=pos-1,first_turn=i,display=d['show'][i],delay_ms=round(ms,2),art=d['finepage'][i],rotation=d['rot'][i]))
                delays.append(round(float(ms),2))
            idx=segment(d)
            runs[label]=dict(frames=len(idx),times=delays,mean_ms=round(float(np.mean(delays)),2),hz=round(len(idx)/12.56,2))
        runs['same_steps']=sum(a==b for a,b in zip(*states))
        assert len(states[0])==len(states[1])==424
        out[budget]=runs
    save('pulse',turns)
    return out
def run(name):return globals()[name]()
if __name__=='__main__':
    names=['continuum','loom','pulse']
    with ProcessPoolExecutor(3)as pool:results=dict(zip(names,pool.map(run,names)))
    report=json.dumps(results,indent=2)
    print(report);(DATA/'results.json').write_text(report+'\n')
