"""Measure geometry between executed labels in the real packaged program."""
from forge.oracle import raw,host
from forge.routes import routes
from pathlib import Path
import subprocess,json,base64,collections
def trace(tree):
    prg,sy=raw(tree)
    fields=['geometry','fresh_ray','project_column','windowcolumn','coverage','projectface','postface','drawcolumn','nosky','noground','skiprim','neonsign','deckskip','roadpaint']
    extra=['projectbay','windowend','freshscale','refreshband','walkray','firstx','firsty','runface','glidehit','keepend','same_start','installed','postground','no_reuse','trimroof','newplane','glidewrite']
    extra+= [k for k in ['facetjump','facethit','facetcopy','facetpair','facetenter','facetstrip'] if k in sy]
    extra=[k for k in extra if k in sy]
    code=host().split('const crypto=')[0]
    code="let taps=[];\n"+code.replace('switch(m[pc++])','if (marks[pc]) taps.push([marks[pc],ticks]);switch(m[pc++])')
    code+="""
const data=JSON.parse(require('fs').readFileSync(0)),marks={}
for(const name of data.labels){if(!data.sy[name])throw Error(name);marks[data.sy[name]]=name}
const b=load(data.sy,Buffer.from(data.prg,'base64'))
for(const pose of data.poses){
 for(const [k,v] of Object.entries(pose))b.m[data.sy[k]]=v
 taps=[]
 b.frame()
 console.log(JSON.stringify(taps))
}
"""
    req=dict(poses=routes('train'),prg=base64.b64encode(prg).decode(),sy=sy,labels=fields+extra)
    data=subprocess.check_output(['node','-e',code],input=json.dumps(req).encode())
    spent=collections.Counter()
    calls=collections.Counter()
    n=0
    for line in data.splitlines():
        last=None
        for k,t in json.loads(line):
            calls[k]+=1
            if k not in fields:continue
            if last is not None:spent[last]+=t-cur
            if k=='roadpaint':break
            last,cur=k,t
        n+=1
    report=dict(cycles={k:round(v/n,2) for k,v in spent.items()},visits={k:round(v/n,2) for k,v in calls.items()},mean=sum(spent.values())/n)
    return report
if __name__=='__main__':
    import sys
    for name in sys.argv[1:] or ['play','joy']:
        stats=trace(name)
        print(name,stats)
        Path('proof/'+name+'-profile.json').write_text(json.dumps(stats,indent=2)+'\n')
