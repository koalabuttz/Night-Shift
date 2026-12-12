// Boot Footwork with port 2 fire held. Give Joyride the same opening pose.
const fs=require('fs'),assert=require('node:assert/strict')
const pre=fs.readFileSync('runtime.js','utf8')
const P=require('./play/block/.build/symbols.json'),S=require('./joy/block/.build/symbols.json')
const previous=pre.replace(/const S=.*?, C=/,'const S='+JSON.stringify(P)+', C=').replace(/atob\('[^']+'/,"atob('"+fs.readFileSync('play/block/.build/extracted.prg').toString('base64')+"'")
const a=Function('module',previous+';return startCity()')({})
const b=require('./runtime').startCity(0x9358,{},true)
for(const k of ['px','py','yaw','cyaw','ride','driving','ticks','clockH','lastbutton'])a.m[P[k]]=b.m[S[k]]
const out=fs.openSync('compare.rgba','w')
fs.writeFileSync('sprites.bin',Buffer.concat([a.m.slice(0x4000,0x6800),b.m.slice(0x4000,0x6800)]))
for(let i=0;i<128;i++){
 if(i){
    const key=i<28?0:i<62?1:i<73?4:i<101?1:0
    a.step(key);b.step(key)
 }
 a.frame();b.frame()
 for(const k of ['px','py','yaw','cyaw','speed','ride','visibleN'])assert.equal(a.r(k),b.r(k))
 fs.writeSync(out,a.pixels());fs.writeSync(out,b.pixels())
}
fs.closeSync(out)
