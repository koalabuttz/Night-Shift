// Exercise the released sprite selector through the native main loop.
const {startCity}=require('./runtime'),S=require('./joy/block/.build/symbols.json'),assert=require('node:assert/strict')
const b=startCity(41,{},true),m=b.m
const sprites=m.slice(0x5200,0x5300),ped=m.slice(0x5800,0x5c00)
const read=(k,i=0)=>m[S[k]+i], hero=()=>[...m.slice(S.fptr,S.fptr+read('outcount'))].filter(v=>v>=72&&v<76)
const poses=new Set(),faces=new Set()
assert.equal(b.r('px'),32);assert.equal(b.r('py'),24)
assert.equal(b.r('ticks'),166);assert.equal(b.r('clockH'),1)
assert.equal(b.r('ride'),255)
let hits=0
for(let i=0;i<128;i++){
   if(i)b.step(i>31&&i<=67?1:0)
   b.frame()
   if(i===0)assert.equal(b.r('visibleN'),4)
   hits+=read('fastpass')
   if(!b.r('speed'))assert.deepEqual(hero(),[72])
   else for(const id of hero())poses.add(id)
   for(let k=0;k<read('outcount');k++){
     let ptr=read('fptr',k);if(ptr>=96&&ptr<=111)faces.add((ptr-96)>>2)
   }
}
assert.equal(poses.size,4);assert.equal(faces.size,4);assert(hits>=60)
b.frame(16);assert(b.ledger);b.resume();assert.equal(read('fastpass'),0)
b.frame(64);assert.equal(b.r('diskStatus'),5)
b.frame();assert.equal(read('fastpass'),0)
b.frame(8);assert.equal(b.r('diskStatus'),5)
b.frame();assert.equal(read('fastpass'),0)
assert.deepEqual(m.slice(0x5200,0x5300),sprites);assert.deepEqual(m.slice(0x5800,0x5c00),ped)
console.log('Fire start, stopped driver, four moving poses, ledger and save/load invalidation, sprite banks OK.',{hits,faces})
