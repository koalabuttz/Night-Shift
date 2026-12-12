const {startCity,S}=require('./runtime')
let b=startCity()
const fs=require('fs'),assert=require('assert')
const g=JSON.parse(fs.readFileSync('flow_wide_loom/block/.build/city.json')).grid
function bad(x,y){return x>127||y>127||g[(x>>3)+16*(y>>3)]||(x>=116&&y>=40&&y<64)}
let n=12345; function rand(){n=(n*16807)%2147483647;return n/2147483647}
let ids=new Set(),max=0,actions=0,visible=0,wanted=0,slides=0,escape=0,hot=0,walk=0,hit=0;let last=0
for(let i=0;i<12000;i++){
 if(i%13===0)actions=[1,1,1,1,1,2,5,5,9,9,4,8,21,25,16,0][Math.floor(rand()*16)]
 b.step(actions)
 if(i%5===0){
    b.frame()
    assert(b.r('outcount')<=8,i)
    max=Math.max(max,b.r('outcount'));visible+=b.r('visibleN')
 }
 ids.add(b.r('ride'))
 let p=b.r('px'),q=b.r('py')
 if(bad(p,q))throw Error('player '+[i,p,q])
 if(bad(b.r('copx'),b.r('copyy')))throw Error('cop '+[i,b.r('copx'),b.r('copyy')])
 for(let k=0;k<7;k++)if(bad(b.m[S.fleetX+k],b.m[S.fleetY+k]))throw Error('car '+[i,k,b.m[S.fleetX+k],b.m[S.fleetY+k]])
 if(b.r('wanted'))hot++
 if(last&&!b.r('wanted')&&!b.r('stall'))escape++
 last=b.r('wanted')
 if(b.r('slide'))slides++
 if(!b.r('driving'))walk++
 if(b.r('impact')===11)hit++
}
console.log({ids,max,visible,hot,slides,walk,hit,escape,arrests:b.r('arrests')})
