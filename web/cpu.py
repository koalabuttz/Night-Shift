"""Generate the official binary-arithmetic opcode subset used by the game."""
from py65.devices.mpu6502 import MPU
def opcode(op,mode):
    if op in ('???','BRK','SED'):return ''
    address=dict(zpg='m[pc++]',zpx='(m[pc++]+x)&255',zpy='(m[pc++]+y)&255',
            imm='pc++',abs='word()',abx='(word()+x)&65535',aby='(word()+y)&65535',
            inx='zp(m[pc++]+x)',iny='(zp(m[pc++])+y)&65535')
    addr=address.get(mode)
    if mode=='aby' and op[:2]!='ST' and op not in ('INC','DEC','ROL','ROR','ASL','LSR'):addr='index(word(),y)'
    if mode=='abx' and op[:2]!='ST' and op not in ('INC','DEC','ROL','ROR','ASL','LSR'):addr='index(word(),x)'
    if mode=='iny' and op[:2]!='ST':addr='index(zp(m[pc++]),y)'
    val='rd('+addr+')' if addr else 'a'
    b=dict(BCC='!(p&1)',BCS='p&1',BEQ='p&2',BNE='!(p&2)',BMI='p&128',BPL='!(p&128)',BVC='!(p&64)',BVS='p&64')
    if op in b:return 'v=m[pc++];if('+b[op]+'){let dest=(pc+((v<<24)>>24))&65535;spent+=1+((dest>>8)!==(pc>>8));pc=dest}'
    if op[:2]=='ST':return 'wr('+addr+','+op[2].lower()+')'
    if op[:2]=='LD':return op[2].lower()+'=nz('+val+')'
    if op in ['ADC','SBC']:return 'adc('+val+('^255' if op=='SBC' else '')+')'
    if op in ['AND','EOR','ORA']:return 'a=nz(a'+dict(AND='&',EOR='^',ORA='|')[op]+val+')'
    if op in ['CMP','CPX','CPY']:return 'v='+dict(CMP='a',CPX='x',CPY='y')[op]+'-'+val+';p=(p&254)|+(v>=0);nz(v)'
    if op in ['INC','DEC','ROL','ROR','ASL','LSR']:
        s=('q='+addr+';v=rd(q);' if addr else 'v=a;')
        s+=dict(INC='v++;',DEC='v--;',ROL='v=v*2+(p&1);p=(p&254)|(v>>8);',ROR='w=p&1;p=(p&254)|(v&1);v=(v>>1)|(w<<7);',ASL='p=(p&254)|(v>>7);v<<=1;',LSR='p=(p&254)|(v&1);v>>=1;')[op]
        return s+('wr(q,nz(v))' if addr else 'a=nz(v)')
    if op in ['TAX','TXA','TAY','TYA','TSX']:return op[-1].lower()+'=nz('+op[1].lower()+')'
    if op in ['INX','INY','DEX','DEY']:
        r=op[2].lower()
        return r+'=nz('+r+('+' if op[0]=='I' else '-')+'1)'
    return dict(JMP='pc=word()' if mode=='abs' else 'q=word();pc=rd(q)|(rd((q&65280)|((q+1)&255))<<8)',JSR='q=word();push((pc-1)>>8);push(pc-1);pc=q',RTS='pc=((pop()|(pop()<<8))+1)&65535',RTI='p=pop();pc=pop()|(pop()<<8)',NOP='',BIT='v='+val+';p=(p&61)|(v&192)|((v&a)?0:2)',TXS='s=x',PHP='push(p|48)',PHA='push(a)',PLA='a=nz(pop())',PLP='p=pop()|32',CLC='p&=254',SEC='p|=1',CLI='p&=251',SEI='p|=4',CLD='p&=247',CLV='p&=191')[op]
def generate():
    return '\n'.join('case '+str(i)+':'+opcode(*op)+';break;'for i,op in enumerate(MPU.disassemble) if op[0] not in ['???','BRK','SED'])
