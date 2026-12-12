const crypto=require('node:crypto'),rl=require('node:readline').createInterface({input:process.stdin})
let poses,reference=[]
const hex=data=>crypto.createHash('sha256').update(data).digest('hex')
function attempt(req){
 const s=req.symbols,b=load(s,Buffer.from(req.prg,'base64')),times=[],hashes=[],cameras=[]
 if(req.poses){poses=req.poses;reference=[]}
 for(let i=0;i<poses.length;i++){
   const pose=poses[i]
   for(const [key,v] of Object.entries(pose)){
     if(!Number.isInteger(s[key]))throw Error('unknown pose field')
     b.m[s[key]]=v
   }
   b.frame()
   if(b.r('fastpass'))throw Error('stationary shortcut on forced view')
   const pix=Buffer.from(b.pixels().buffer)
   const camera=['camx','camy','angle','eye'].map(k=>b.r(k))
   const z=Buffer.from(b.m.slice(s.wallz,s.wallz+40))
   const state=['px','py','ride','yaw','speed','ticks','clockH','visibleN','outcount','acount','wanted','arrests'].map(k=>b.r(k))
   const frame={pix:Buffer.from(pix),z,state,camera}
   if(req.poses)reference.push(frame)
   else{
     const prev=reference[i]
     if(!pix.equals(prev.pix)){
       let j=0,count=0
       for(let k=0;k<pix.length;k+=4)if(pix.readUInt32LE(k)!==prev.pix.readUInt32LE(k)){
          if(!count)j=k;count++
       }
       return {error:'pixel',frame:i,pose,camera,x:(j/4)%320,y:Math.floor(j/1280),pixels:count,
               expected:prev.pix.toString('hex',j,j+4),got:pix.toString('hex',j,j+4)}
     }
     if(!z.equals(prev.z)||String(state)!==String(prev.state)||String(camera)!==String(prev.camera))
       return {error:'state',frame:i,pose,camera}
   }
   if(req.full||req.poses)hashes.push(hex(pix))
   times.push(b.time());cameras.push(camera)
 }
 return {times,hashes,cameras}
}
rl.on('line',l=>{
 try{console.log(JSON.stringify(attempt(JSON.parse(l))))}
 catch(e){console.log(JSON.stringify({error:'machine',detail:String(e)}))}
})
