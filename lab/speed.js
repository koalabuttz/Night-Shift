// Alternate order across pairs on one captured set of live VIC states.
const fs=require('fs'),assert=require('node:assert/strict')
const source=fs.readFileSync('runtime.js','utf8')
const prev=source.slice(0,source.indexOf(' const img=new'))+fs.readFileSync('original-pixels.js.txt','utf8')+source.slice(source.indexOf('    for(let i=7;',source.indexOf(' const img=new')))
const b=require('./runtime').startCity()
const a=Function('module',prev+';return startCity()')({})
const tape=require('./tour.json').flatMap(([k,n])=>Array(n).fill(k))
const timings=[[],[]]
for(const [i,k] of tape.entries()){
  for(const p of [a,b]){p.step(k);p.frame()}
  assert.deepEqual(a.pixels(),b.pixels())
  if(i%8)continue
  for(const j of i%16?[0,1]:[1,0]){
     const p=j?b:a
     let start=performance.now()
     for(let n=0;n<120;n++)p.pixels()
     let elapsed=(performance.now()-start)/120
     if(i>=40)timings[j].push(elapsed)
  }
}
let median=timings.map(v=>v.sort((a,b)=>a-b)[Math.floor(v.length/2)])
console.log(JSON.stringify({node:process.version,sameFrames:tape.length,pairs:timings[0].length,oldPixelMS:median[0],newPixelMS:median[1],speedup:median[0]/median[1]}))
