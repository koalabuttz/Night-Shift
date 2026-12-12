const b=require('./runtime').startCity(),ref=require('./proof/reference.json'),assert=require('assert'),hash=require('crypto')
const H=x=>hash.createHash('sha256').update(x).digest('hex')
let j=0
ref.keys.forEach((k,i)=>{
 b.step(k)
 if(i%5===0){
    b.frame()
    const pix=Buffer.from(b.pixels()).filter((v,i)=>i%4!==3)
    let have=[H(pix),[...b.m.slice(768,782),...b.m.slice(0x360,0x3a3),b.r('ticks'),b.r('visibleN')]]
    assert.deepStrictEqual(have,ref.data[j++],'at tick '+i+' / '+have[0]+' '+ref.data[j-1][0])
 }
})
b.frame(64);assert.deepStrictEqual(b.files.NSJOYRIDEA,ref.save)
console.log(j,'RGB screen hashes and matching player, fleet, clock, pursuit, props, visible count and end save file exactly equal across CPU implementations.')
