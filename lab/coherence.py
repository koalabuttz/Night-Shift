"""Read the immutable traffic sample just before and after each physics tick.
Replay the taxi run with the interrupt falling in the geometry pass.
"""
from machine import Native
from timing_irq import buttons

def check(name):
    game=Native(name)
    s,c,m=game.s,game.cpu,game.m
    m[s['rate']]=50
    m[s['seedL']]=0x58
    m[s['seedH']]=0x93
    def snapshot():
        return tuple(m[s[key]+i] for key,count in
                [('sfleetX',21),('sdents',7),('sride',1),('swanted',2),('sstall',1),('sbroken',10),('sx',6),('scopx',3)] for i in range(count))
    bad=[]
    for tick,key in enumerate(buttons,1):
        m.joy=key^255
        c.pc=s['mainloop']
        c.step()
        game.until(s['camera'])
        before=snapshot()
        for i in range(2):
            c.irq()
            assert c.pc==s['irq']
            game.until(s['camera'])
        after=snapshot()
        if before!=after:
            bad.append((tick,before[:2],after[:2]))
    print(name,len(bad),'interrupted traffic samples changed out of',len(buttons),'first mismatch',bad[:1])
    return bad
if __name__=='__main__':
    check('play')
    assert not check('joy')
