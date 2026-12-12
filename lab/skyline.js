// Separate world-design experiment, restricted to the height vector.
// Sites and facades are immutable. Start every trial from a clean CPU boot.
const req=JSON.parse(require('node:fs').readFileSync(0,'utf8'))
const s=req.symbols,program=Buffer.from(req.prg,'base64')
const reference=req.proposals[0],report=[]
function render(heights,poses,base){
  const b=load(s,program),out=[],totals=[],changes=[]
  if(String(b.m.slice(s.heights+1,s.heights+6))!==String(reference))throw Error('wrong scene')
  b.m.set(heights,s.heights+1)
  for(let i=0;i<poses.length;i++){
    for(let [k,v] of Object.entries(poses[i]))b.m[s[k]]=v
    b.frame()
    const frame=Buffer.from(b.pixels())
    const depth=b.m.slice(s.wallz,s.wallz+40)
    const state=['camx','camy','angle','eye','px','py','yaw','driving','ride','wanted','visibleN','outcount'].map(k=>b.r(k))
    if(!base)out.push({frame,depth,state})
    let changed=0
    if(base){
      if(String(depth)!==String(base[i].depth)||String(state)!==String(base[i].state))throw Error('unapproved geometry or state change')
      const img=new Uint32Array(frame.buffer,frame.byteOffset,64000)
      const raw=base[i].frame,ref=new Uint32Array(raw.buffer,raw.byteOffset,64000)
      for(let k=0;k<64000;k++)if(img[k]!==ref[k])changed++
    }
    totals.push(b.time()[0]);changes.push(changed)
  }
  return {out,totals,changes}
}
const avg=a=>a.reduce((a,b)=>a+b,0)/a.length
function trial(h,poses,base){
  const {changes,totals}=render(h,poses,base)
  return {heights:h,cycles:avg(totals),maxCycles:Math.max(...totals),meanDelta:avg(changes)/64000,
          maxDelta:Math.max(...changes)/64000,peak:changes.indexOf(Math.max(...changes))}
}
const base=render(reference,req.train).out
for(let h of req.proposals){
  const rec=trial(h,req.train,base)
  rec.feasible=rec.meanDelta<=req.meanDelta&&rec.maxDelta<=req.maxDelta
  report.push(rec)
}
const chosen=report.filter(r=>r.feasible).sort((a,b)=>a.cycles-b.cycles)[0]
const held=render(reference,req.held).out
const validation=[reference,chosen.heights].map(h=>trial(h,req.held,held))
console.log(JSON.stringify({report,chosen,validation,meanDelta:req.meanDelta,maxDelta:req.maxDelta}))
