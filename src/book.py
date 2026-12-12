def page():
    rows={1:'NIGHT SHIFT    /    32768 RESIDENTS',
          3:'SEED        CLOCK        MET',
          5:'  ID     RT   X  Y    SLOT  MO  GO   MET',
          15:'> NEAREST    * REMEMBERS YOU',
          16:'GO  B BUS  C CAR  V VAN  T TAXI',
          18:'SPACE  WAVE       F3  SKIP HALF A DAY',
          20:'F5  SAVE     F7  LOAD     DRIVE 8',
          21:'GREEN OK     RED FAILED OR TOO FAR',
          23:'F1  RETURN TO THE STREET'}
    out=[]
    for i,text in rows.items():
        start=1024+40*i
        assert len(text)<=40 and start&255
        out.extend([start&255,start>>8])
        out.extend(ord(c)&63 for c in text)
        out.append(255)
    return 'booktext: .byte '+','.join(map(str,out+[0]))+'\n'
