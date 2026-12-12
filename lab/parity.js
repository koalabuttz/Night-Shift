const {startCity}=require('./runtime')
const fs=require('fs'),assert=require('assert')
function csv(path){
  const [hd,...lines]=fs.readFileSync(path,'utf8').trim().split(/\r?\n/),header=hd.split(',')
  return lines.map(line=>Object.fromEntries(line.split(',').map((v,i)=>[header[i],Number(v)])))
}
for(let budget of [19700,17200]){
  const c=startCity()
  let ticks=csv('data/tempo-'+budget+'-tour-ticks.csv')
  for(const t of ticks){
    c.stream(t.key,budget)
    for(let f of ['px','py','yaw','cyaw','speed','ride','driving','impact','contact','wanted','slide','arrests'])
       assert.strictEqual(c.r(f),t[f],f+' tick '+t.tick)
    assert.strictEqual(c.timing.spent,t.end,'time at tick '+t.tick)
    if(t.live){assert.strictEqual(c.m[0x43f8+c.m[require('./runtime').S.pulseSlot+1]],t.art)}
  }
  for (const [counter, field] of [["updates","change"],["feet","foot"],["lights","lamp"],["dials","meter"]]) {
    assert.strictEqual(c.timing[counter], ticks.reduce((sum,t)=>sum+t[field],0),counter)
  }
  console.log('matched',budget,c.timing)
}
