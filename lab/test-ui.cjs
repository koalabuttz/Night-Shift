const {createCanvas,Image,loadImage}=require('@napi-rs/canvas'), fs=require('fs'), vm=require('vm'), assert=require('assert');
const code=fs.readFileSync(process.argv[2]||'Night-Shift-North-Quay.html','utf8').split('<script>')[1].split('</script>')[0];
const el={}; const canvas=createCanvas(960,600);canvas.style={};canvas.getBoundingClientRect=()=>({left:0,top:0,width:960,height:600});canvas.setPointerCapture=()=>{};
const document={querySelector:()=>canvas,getElementById:id=>el[id]??={style:{},setAttribute(k,v){this[k]=v;}}};
const env={Image,document,window:{addEventListener(){}},setInterval,clearInterval,console};
const run=s=>vm.runInContext(s,env);vm.createContext(env);run(code);
const rgb=()=>canvas.getContext('2d').getImageData(0,0,960,600).data;
const delay=t=>new Promise(res=>setTimeout(res,t));
(async()=>{
for(let i=0;i<100&&!run('ready');i++)await delay(25)
assert(run('ready'));assert.equal(el.frame.textContent,'041 / 122')
const ref=createCanvas(960,600),ctx=ref.getContext('2d');ctx.imageSmoothingEnabled=false;
for(let i=0;i<122;i++)for(let [k,m] of [['new','fine'],['old','avenue']]){
 run("index="+i+";mode='"+k+"';refresh()")
 ctx.drawImage(await loadImage('./frames/'+m+'/'+String(i).padStart(3,'0')+'.png'),0,0,960,600)
 assert(Buffer.from(rgb()).equals(Buffer.from(ctx.getImageData(0,0,960,600).data)),i+' '+m)
}
console.log('Viewer reproduces 244 frame rasters in the Node canvas test.')
el.ramp.onclick();el.split.onclick();canvas.onpointerdown({pointerId:1,clientX:315,clientY:10});assert.equal(run('divider'),315/960)
run('index=56;refresh()');el.play.onclick();await delay(234);el.play.onclick();assert.equal(run('index'),31);el.crest.onclick();el.z4.onclick();assert.equal(run('zoom'),4)
el.beam.onclick();const a=Buffer.from(rgb());el.next.onclick();assert(el.frame.textContent==='RIGHT 1');assert(!a.equals(Buffer.from(rgb())))
el.play.onclick();await delay(360);el.play.onclick();assert(run('index')>11)
el.drive.onclick();assert.equal(el.frame.textContent,'001 / 122')
console.log('Comparison divider, jump, magnification, steering, playback and reset work.')
})().catch(e=>{console.error(e);process.exit(1)})
