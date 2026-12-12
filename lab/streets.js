// Load each packaged binary from the same boot vector in the JS CPU host.
// Compare the visible character bitmap and colour even if slots differ.
const fs=require('fs'),assert=require('node:assert/strict')
const pre=fs.readFileSync('runtime.js','utf8')
const symbols=key=>JSON.parse(fs.readFileSync(key+'/block/.build/symbols.json','utf8'))
const testTree=process.argv[2]||'joy'
const P=symbols('play'),S=symbols(testTree)
const previous=pre.replace(/const S=.*?, C=/,'const S='+JSON.stringify(P)+', C=').replace(/atob\('[^']+'/,"atob('"+fs.readFileSync('play/block/.build/extracted.prg').toString('base64')+"'")
const before=Function('module',previous+';return startCity')({})
const candidate=pre.replace(/const S=.*?, C=/,'const S='+JSON.stringify(S)+', C=').replace(/atob\('[^']+'/,"atob('"+fs.readFileSync(testTree+'/block/.build/extracted.prg').toString('base64')+"'")
const after=Function('module',candidate+';return startCity')({})
let a=before(),b=after()
let seed=122630,changed=0,skipped=0,signs=0,people=0
const rand=n=>Math.floor(((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)*n)
const same=(j)=>{
  const left=16384+(a.io[24]>>4)*1024,right=16384+(b.io[24]>>4)*1024
  for(let i=0;i<1000;i++){
    let c=a.m[left+i],d=b.m[right+i]
    const check=a.io[2048+i]===b.io[2048+i]
    let same=true
    for(let k=0;k<8;k++)if(a.m[18432+c*8+k]!==b.m[18432+d*8+k])same=false
    if(!same||!check)throw Error('Street mismatch '+JSON.stringify({j,x:b.r('px'),y:b.r('py'),h:b.r('yaw'),car:b.r('driving'),cell:i,c,d,ink1:a.io[2048+i],ink2:b.io[2048+i],fast:b.m[S.fastpass]}))
  }
  for(let i=0;i<40;i++)assert.equal(a.m[P.wallz+i],b.m[S.wallz+i])
  for(let k of ['visibleN','outcount','walkN','acount'])assert.equal(a.m[P[k]],b.m[S[k]])
  for(let k=0;k<16;k++)if(a.io[21]&(1<<(k>>1)))assert.equal(a.io[k],b.io[k])
  for(let field of [16,21,23,29])assert.equal(a.io[field],b.io[field])
  for(let k=0;k<b.r('outcount');k++){
    assert.equal(a.io[39+k],b.io[39+k])
    let ptr=a.m[left+1016+k],upd=b.m[right+1016+k]
    if((ptr>=72&&ptr<=75)||(ptr>=96&&ptr<=111)||(ptr>=148&&ptr<=155))people++
    for(let n=0;n<63;n++)assert.equal(a.m[16384+ptr*64+n],b.m[16384+upd*64+n],'object pixels '+[j,k,ptr,upd,n])
  }
  if(!Buffer.from(a.pixels().buffer).equals(Buffer.from(b.pixels().buffer)))throw Error('Final RGBA mismatch '+j)
  if(b.m[S.fastpass])skipped++
  else changed++
  signs+=b.m[S.signs]
}
let places=0
for(let j=0;j<3000;j++){
 let x,y
 do{x=rand(128);y=rand(128)}while(b.m[S.city+(y>>3)*16+(x>>3)]||(x>=116&&y>=40&&y<64))
 let angle=rand(256),car=rand(2),t=rand(65536),speed=rand(8),yaw=(angle+rand(49)-24)&255
 for(let n of [0,5,20]){
   const state={px:x,py:y,cyaw:angle,yaw,driving:car,ride:car?j%7:255,ticks:t+n&255,clockH:t+n>>8&255,speed}
   for(const [key,v] of Object.entries(state)){a.m[P[key]]=v;b.m[S[key]]=v}
   a.frame();b.frame();same(j)
 }
 places++
}
console.log('Random locations and times',{places,changed,skipped,signs,people})
let turns=0
// Cross both lips of the raised road, including an immediate direction
// reversal. Change bearing independently of the driver as the camera lags.
for(let [x,y] of [[43,100],[49,100],[62,99],[67,102],[74,100],[88,100],[97,66],[115,51],[91,40],[32,24]]) {
 for(let n=0;n<128;n++){
   let dir=4*(n<64?n:127-n)
   const car=(n>>6)&1
   for(let [key,v] of Object.entries({px:x,py:y,cyaw:dir,yaw:(dir+(car?23:-19))&255,ride:car?1:255,driving:car,ticks:2*n,speed:car?6:3})){
     a.m[P[key]]=v;b.m[S[key]]=v
   }
   a.frame();b.frame();same('turn '+x+','+y+','+n);turns++
 }
}
let drive=0
a=before();b=after()
for(const [button,duration] of require('./tour.json')){
 for(let n=0;n<duration;n++){
    a.step(button);b.step(button);a.frame();b.frame();same('tour '+drive);drive++
 }
}
console.log('Reversal probes and taxi inputs',{turns,drive,total:changed+skipped,changed,skipped})

// Hold a view across patrol, escape and arrest changes. Force the
// reference to draw even when idle. Compare against the live cache.
a=before();b=after()
const begin=skipped
let probes=0
for(let j=0;j<240;j++){
    let x,y
    do{x=rand(128);y=rand(128)}while(b.m[S.city+(y>>3)*16+(x>>3)]||(x>=116&&y>=40&&y<64))
    let h=rand(64)*4,car=rand(2),t=rand(65536)
    for(let [wanted,escape,stall] of [[0,0,0],[1,196,0],[1,191,0],[1,180,0],[1,179,0],[1,94,0],[2,66,0],[3,65,0],[3,1,0],[0,0,55],[0,0,20],[0,0,1],[0,0,0],[0,0,0]]){
        const state={px:x,py:y,cyaw:h,yaw:h,driving:car,ride:car?1:255,speed:0,
                     ticks:t&255,clockH:(t>>8)&255,wanted,escape,stall}
        for(let [k,v] of Object.entries(state)){a.m[P[k]]=v;b.m[S[k]]=v}
        a.m[P.validscene]=0
        a.frame();b.frame();same('patrol '+j+' '+t)
        t+=5;probes++
    }
}
console.log('Patrol holds against forced full draws',{probes,hits:skipped-begin,total:changed+skipped,changed,skipped})

// Force consecutive street updates for translated walls, then reverse,
// rotate one step off-axis, and return to the same site. Preserve cache
// contents when teleporting between unrelated sites to stress the tags.
let samples=0,hits=0,fills=0,offaxis=0
a=before();b=after()
const streets=[[0,32,23,98],[0,94,26,98],[0,101,24,99],
               [64,24,15,112],[64,66,32,94],[64,101,19,109]]
for(let [dir,center,lo,hi] of streets)for(let lane=-3;lane<=3;lane++)
 for(let sign of [1,-1])for(let t=lo;t<=hi;t+=2){
   const d=sign===1?t:hi+lo-t
   let x=dir?d:center+lane,y=dir?center+lane:d
   if(b.m[S.city+(y>>3)*16+(x>>3)])continue
   let base=(dir+(sign===1?0:128))&255
   for(let h of ((t-lo)%26?[base]:[base,(base+4)&255,(base+128)&255,base])){
     const car=(lane+4)&1
     const st={px:x,py:y,driving:car,ride:car?1:255,cyaw:h,yaw:h,ticks:samples&255,
               clockH:samples>>8,speed:5,validscene:0}
     for(let [k,v] of Object.entries(st)){a.m[P[k]]=v;b.m[S[k]]=v}
     a.frame();b.frame();same('slide '+samples)
     assert.equal(b.m[S.postface],0xa6)
     assert.equal(b.m[S.postface+1],S.column)
     const H=b.profiles.filter(k=>k===1).length,F=b.profiles.filter(k=>k===2).length
     if(h%64){assert.equal(H+F,0);offaxis++}
     hits+=H;fills+=F;samples++
   }
 }
assert(hits>1000&&fills>500&&offaxis>0)
console.log('Translations, reversals and re-entry',{samples,hits,fills,offaxis,total:changed+skipped})
