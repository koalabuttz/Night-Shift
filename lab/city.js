// Independent host view of the compiled Night Shift timetable.
const M=W.mix, color='000000 FFFFFF 813338 75CEC8 8E3C97 56AC4D 2E2C9B EDF171 8E5029 553800 C46C71 4A4A4A 7B7B7B A9FF9F 706DEB B2B2B2'.split(' ').map(c=>'#'+c)
const hex=(x,n=4)=>x.toString(16).toUpperCase().padStart(n,'0')
let seed=0x9358, pop=16384, tick=0, focusID=0x4826, met=new Set(), hold=null
function encode(r,n){
 const k=r*4+(n>>8), lo=M[k^(seed>>8)]^(n&255)^(seed&255)
 return lo+256*((k^M[lo]^(seed>>8))&127)
}
function person(id){
 const lo=id&255, hi=id>>8, k=(hi^M[lo]^(seed>>8))&127, r=k>>2
 const n=(k&3)*256+(M[k^(seed>>8)]^lo^(seed&255)), trait=M[(hi+lo)&255], delay=5+((trait^hi)&3)
 const [x,y,a,b,v]=W.paths[r],dx=Math.abs(x-a),dy=Math.abs(b-y), len=dx+dy
 const depart=(n*16+(trait&7)-(M[r^(seed&255)]>>2))&16383
 const age=((tick>>2)-depart)&16383, back=age>=8192
 const known=met.has(id), offset=known?delay:0
 let j=(age&8191)-offset
 if(known&&hold&&hold.id===id&&hold.left>0)j=Math.max(hold.phase,j)
 let state=j<0?+back:j>len?+!back:2+Number(back),p=Math.min(len,Math.max(0,j))
 if(back)p=len-p
 const X=x+Math.sign(a-x)*Math.min(dx,Math.max(0,p-(v?dy:0))),Y=y+Math.sign(b-y)*Math.min(dy,Math.max(0,p-(v?0:dx)))
 return {id,r,n,trait,delay,state,X,Y,j,known,depart:((depart+offset)*4)&65535,coat:color[W.colors[(trait>>3)&7]]}
}
function street(){
 const all=[]
 for(let r=0;r<32;r++){
   let u=((tick>>2)+(M[r^(seed&255)]>>2))>>4
   for(let h of [0,512])for(let i=0;i<4;i++){
     let n=(u-i+h)&1023
     if(pop===16384&&(n&1))continue
     let p=person(encode(r,n))
     if(p.state>=2)all.push(p)
   }
 }
 return all
}
// Accept an individual SEQ or find the last valid save on a 35-track game disk.
function readSave(buf){
 let s=[], a=0,b=0,i=0
 while(s.length<4129){
    if(i>=buf.length)throw Error('This save is incomplete.')
    let v=buf[i++], n=v===0?buf[i++]:1
    if(!n||s.length+n>4129)throw Error('Invalid run length.')
    while(n--){s.push(v);a=(a+v)&255;b=(b+a)&255}
 }
 if(s[0]!==78||s[1]!==83||s[2]!==67||![1,2].includes(s[3])||a!==buf[i++]||b!==buf[i++])throw Error('Unrecognized save or incorrect checksum.')
 const flags=new Set
 for(let id=0;id<32768;id++)if(s[33+(id&255)+(id>>11)*256]&(1<<((id>>8)&7)))flags.add(id)
 return {pop:s[3]===1?32768:16384,version:s[4]+256*s[5],seed:s[21]+s[22]*256,tick:s[20]+s[23]*256,met:flags,hold:s[26]?{left:s[26],phase:s[27],id:s[29]+256*s[30]}:null}
}
function readFile(buf){
 if(buf.length!==174848)return readSave(buf)
 let starts=[0],o=0
 for(let t=1;t<=35;t++){starts.push(o);o+=256*(t<=17?21:t<=24?19:t<=30?18:17)}
 function block(t,s){const k=starts[t]+s*256;if(!t||t>35||k>=(starts[t+1]||o))throw Error('Invalid disk sector.');return k}
 let newest=null, t=18,s=1,links=0
 while(t&&links++<19){
   let k=block(t,s)
   for(let e=k;e<k+256;e+=32){
     if(buf[e+2]!==129)continue
     let name=String.fromCharCode(...buf.slice(e+5,e+15))
     if(!/^(NSCITIZEN|NSCITY16K)[AB]$/.test(name))continue
     let track=buf[e+3],sect=buf[e+4],data=[],count=0
     try{
       while(track&&count++<36){
         let l=block(track,sect); track=buf[l];sect=buf[l+1]
         data.push(...buf.slice(l+2,l+(track?256:sect+1)))
       }
       const rec=readSave(data)
       if(!newest||rec.version>=newest.version)newest=rec
     }catch{}
   }
   t=buf[k];s=buf[k+1]
 }
 if(!newest)throw Error('No valid saved city yet. Use F5 in the game first.')
 return newest
}
