// Execute the same packed program as the disk. This host supplies the
// keyboard, two interrupt calls per tick and a sequential file service.
function startCity(seed=0x9358,files={},crossing=false){
 const profiles=new Uint8Array(40)
 const m=new Uint8Array(65536),io=new Uint8Array(4096),rgb=new Uint8ClampedArray(320*200*4)
 m.set(program.subarray(2),2049);m[1]=55;m[0x2a6]=1
 io[0xc04]=seed^0x58;io[0xc05]=(seed>>8)^0x93
 let a=0,x=0,y=0,p=36,s=255,pc=0x80d,key=0,joy=crossing?16:0,opened='',name='',chan=0,pos=0,ledger=false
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
 const bank=new Uint8Array(0x6800),reg=new Uint8Array(4096),lastProfiles=new Uint8Array(40)
 let spent=0,due=0,ready=false,scenes=0,samples=0,updates=0,feet=0,lights=0,dials=0
 function index(base,k){let off=base+k;spent+=((base^off)&256)?1:0;return off&65535}
 function latch(){
    bank.set(m.subarray(0x4000,0x6800),0x4000);reg.set(io);lastProfiles.set(profiles)
    ready=true;scenes++
 }
 function run(stop){
    let it=0,v,q,w
    do{
      if(++it>1800000)throw Error('Time limit at '+pc.toString(16))
      if(pc>=0xff80&&(m[1]&2)){kernal();continue}
      const op=m[pc++];spent+=COST[op]
      switch(op){
        @CPU@
        default:throw Error('Unexpected opcode '+m[pc-1]+' at '+(pc-1).toString(16))
      }
      if(pc===S.flipstores||pc===S.scaninput&&m[S.fastpass])latch()
      if(stop<0 && spent>=due && !(p&4))break
    }while(pc!==stop)
 }
 run(S.mainloop)
 joy=0;spent=0
 function stream(buttons=0,budget=19700,live=true){
   for(let i=0;i<2;i++){
     due+=budget
     if(spent<due || p&4)run(-1)
     const resume=pc
     joy=buttons;spent+=7
     push(pc>>8);push(pc);push((p&239)|32);p|=4
     pc=m[65534]|(m[65535]<<8);run(resume)
     // Keep the latest complete street. Mirror only IRQ-owned bytes. In
     // particular, color RAM is being copied in pieces during publication.
     if(live && ready && i===1 && m[S.tempoEnabled+1]){
        if(m[S.pulseRide+1]!==255 && m[S.ride]===m[S.pulseRide+1]){
           const h=m[S.pulseSlot+1]
           if(bank[0x43f8+h]!==m[0x43f8+h] || reg[2*h]!==io[2*h])updates++
           for(let j=h;j<h+4;j++){
              bank[0x43f8+j]=m[0x43f8+j];bank[0x47f8+j]=m[0x47f8+j]
              reg[2*j]=io[2*j]
           }
        }
        for(let h=0;h<8;h++){
           const role=m[S.tempoRole+h]
           if(!role)continue
           if(role&128){
              if(reg[39+h]!==io[39+h])lights++
              reg[39+h]=io[39+h];reg[40+h]=io[40+h]
           }else{
              if(bank[0x43f8+h]!==m[0x43f8+h])feet++
              bank[0x43f8+h]=m[0x43f8+h];bank[0x47f8+h]=m[0x47f8+h]
           }
        }
        if(m[S.tempoCarID+1]!==255){
           const page=0x4000+(reg[24]>>4)*1024
           let changed=false
           for(let j=2;j<=8;j++){
              changed ||= bank[page+j]!==m[page+j]
              bank[page+j]=m[page+j];reg[2048+j]=io[2048+j]
           }
           if(changed)dials++
        }
     }
   }
   samples++
 }
 function finish(){
   if(!ledger && pc!==S.mainloop)run(S.mainloop)
   due=spent=0
 }
 function step(buttons=0){
   joy=buttons
   for(let i=0;i<2;i++){
     push(pc>>8);push(pc);push(p&239);p|=4
     pc=m[65534]|(m[65535]<<8);run(S.mainloop)
   }
 }
 function frame(k=0){
   finish()
   profiles.fill(0)
   key=k
   if(k)m[S.keylast]=0
   run(k===16?S.releasef1:S.mainloop)
   key=0;ledger=k===16;due=spent=0
 }
 function resume(){
   if(!ledger)return
   key=0;run(S.exitf1);key=16;run(S.mainloop)
   key=0;ledger=false;frame()
 }
 const img=new Uint32Array(rgb.buffer)
 // Expand each of the 4,096 possible colour/row pairs once. Masks and
 // custom character RAM remain live, including newly drawn lane markings.
 const dots=new Uint32Array(16*256*8)
 let colors=-1
 function pixels(m=bank,io=reg){
    const screen=16384+(io[24]>>4)*1024, font=16384+((io[24]&14)<<10)
    const next=io[33]|io[34]<<8|io[35]<<16
    if(colors!==next){
      colors=next
      for(let shade=0,t=0;shade<16;shade++)for(let mask=0;mask<256;mask++){
        if(shade<8)for(let u=7;u>=0;u--)dots[t++]=C[mask&(1<<u)?shade:io[33]]
        else for(let u=6;u>=0;u-=2){
          const h=mask>>u&3,c=C[h===3?shade&7:io[33+h]]
          dots[t++]=c;dots[t++]=c
        }
      }
    }
    for(let cell=0,base=0;cell<1000;cell++){
       const shade=(io[2048+cell]&15)<<11, glyph=font+(m[screen+cell]<<3)
       for(let row=0,t=base;row<8;row++,t+=320){
          const q=shade|(m[glyph+row]<<3)
          img[t]=dots[q];img[t+1]=dots[q+1];img[t+2]=dots[q+2];img[t+3]=dots[q+3]
          img[t+4]=dots[q+4];img[t+5]=dots[q+5];img[t+6]=dots[q+6];img[t+7]=dots[q+7]
       }
       base+=8
       if(cell%40===39)base+=2240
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
 return {m,io,profiles:lastProfiles,step,stream,finish,frame,get ready(){return ready},get timing(){return {spent,due,updates,feet,lights,dials,samples,scenes}},resume,pixels,roster,files,r:k=>m[S[k]],get ledger(){return ledger}}
}
