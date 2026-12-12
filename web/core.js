// Execute the same packed program as the disk. This host supplies the
// keyboard, two interrupt calls per tick and a sequential file service.
function startCity(seed=0x9358,files={}){
 const m=new Uint8Array(65536),io=new Uint8Array(4096),rgb=new Uint8ClampedArray(320*200*4)
 m.set(program.subarray(2),2049);m[1]=55;m[0x2a6]=1
 io[0xc04]=seed^0x58;io[0xc05]=(seed>>8)^0x93
 let a=0,x=0,y=0,p=36,s=255,pc=0x80d,key=0,joy=0,opened='',name='',chan=0,pos=0,ledger=false
 const rd=k=>{
    if(k<53248||k>57343||!(m[1]&3)||!(m[1]&4))return m[k]
    if(k===0xdc00)return 255^joy
    if(k===0xdc01)return 255^(io[0xc02]===1?key&120:io[0xc02]===128&&key===1?16:0)
    return io[k-53248]
 }
 function wr(k,v){if(k>=53248&&k<=57343&&(m[1]&4)&&(m[1]&3))io[k-53248]=v;else m[k]=v}
 function zp(k){return m[k&255]|(m[(k+1)&255]<<8)}
 function word(){let k=m[pc]|(m[pc+1]<<8);pc+=2;return k}
 function push(t){m[256+s]=t;s=(s-1)&255}
 function pop(){s=(s+1)&255;return m[256+s]}
 function nz(v){v&=255;p=(p&125)|(v&128)|(v?0:2);return v}
 function adc(v){let r=a+v+(p&1);p=(p&190)|(r>>8)|((~(a^v)&(r^a)&128)>>1);a=nz(r)}
 function kernal(){
    p&=254
    const fail=()=>{p|=1;m[144]=128}
    switch(pc){
    case 0xffbd:{let k=x+y*256;name=String.fromCharCode(...m.slice(k,k+a));break}
    case 0xffba:chan=a;break
    case 0xffc0:
      pos=0
      if(chan===15){delete files[name.slice(3)];break}
      opened=name.slice(2,-4)
      if(name.endsWith(',S,W')){if(files[opened])fail();else files[opened]=[]}
      else if(!files[opened])fail()
      break
    case 0xffd2:files[opened].push(a);break
    case 0xffcf:{
       const f=files[opened]
       if(!f||pos>=f.length)fail()
       else{a=f[pos++];if(pos===f.length)m[144]=64}
       break}
    case 0xff8a:case 0xff90:case 0xffc9:case 0xffc6:case 0xffcc:case 0xffc3:break
    default:throw Error('Unknown KERNAL entry '+pc.toString(16))
    }
    x=153;y=41;pc=((pop()|(pop()<<8))+1)&65535
 }
 function run(stop){
    let it=0,v,q,w
    do{
      if(++it>1800000)throw Error('Time limit at '+pc.toString(16))
      if(pc>=0xff80&&(m[1]&2)){kernal();continue}
      switch(m[pc++]){
        @CPU@
        default:throw Error('Unexpected opcode '+m[pc-1]+' at '+(pc-1).toString(16))
      }
    }while(pc!==stop)
 }
 run(S.mainloop)
 function step(buttons=0){
   joy=buttons
   for(let i=0;i<2;i++){
     push(pc>>8);push(pc);push(p&239);p|=4
     pc=m[65534]|(m[65535]<<8);run(S.mainloop)
   }
 }
 function frame(k=0){
   key=k
   if(k)m[S.keylast]=0
   run(k===16?S.releasef1:S.mainloop)
   key=0;ledger=k===16
 }
 function resume(){
   if(!ledger)return
   key=0;run(S.exitf1);key=16;run(S.mainloop)
   key=0;ledger=false;frame()
 }
 const img=new Uint32Array(rgb.buffer)
 function pixels(){
    const screen=16384+(io[24]>>4)*1024, font=16384+((io[24]&14)<<10)
    let t=0
    for(let row=0;row<200;row++){
      for(let col=0;col<40;col++){
        const k=(row>>3)*40+col
        const shade=io[2048+k]&15,mask=m[font+m[screen+k]*8+(row&7)]
        if(shade<8){
           for(let u=7;u>=0;u--)img[t++]=C[(mask&(1<<u))?shade:io[33]]
        }else for(let u=6;u>=0;u-=2){
          let h=(mask>>u)&3,c=C[h===3?shade&7:io[33+h]]
          img[t++]=c;img[t++]=c
        }
      }
    }
    for(let i=7;i>=0;i--){
      const f=1<<i
      if(!(io[21]&f))continue
      let left=io[2*i]+(io[16]&f?256:0)-24,top=io[2*i+1]-50
      let addr=16384+64*m[screen+1016+i],dy=io[23]&f?2:1,dx=io[29]&f?4:2
      for(let r=0;r<21;r++)for(let j=0;j<12;j++){
        let v=(m[addr+r*3+(j>>2)]>>(6-2*(j&3)))&3
        if(!v)continue
        let ink=C[io[v===1?37:v===2?39+i:38]&15]
        for(let l=0;l<dy;l++){
          let Y=top+r*dy+l;if(Y<0||Y>=200)continue
          for(let h=0;h<dx;h++){let X=left+j*dx+h;if(X>=0&&X<320)img[Y*320+X]=ink}
        }
      }
    }
    return rgb
 }
 function roster(){return Array.from({length:25},(_,i)=>Array.from(m.slice(1024+i*40,1064+i*40),v=>String.fromCharCode(v<32?v+64:v)).join('')).join('\n')}
 return {m,io,step,frame,resume,pixels,roster,files,r:k=>m[S[k]],get ledger(){return ledger}}
}
