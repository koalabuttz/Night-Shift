/* Fixed slice of the Night Shift renderer. Read 6502 opcodes from writable
   RAM, including patched operands. Unknown instructions stop the sweep. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>

typedef uint8_t byte;
typedef uint16_t addr;
typedef struct { addr start,stop,sx,sy,sycam,sdrive,city,wallz,camx,camy,eye,angle,syaw,ink,chalk,shortened,truncated; byte m[65536]; } Build;
static Build base,test;
#define B(z) ((byte)(z))
#define next() (m[pc++])
#define zp(z) (ptr=(z),m[ptr]+(m[B(ptr+1)]<<8))
#define word() (pc+=2,m[B16(pc-2)]+(m[B16(pc-1)]<<8))
#define B16(z) ((addr)(z))
#define push(val) (m[256+sp--]=B(val))
#define pop() (m[256+(++sp)])
#define set(dest,val) do { dest=B(val); f=dest; } while(0)
#define v m[q]

static void compute(Build *b,int px,int py,int heading,int driving,byte *out){
    byte *m=b->m;
    byte a=0,x=0,y=0,c=0,f=0,sp=255,ptr;
    addr pc=b->start,q;
    int u;
    int8_t delta;
    m[b->sx]=px; m[b->sy]=py; m[b->sycam]=heading; m[b->syaw]=heading; m[b->sdrive]=driving;
    memset(m+0x4400,0xa5,1000);
    memset(m+0x5800,0x5a,1000);
    if (b->ink) memset(m+b->ink,0,192);
    int budget=180000;
    while(pc!=b->stop){
        if(--budget==0){fprintf(stderr,"Loop at %04x\n",pc); abort();}
        switch(next()){
#include "opcodes.inc"
        default: fprintf(stderr,"Unsupported opcode %02x at %04x\n",m[pc-1],pc-1);exit(1);
        }
    }
    assert(sp==255);
    memcpy(out,m+0x4400,1000); memcpy(out+1000,m+0x5800,1000);
    memcpy(out+2000,m+b->wallz,40);
    out[2040]=m[b->camx];out[2041]=m[b->camy];
    out[2042]=m[b->eye];out[2043]=m[b->angle];
}

static void load(Build *b,const char *name,const char *probes){
    FILE *f=fopen(name,"rb");
    assert(f && fread(b,sizeof(*b),1,f)==1 && fgetc(f)==EOF);
    fclose(f);
    f=fopen(probes,"rb"); assert(f);
    byte row[2044],out[2044];
    for(int i=0;i<32;i++){
        assert(fread(row,sizeof(row),1,f)==1);
        compute(b,row[0],row[1],row[2],row[3],out);
        if(memcmp(out,row+4,2040)){
            fprintf(stderr,"py65 mismatch %s probe %d\n",name,i);exit(2);
        }
    }
    fclose(f);
}

int main(int argc,char **argv){
    assert(argc==4);
    int id=atoi(argv[1]),parts=atoi(argv[2]),limit=atoi(argv[3]);
    load(&base,"baseline","baseline.probes");
    load(&test,"fine","fine.probes");
    assert(memcmp(base.m+base.city,test.m+test.city,256)==0);
    byte ref[2044],out[2044]; int n=0,points=0,shortened=0,full=0,allocated=0;
    for(int py=0;py<128;py++)for(int px=0;px<128;px++){
        if(base.m[base.city+py/8*16+px/8] || (px>=116 && py>=40 && py<64))continue;
        if(points++%parts!=id || (limit && n>=limit*128))continue;
        for(int d=0;d<2;d++)for(int h=0;h<256;h+=4){
            compute(&base,px,py,h,d,ref);compute(&test,px,py,h,d,out);
            if(memcmp(ref+2000,out+2000,44)){
                int j=2000;while(ref[j]==out[j])j++;
                fprintf(stderr,"Mismatch at player (%d,%d) heading %d mode %d, camera (%u,%u) eye %u, index %d, v5 %u, compiled %u\n",
                        px,py,h,d,ref[2040],ref[2041],ref[2042],j,ref[j],out[j]);return 3;
            }
            int slots=test.m[test.chalk];
            assert(slots<=24 && test.m[test.truncated]==0);
            shortened+=(test.m[test.shortened]>0);
            full+=(slots==24);
            allocated+=slots;
            unsigned used=0;
            for (int i=0;i<1000;i++) {
                if (out[i]>=216) assert(out[i]==216+i%40);
                else if(out[i]>=192) {
                    int k=out[i]-192;
                    assert(k<slots && out[i+1000]==7 && !(used & (1u<<k)));
                    used|=1u<<k;
                }
            }
            n++;
        }
    }
    printf("%d %d %d %d\n",n,shortened,full,allocated);return 0;
}
