from persistence import *
b=Native('fine');drive=Drive()
for z in [0,4,111,166]:
 b.pose(97,34,0,0,z)
 if not z:drive.key(b,1)
 m,c,s=b.m,b.cpu,b.s
 print('IDs',[(hex(lo+hi*256),route,x,y) for lo,hi,route,x,y,_,_ in b.walkers()])
 m.keys=16;m[s['keylast']]=0;c.pc=s['controls'];c.stPushWord(0x6ff)
 b.until(s['releasef1'])
 rows=[]
 for i in range(25):
    line=''.join(chr(v+64 if v<32 else v) for v in m[1024+i*40:1064+i*40]).rstrip()
    if line:rows.append(line)
 print('\n'.join(rows))
 m.keys=0;b.until(s['exitf1'])
 m.keys=16;b.until(0x700)
 c.pc=s['mainloop'];m.keys=0
 for lo,hi,line,x,y,gait,col in b.walkers():
    uid=lo+hi*256
    expected=f'{uid:04X}   {line:02X}   {x:02X} {y:02X}   {decode(0x9358,uid)[1]:04X}'
    assert expected in '\n'.join(rows),expected
