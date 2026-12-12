"""Differential test of the linked native ray kernels. No framebuffer shortcuts."""
import subprocess,base64,json
from pathlib import Path
from forge.oracle import raw,host

def payload(tree):
    prg,s=raw(tree)
    return dict(prg=base64.b64encode(prg).decode(),sy=s)

def audit(tree='joy'):
    js=host().split('const crypto=')[0]
    js=js.replace('return {time:()', '''function place(cx,cy,cell){
        m[S.camx]=cx;m[S.camy]=cy;m[S.camcell]=cell
        m[S.cellid]=m[S.openindex+cell];m[S.angle]=0;m[S.column]=0
        pc=S.nextcol;run(S.fresh_ray)
    }
    function single(a){
        y=a;pc=S.fresh_ray;run(S.windowcolumn)
    }
    return {place,single,time:()''')
    js+="""
const [p,q]=JSON.parse(require('fs').readFileSync(0))
const cpu=e=>load(e.sy,Buffer.from(e.prg,'base64'))
const a=cpu(p),b=cpu(q)
const fields='side mat wallgap wallbay rawdist depth ax ay stepx stepy repeated'.split(' ')
const la=fields.map(k=>p.sy[k]),lb=fields.map(k=>q.sy[k])
let origins=0,rays=0,extra=0,glass=0
for(let y=0;y<128;y++)for(let x=0;x<128;x++){
 const cell=(y>>3)*16+(x>>3)
 if(a.m[p.sy.city+cell]||(x>=116&&y>=40&&y<64))continue
 origins++
 a.place(x,y,cell);b.place(x,y,cell)
 // Go around the compass once. Then use the reverse order with a
 // two-step stride to stress previous-hit and quadrant invalidation.
 for(let j=0;j<384;j++){
    const dir=(j<256?j:255-2*(j-256))&255
    a.single(dir);b.single(dir)
    for(let i=0;i<fields.length;i++){
       if(a.m[la[i]]!==b.m[lb[i]])throw Error(JSON.stringify({x,y,j,dir,field:fields[i],expected:a.m[la[i]],actual:b.m[lb[i]]}))
    }
    if(j<256){rays++;if(a.m[p.sy.mat]===6)glass++}else extra++
 }
}
if(origins!==7904||rays!==2023424)throw Error('coverage error')
console.log(JSON.stringify({origins,rays,extra,glass,fields}))
"""
    return json.loads(subprocess.check_output(['node','-e',js],input=json.dumps([payload('play'),payload(tree)]).encode()))
if __name__=='__main__':
    import sys
    print(json.dumps(audit(*sys.argv[1:]),indent=2))
