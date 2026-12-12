"""Single-file lab instrument. Read the actual table bus addresses at 6510 load instructions."""
from pathlib import Path
from forge.oracle import host,raw
from forge.evolve import rank
from brief import read
import json,base64,csv

def binary(tree):
    prg,sy=raw(tree)
    needed='mainloop releasef1 exitf1 keylast geometry roadpaint actors column fresh_ray camx camy angle city openindex walkray facetX0 facetY0 facetX1 facetY1 solid side wallgap ax ay stepx stepy windowcolumn depth mat rayoff px py cyaw yaw driving ride ticks clockH speed validscene fastpass wallbay'.split()
    return dict(prg=base64.b64encode(prg).decode(),s={k:sy[k] for k in needed if k in sy})

def build():
    js=host().split('const crypto=')[0]
    js=js.replace('function load(S,program){','function load(S,program,watch){')
    js=js.replace('switch(m[pc++])',"""if(watch) {
        const i=m[S.column]
        if(pc===S.fresh_ray)watch[i]={steps:[],from:i}
        if(pc===S.facetX0||pc===S.facetY0||pc===S.facetX1||pc===S.facetY1){
           const index=(pc===S.facetX0||pc===S.facetY0)?x:y
           const addr=m[pc+1]+256*m[pc+2]+index
           const v=m[addr]
           watch[i].steps.push({addr,src:index,v,bank:pc===S.facetX0||pc===S.facetY0?0:1,axis:pc===S.facetX0||pc===S.facetX1?"X":"Y",cell:v>=128?m[S.solid+v-128]:null})
        }
        if(pc===S.windowcolumn){
           if(!watch[i])watch[i]={...watch[i-1]}
           for(const k of ['side','wallgap','ax','ay','stepx','stepy','depth','mat','wallbay'])watch[i][k]=m[S[k]]
        }
      }
      switch(m[pc++])""")
    b,m,summary,rows=read(Path('runs/facet'))
    good=sorted([r for r in rows if r['status']=='pass'],key=lambda r:(rank(r),r['id']))
    assert good[0]['id']==summary['winner']
    obs=dict(lean=binary('play'),facet=binary('joy'),base=b['mean'],front=summary['frontier'],
             good=[{k:v for k,v in r.items() if k not in ('times','binary')} for r in good],
             regions=list(csv.DictReader(Path('proof/columns.csv').open())))
    data=json.dumps(obs,separators=(',',':')).replace('<',r'\u003c')
    html=Path('explorer.html.in').read_text().replace('@DATA@',data).replace('@CPUHOST@',js)
    Path('Night-Shift-Facet-Explorer.html').write_text(html)
if __name__=='__main__':build()
