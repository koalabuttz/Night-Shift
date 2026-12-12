const $=id=>document.getElementById(id), graph=$('map'), g=graph.getContext('2d'),bg=document.createElement('canvas')
bg.width=bg.height=768
const b=bg.getContext('2d'),num=x=>x.toLocaleString('en-US')
const point=x=>6*x+3
function line(c,x,y,a,d,ink,width=1,pattern=[]){
 c.strokeStyle=ink;c.lineWidth=width;c.setLineDash(pattern);c.beginPath();c.moveTo(x,y);c.lineTo(a,d);c.stroke();c.setLineDash([])
}
b.fillStyle='#101127';b.fillRect(0,0,768,768)
for(let x=0;x<768;x+=48){
 line(b,x,0,x,768,'#1d203b');line(b,0,x,768,x,'#1d203b')
}
for(const i of [32,100]){
 const j=point(i)
 line(b,j,48,j,720,'#30305a',38);line(b,j,48,j,720,'#1c1d3a',35)
 line(b,j,48,j,720,'#6e6580',1,[11,11])
}
for(const i of [24,67,100]){
 const x=i===67?163:48, y=i===67?635:720
 line(b,x,point(i),y,point(i),'#30305a',38);line(b,x,point(i),y,point(i),'#1c1d3a',35)
 line(b,x,point(i),y,point(i),'#77678a',1,[11,11])
}
for(let i=0;i<256;i++){
 const j=W.grid[i];if(!j)continue
 const x=i%16*48,y=Math.floor(i/16)*48
 b.fillStyle='#090916';b.fillRect(x,y,48,48)
 b.fillStyle=['','#292449','#322251','#262553','','#352643','#3a234f'][j];b.fillRect(x+2,y+2,45,45)
 b.fillStyle='#17172d';b.fillRect(x+7,y+7,34,34)
 b.fillStyle=['','#6053a1','#854c8f','#424b97','','#88465c','#8c508a'][j];b.fillRect(x+2,y+2,45,2);b.fillRect(x+2,y+2,2,45)
 for(let z=0;z<6;z++)if(((i*71+z*29)%13)<6)b.fillRect(x+9+5*z,y+33,3,4)
}
function path(c,r,ink,width){
 const [x,y,a,d,v]=W.paths[r],u=v?x:a,i=v?d:y
 line(c,point(x),point(y),point(u),point(i),ink,width)
 line(c,point(u),point(i),point(a),point(d),ink,width)
}
for(let j=0;j<32;j++)path(b,j,'#43516a',1.8)
const fmt=t=>{let n=Math.floor((t&65535)*1440/65536);return [Math.floor(n/60),n%60].map(x=>String(x).padStart(2,'0')).join(':')}
let walkers=[],running=false,last=0,part=0
function render(){
 const p=person(focusID),[x,y,a,d]=W.paths[p.r]
 walkers=street()
 g.drawImage(bg,0,0);path(g,p.r,'#110f19',9);path(g,p.r,'#ffed81',4)
 for(const q of walkers){
   const X=point(q.X),Y=point(q.Y)
   g.fillStyle='#080719';g.fillRect(X-5,Y-5,11,11)
   g.fillStyle=q.known?'white':q.coat;g.fillRect(X-4,Y-4,8,8)
   if(!q.known){g.fillStyle='#ffffff75';g.fillRect(X-4,Y-4,8,2)}
 }
 for(const [letter,u,v] of [['H',x,y],['W',a,d]]){
   const X=point(u),Y=point(v)
   g.fillStyle='#ffef84';g.fillRect(X-6,Y-6,12,12)
   let lx=X+(X>645?-29:29)
   g.fillStyle='#ffef84';g.fillRect(lx-13,Y-13,26,26)
   g.fillStyle='#110f19';g.font='bold 20px monospace';g.textAlign='center';g.fillText(letter,lx,Y+7)
 }
 const X=point(p.X),Y=point(p.Y)
 g.fillStyle=p.known?'#ffffff':p.coat;g.fillRect(X-6,Y-6,12,12)
 g.strokeStyle='#100910';g.lineWidth=6;g.strokeRect(X-14,Y-14,28,28)
 g.strokeStyle='#ffef84';g.lineWidth=4;g.strokeRect(X-14,Y-14,28,28)
 const text=(id,s)=>$(id).textContent=s
 if(document.activeElement!==$('uid'))$('uid').value=hex(focusID)
 if(document.activeElement!==$('seed'))$('seed').value=hex(seed)
 $('pop').value=pop;$('scrub').value=tick
 text('clock',fmt(tick));text('ticks','Tick '+hex(tick));text('count',walkers.length)
 text('xy',p.X+', '+p.Y);text('home',x+', '+y);text('work',a+', '+d)
 text('route',hex(p.r,2)+' / '+hex(p.n))
 text('status',['AT HOME','AT WORK','TO WORK','HEADING HOME'][p.state])
 text('mode',['Bus','Car','Van','Taxi'][p.trait>>6]);$('dot').style.background=p.coat
 text('departure',fmt(next(p)))
 text('known',p.known?'★ Remembers you':'First meeting');text('mem',num(met.size)+' met')
 text('tip',p.known?'Leaves '+p.delay+' steps later after your wave. The memory stays with this ID across trips.':p.state<2?'This resident is indoors. Jump to their next walk to meet them.':'A first wave shifts both daily departures by '+p.delay+' walking steps.')
 $('greet').disabled=p.known||p.state<2||!!hold
 text('greet',p.known?'Wave remembered':hold?'Finishing a wave…':p.state<2?'Indoors':'Wave to this resident')
}
function next(p){
 let n=(p.depart-tick)&32767
 return (tick+(n||32768))&65535
}
function pause(){running=false;$('run').textContent='Play';part=0}
function seek(t){pause();tick=t&65535;hold=null;render()}
function clock(t){
 if(!running)return
 let delta=Math.min(200,t-last)*0.025*Number($('speed').value)+part
 last=t;let n=Math.floor(delta);part=delta-n
 if(n){tick=(tick+n)&65535;if(hold&&(hold.left-=n)<=0)hold=null;render()}
 requestAnimationFrame(clock)
}
$('run').onclick=()=>{if(running)return pause();running=true;last=performance.now();$('run').textContent='Pause';requestAnimationFrame(clock)}
$('skip').onclick=()=>seek(tick+32768)
$('scrub').oninput=e=>seek(+e.target.value)
$('locate').onclick=()=>seek(next(person(focusID)))
$('next').onclick=()=>{let i=walkers.findIndex(q=>q.id===focusID);focusID=walkers[(i+1)%walkers.length].id;render()}
$('greet').onclick=()=>{let p=person(focusID);if(!p.known&&p.state>1&&!hold){met.add(focusID);hold={id:focusID,phase:p.j,left:44};render()}}
graph.onclick=e=>{
 let rect=graph.getBoundingClientRect(),x=(e.clientX-rect.left)*768/rect.width,y=(e.clientY-rect.top)*768/rect.height
 let near=walkers.reduce((q,p)=>{let d=Math.hypot(point(p.X)-x,point(p.Y)-y);return d<q.dist?{dist:d,id:p.id}:q},{dist:Infinity})
 focusID=near.id;render()
}
function message(x){$('match').textContent=x}
function reset(s,id){
 pause();seed=s;focusID=id;tick=0;hold=null;met.clear();message('')
 if(pop===16384&&(person(focusID).n&1))focusID=street()[0].id
 render()
}
$('example').onclick=()=>reset(0x9358,0x4826)
$('new').onclick=()=>reset(crypto.getRandomValues(new Uint16Array(1))[0],focusID)
for(const k of ['seed','uid']){
 let f=$(k)
 f.onfocus=()=>f.select()
 f.onkeydown=e=>{if(e.key==='Enter')f.blur()}
 f.onchange=()=>{
    const id=parseInt(f.value,16)
    if(!/^[0-9a-f]{1,4}$/i.test(f.value)||(k==='uid'&&id>32767)){message('Enter a hexadecimal value up to '+(k==='uid'?'7FFF':'FFFF')+'.');f.value=hex(k==='uid'?focusID:seed);return}
    f.value=hex(id)
    if(k==='seed'){if(id!==seed)reset(id,focusID);return}
    focusID=id;message('')
    if(pop===16384&&person(id).n&1){pop=32768;message('Enabled 32K to include this ID.')}
    render()
 }
}
$('pop').onchange=e=>{
 pop=+e.target.value
 if(pop===16384){
   met=new Set([...met].filter(id=>!(person(id).n&1)))
   if(hold&&!met.has(hold.id))hold=null
   if(person(focusID).n&1)focusID=street()[0].id
 }
 message('16K uses the even departure slots. Dropped slots lose their memories in this preview.')
 render()
}
function load(bytes){
 try{
   let s=readFile(bytes);pause();pop=s.pop;tick=s.tick;seed=s.seed;met=s.met;hold=s.hold
   focusID=hold?.id??met.values().next().value??street()[0].id
   message('Opened save '+s.version+'  ·  '+num(met.size)+' remembered.');render()
 }catch(e){message(e.message)}
}
$('load').onclick=()=>load(Uint8Array.from(atob(demo),c=>c.charCodeAt(0)))
$('save').onchange=async e=>{
 const file=e.target.files[0];if(!file)return
 try{if(file.size>174848)throw Error('Use the 35-track D64 or its SEQ file.');load(new Uint8Array(await file.arrayBuffer()))}catch(err){message(err.message)}
 e.target.value=''
}
render()
