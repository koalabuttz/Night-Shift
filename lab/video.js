// Record game pixels for a joystick tape. The only input is the five-bit port.
const {startCity,S}=require('./runtime'),fs=require('fs')
const stream=fs.openSync('tape.rgba','w')
const b=startCity(),tape=require('./tour.json').flatMap(([k,n])=>Array(n).fill(k))
let events=[],trace=[]
for(let [i,k] of tape.entries()){
 b.step(k);b.frame()
 fs.writeSync(stream,b.pixels())
 events.push([...b.io.slice(1024,1045)])
 trace.push([i+1,k,b.r('px'),b.r('py'),b.r('ride'),b.r('wanted'),b.r('impact'),b.r('contact'),b.r('slide'),b.r('arrests'),b.r('visibleN'),b.r('passgate'),b.r('outcount'),b.m.slice(S.broken,S.broken+10).filter(Boolean).length])
}
fs.closeSync(stream)
fs.writeFileSync('proof/audio.json',JSON.stringify(events))
fs.writeFileSync('proof/tour.csv','tick,buttons,px,py,ride,wanted,impact,contact,slide,arrests,people,dodges,sprites,broken\n'+trace.map(r=>r.join(',')).join('\n')+'\n')
