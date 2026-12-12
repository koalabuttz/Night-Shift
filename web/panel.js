const $=id=>document.getElementById(id)
const screen2=$('screen').getContext('2d',{alpha:false}), mini=$('map').getContext('2d'), hex=n=>n.toString(16).toUpperCase().padStart(4,'0')
const types=['Coupe','Taxi','Panel van','Sport compact','Coupe','Taxi','Panel van'],coats=['#fa879c','#fff197','#86e2de','#9eff93','#df7cf0','#f49858','#98a1ff']
let disk={},paused=false,started=false,controls=new Set(),pointers=new Map(),lastTime=0,balance=0,flashUntil=0,message='',sound=null,synthetic=0
const storage='nightshift.tempo.disk.1'
const slots=['NSJOYRIDEA','NSJOYRIDEB']
function validDisk(d){
 if(!d||typeof d!=='object'||Array.isArray(d)||Object.keys(d).some(k=>!slots.includes(k)))throw Error()
 for(let f of Object.values(d)){
  if(!Array.isArray(f)||f.length>2500||!f.every(x=>Number.isInteger(x)&&x>=0&&x<256))throw Error()
 }
 return d
}
try{disk=validDisk(JSON.parse(localStorage.getItem(storage)||'{}'))}catch{}
let city=startCity(0x9358,disk)
const tour=@TOUR@.flatMap(([k,n])=>Array(n).fill(k))
let demoAt=-1,budget=19700,live=true,sequence=0
function takeover(){
 if(demoAt>=0){demoAt=-1;say('Your turn',1000)}
}
function showTiming(){
 $('rate').textContent=budget?'CPU '+(budget===19700?'19,700':'17,200'):'Fast · 25 Hz'
 $('split').disabled=!budget
 $('split').textContent=live?'Live layers':'Hold layers'
 $('split').setAttribute('aria-pressed',String(live&&!!budget))
 const {updates,feet,lights,dials}=city.timing
 $('clockinfo').textContent=!budget?'Full frame':!live?'Scene locked':!started?'25 Hz · 6.25 Hz':city.ledger?'Ledger':(updates+feet+lights+dials)+' changes'
 $('layerstats').textContent=`Car ${updates}   ·   Feet ${feet}   ·   Lights ${lights}   ·   Revs ${dials}`

}
$('rate').onclick=()=>{
 if(city.ledger)return
 city.finish()
 budget=budget===19700?17200:budget===17200?0:19700
 showTiming()
}
$('split').onclick=()=>{live=!live;showTiming()}
$('demo').onclick=()=>{
 if(demoAt>=0){takeover();paint();return}
 if(started){say('New drive resets your city');paint();return}
 clear();city=startCity(0x9358,disk);balance=0;sequence=0;started=true;paused=false;demoAt=0;paint()
}

$('launch').onclick=()=>$('demo').click()
$('crossing').onclick=()=>{
 if(started)return
 clear();city=startCity(0x9358,disk,true)
 city.frame();sequence=0;balance=0;started=true;paused=false;demoAt=-1
 say('Sunset crossing · X to wave',2800);paint()
}
const r=k=>city.r(k), fileLabel=()=>hex(r('seedL')+256*r('seedH'))
const mapbg=document.createElement('canvas');mapbg.width=mapbg.height=384
const bg=mapbg.getContext('2d')
bg.fillStyle='#100e20';bg.fillRect(0,0,384,384)
function road(x,y,u,v){
 bg.strokeStyle='#393052';bg.lineWidth=16;bg.beginPath();bg.moveTo(x*3,y*3);bg.lineTo(u*3,v*3);bg.stroke()
 bg.strokeStyle='#746590';bg.lineWidth=1;bg.setLineDash([6,6]);bg.stroke();bg.setLineDash([])
}
for(let x of [32,100])road(x,24,x,100)
for(let y of [24,67,100])road(y===67?32:11,y,y===67?100:116,y)
for(let i=0;i<256;i++){
 const x=i%16*24,y=(i>>4)*24,k=city.m[S.city+i]
 if(k){bg.fillStyle=['','#2c2948','#302747','#2d2c50','#463159','#36233e','#4d2b4a'][k];bg.fillRect(x+1,y+1,22,22);bg.fillStyle='#594465';bg.fillRect(x+1,y+1,22,2)}
}
function radar(){
 const g=mini,z=city.m
 g.save();g.translate(0,384);g.scale(1,-1);g.drawImage(mapbg,0,0)
 for(let i=0;i<7;i++)if(i!==r('ride')){
   let x=z[S.fleetX+i]*3,y=z[S.fleetY+i]*3
   g.fillStyle='#0c0b16';g.fillRect(x-7,y-7,14,14);g.fillStyle='#fff197';g.fillRect(x-5,y-5,10,10)
 }
 g.fillStyle=r('wanted')&&(r('ticks')&4)?'#7eaeff':'#ff8297';g.strokeStyle='#0c0b16';g.lineWidth=3;g.beginPath();g.arc(r('copx')*3,r('copyy')*3,9,0,2*Math.PI);g.fill();g.stroke()
 g.save();g.translate(r('px')*3,r('py')*3);g.rotate(-r('yaw')*Math.PI/128);g.fillStyle='#88f1d6';g.lineWidth=5;g.lineJoin='round';g.beginPath();g.moveTo(0,17);g.lineTo(-11,-12);g.lineTo(0,-7);g.lineTo(11,-12);g.closePath();g.stroke();g.fill();g.restore()
}
function say(s,ms=2300){message=s;flashUntil=performance.now()+ms}
let canvasImage
const profileInk=['#88f1d6','#a39acf','#fff197']
const track=$('track').getContext('2d')
function showProfiles(){
 const held=!!r('fastpass'), n=city.profiles.reduce((a,k)=>a+(k===0),0)
 const info=city.ledger?'Ledger':held?'Street held':n+' / 40 shared'
 $('tracecount').textContent=info
 if(!$('reuse').open)return
 track.clearRect(0,0,400,10)
 for(let j=0;j<40;j++){
   const k=city.ledger||held?-1:city.profiles[j]
   track.fillStyle=profileInk[k]||"#676181"
   track.fillRect(10*j+1,k<0?5:0,8,k<0?5:10)
 }
}
$('reuse').addEventListener('toggle',showProfiles)
function paint(){
 showTiming()
 showProfiles()
 $('demo').textContent=demoAt>=0?'Take over':started?'Demo on a fresh drive':'▶ Play taxi demo'
 $('crossing').hidden=started
 $('launch').hidden=started&&demoAt<0
 $('launch').textContent=demoAt>=0?'Take over':'▶ Taxi demo'
 $('demo').disabled=started&&demoAt<0
 const z=city.m,id=r('ride'),inCar=!!r('driving'),mph=r('speed'),v=mph>127?256-mph:mph
 if(city.ledger){$('book').textContent=city.roster();$('book').classList.add('open')}
 else if(city.ready){$('book').classList.remove('open');const pixels=city.pixels();if(canvasImage?.data!==pixels)canvasImage=new ImageData(pixels,320,200);screen2.putImageData(canvasImage,0,0)}
 $('ledger').textContent=city.ledger?'Back':'Ledger'
 $('heat').textContent='★'.repeat(Math.min(3,r('wanted')))+'☆'.repeat(Math.max(0,3-r('wanted')))
 $('type').textContent=inCar?types[id]:'On foot';$('coat').style.background=inCar?coats[id]:'#88f1d6'
 $('used').textContent=r('access').toString(2).replaceAll('0','').length+' / 7'
 $('met').textContent=r('greetsL')+r('greetsH')*256
 $('busts').textContent=r('arrests')
 $('props').textContent=z.slice(S.broken,S.broken+10).filter(Boolean).length+' / 10'
 let wear=z[S.dents+id]
 $('condition').textContent=!inCar?'—':wear>=3?'Slowed':wear?'Dented':'Clean'
 $('action').textContent=!inCar?'ENTER':mph<3||mph>127?'EXIT':'SLIDE'
 $('seed').textContent='CITY '+fileLabel()+'  ·  8,192 RESIDENTS'
 const t=((r('clockH')*256+r('ticks'))*1440)>>16
 $('clock').textContent=String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0')
 $('pause').textContent=paused?'Resume':'Pause'
 $('center').hidden=!paused||city.ledger
 let state=demoAt>=0&&!paused?'DEMO':city.ledger?'LEDGER':paused?'PAUSED':r('stall')?'BUSTED':r('slide')?'SLIDING':r('impact')>4?'IMPACT':!inCar?'ON FOOT':mph>127?'REVERSE':v===0?'IDLE':v>=6?'FLAT OUT':'CRUISING'
 $('status').textContent='● '+state
 $('status').style.color=r('stall')||r('impact')?'#ff8594':'#88f1d6'
 $('announce').textContent=performance.now()<flashUntil?message:demoAt>=0?'Steer to take over':city.ledger?'Ledger to return':paused?'Press P or Resume':!started?'Hold GO or ↑ to drive':r('stall')?'Patrol caught you':r('contact')?'Get moving!':r('wanted')?(r('escape')<180?(r('screened')?'Hidden · ':'Clear · ')+Math.ceil(r('escape')/(r('screened')?50:25))+' s':'Lose the patrol'):inCar?(wear>=3?'Top speed reduced':v>2?'Steer + fire to slide':'Fire to step out'):'Fire near a car to enter'
 $('cab').style.borderColor=city.io[32]===2?'#ff8190':city.io[32]===5?'#88f1d6':'#51465f'
 radar()
}
function buildSound(){
 const a=new (window.AudioContext||window.webkitAudioContext)(),mix=a.createGain();mix.gain.value=.35;mix.connect(a.destination)
 const voices=['sawtooth','noise','triangle'].map((type,i)=>{
  let src,g=a.createGain(),freq
  if(i!==1){src=a.createOscillator();src.type=type;freq=src.frequency;src.connect(g)}
  else{src=a.createBufferSource();let buf=a.createBuffer(1,a.sampleRate,a.sampleRate),data=buf.getChannelData(0)
   for(let j=0;j<data.length;j++)data[j]=Math.random()*2-1
   src.buffer=buf;src.loop=true;let f=a.createBiquadFilter();f.type='bandpass';freq=f.frequency;src.connect(f);f.connect(g)
  }
  g.gain.value=0;g.connect(mix);src.start();return [g.gain,freq]
 })
 return {a,update(){
   for(let i=0;i<3;i++){
    const k=0x400+i*7,io=city.io,h=(io[k]+256*io[k+1])*.05873
    let gain=(!paused&&started&&!city.ledger&&(io[k+4]&1))?[.23,.9,.29][i]:0
    voices[i][0].setTargetAtTime(gain,a.currentTime,.022)
    voices[i][1].setTargetAtTime(Math.max(24,i===0?h+26:i===1?h*4:h),a.currentTime,.02)
   }
 }}
}
$('audio').onclick=async()=>{
 try{if(!sound)sound=buildSound()
 if($('audio').classList.toggle('active')){await sound.a.resume();$('audio').textContent='Sound on';sound.update()}
 else{await sound.a.suspend();$('audio').textContent='Sound off'}}catch{say('Audio unavailable');paint()}
}
function clear(){
 controls.clear();pointers.clear();synthetic=0;document.querySelectorAll('.down').forEach(el=>el.classList.remove('down'))
}
function storageWrite(){try{localStorage.setItem(storage,JSON.stringify(disk));return true}catch{return false}}
function command(k){
 takeover()
 if(city.ledger){city.resume();started=true;paused=false;clear();paint();return}
 started=true;flashUntil=0
 if(k===16)clear()
 city.frame(k)
 if(k===64)say(r('diskStatus')===5?(storageWrite()?'City saved':'Saved this tab only'):'Save failed')
 if(k===8)say(r('diskStatus')===5?'City restored':'No saved city')
 if(k===32)say('Twelve hours later')
 if(k===1)say(city.io[32]===5?'They waved back':city.io[32]===3?'They remember you':'Try someone closer')
 paint();sound?.update()
}
function pause(){
 if(city.ledger){command(16);return}
 clear();paused=!paused;flashUntil=0;paint();sound?.update()
}
for(let [id,k] of Object.entries({ledger:16,jump:32,wave:1,save:64,load:8}))$(id).onclick=()=>command(k)
$('pause').onclick=pause;$('center').onclick=pause
$('filter').onclick=()=>{$('cab').classList.toggle('glass');$('filter').classList.toggle('active')}
const bindings={ArrowUp:1,KeyW:1,ArrowDown:2,KeyS:2,ArrowLeft:4,KeyA:4,ArrowRight:8,KeyD:8,Space:16,KeyE:16}
const specials={Digit1:16,Digit3:32,Digit5:64,Digit7:8,KeyX:1}
function engage(k){if(city.ledger)return;takeover();paused=false;started=true;synthetic|=k}
function buttons(){
 let k=synthetic
 for(let c of controls)k|=bindings[c]
 for(let v of pointers.values())k|=v
 return k
}
function showInput(){let k=buttons();document.querySelectorAll('[data-btn]').forEach(el=>el.classList.toggle('down',!!(+el.dataset.btn&k)))}
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.metaKey||e.altKey)return
 if(e.code in bindings||e.code in specials||e.code==='KeyP')e.preventDefault()
 if(e.repeat)return
 if(e.code in specials)command(specials[e.code])
 else if(e.code==='KeyP')pause()
 else if(e.code in bindings&&!city.ledger){engage(bindings[e.code]);controls.add(e.code);showInput()}
})
window.addEventListener('keyup',e=>{controls.delete(e.code);showInput()})
for(const el of document.querySelectorAll('[data-btn]')){
 const k=+el.dataset.btn
 el.onpointerdown=e=>{e.preventDefault();if(city.ledger)return;el.setPointerCapture(e.pointerId);pointers.set(e.pointerId,k);engage(k);showInput()}
 el.onpointerup=el.onpointercancel=el.onlostpointercapture=e=>{pointers.delete(e.pointerId);showInput()}
 el.oncontextmenu=e=>e.preventDefault()
}
window.addEventListener('blur',()=>{clear();if(started&&!city.ledger){paused=true;paint();sound?.update()}})
$('reset').onclick=()=>{clear();demoAt=-1;started=paused=false;city=startCity(crypto.getRandomValues(new Uint16Array(1))[0],disk);city.frame();say('Fresh city');paint();sound?.update()}
$('export').onclick=()=>{
 if(!Object.keys(disk).length){say('Save the city first');paint();return}
 const blob=new Blob([JSON.stringify(disk)],{type:'application/json'})
 let url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='North-Quay-'+fileLabel()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)
}
$('import').onclick=()=>$('source').click()
$('source').onchange=async e=>{
 try{
 const file=e.target.files[0];if(!file)return
 if(file.size>30000)throw Error()
 const d=validDisk(JSON.parse(await file.text()))
 const test=startCity(0x9358,d);test.frame(8)
 if(test.r('diskStatus')!==5||test.r('ride')>6&&test.r('ride')!==255||test.r('wanted')>3)throw Error()
 test.frame();demoAt=-1;city=test;disk=d;clear();paused=false;started=true
 say('Backup opened')
 }catch{say('Could not read backup')}
 e.target.value='';paint()
}
function clock(ms){
 if(!lastTime)lastTime=ms
 const span=Math.max(0,Math.min(150,ms-lastTime));lastTime=ms
 if(!paused&&!city.ledger&&started){
   balance+=span
   let update=false
   while(balance>=40){balance-=40;const k=demoAt>=0?tour[demoAt++]:buttons()
     if(budget)city.stream(k,budget,live);else{city.step(k);city.frame()}sequence++;synthetic=0
     update=true
     if(demoAt>=tour.length){demoAt=-1;say('Patrol caught you · your turn');update=true}}
   if(update){paint();sound?.update();showInput()}
 }
 requestAnimationFrame(clock)
}
city.frame();paint();requestAnimationFrame(clock)
