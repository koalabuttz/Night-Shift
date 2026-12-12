from population import *
from demo import make
from pathlib import Path
import random,subprocess,base64
def test_file(version):return base64.b64encode(make(version)).decode()
rng=random.Random(1)
cases=[[rng.randrange(65536),rng.randrange(65536),rng.randrange(32768),rng.randrange(2)] for i in range(4096)]
cases+=[[0x9358,t,0x4826,z] for t in (0,32768) for z in (0,1)]
page=Path('Night-Shift-Residents.html').read_text()
script=page.split('<script>')[1].split('</script>')[0]
test='''
const assert=require('assert'),fs=require('fs')
let createCanvas
try{createCanvas=require('@napi-rs/canvas').createCanvas}
catch{createCanvas=()=>({getContext:()=>new Proxy({},{get:()=>()=>{}})})}
const els={map:createCanvas(768,768)}
const document={getElementById:id=>els[id]??(els[id]={style:{}}),createElement:()=>createCanvas(768,768)}
'''+script+'''
assert.equal($('count').textContent,84)
if(graph.toBuffer)fs.writeFileSync('frames/map.png',graph.toBuffer('image/png'))
$('skip').onclick();assert.equal($('xy').textContent,'109, 48')
$('example').onclick();$('greet').onclick()
assert.equal($('xy').textContent,'109, 42')
$('skip').onclick();assert.equal($('xy').textContent,'109, 42')
$('pop').onchange({target:{value:32768}});$('example').onclick()
assert.equal($('count').textContent,176)
$('load').onclick();assert.equal(pop,16384)
assert(met.has(0x4826))
$('skip').onclick();assert.equal($('xy').textContent,'109, 42')
const diskData='''+json.dumps([test_file('fine'),test_file('play')])+'''
for(let i=0;i<2;i++){
 const name=i?'play':'fine'
 for(const bytes of [Buffer.from(diskData[i],'base64'),fs.readFileSync('results/'+name+'-4826.seq')]){
   $('example').onclick();load(bytes)
   assert($('match').textContent.startsWith('Opened save'))
   assert.equal($('xy').textContent,'109, 42')
   assert.equal(pop,i?16384:32768)
   assert.equal(met.size,1);assert(met.has(focusID))
 }
}
$('next').onclick();$('locate').onclick()
assert(person(focusID).state>=2)
const cases='''+json.dumps(cases)+'''
console.log(JSON.stringify(cases.map(([s,t,u,m])=>{seed=s;tick=t;hold=null;met=new Set(m?[u]:[]);let p=person(u);return [p.r,p.n,p.trait,p.state,p.X,p.Y]})))
'''
got=json.loads(subprocess.run(['node'],input=test,text=True,check=True,stdout=subprocess.PIPE).stdout)
assert len(got)==len(cases)
for a,b in zip(cases,got):assert tuple(b)==at(*a),(a,b,at(*a))
print('Node with simulated DOM. Sample wave, clock skip, both population sizes, SEQ files, disk directory fixtures and next walk passed.')
print(len(got),'JavaScript schedule queries agree with Python.')
