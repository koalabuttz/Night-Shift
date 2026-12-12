"""Share visible roof cells with an earlier slot of exactly the same recipe."""
import re
def apply(src,T,mode='loom'):
    if mode.startswith('flow_'):
        import weight
        src=weight.attach(src)
        mode=mode[5:]
    if mode=='solo':return src
    if mode.startswith(('run','wide')):
        kind,_,rest=mode.partition('_')
        src=span(src,T,kind)
        if not rest:return src
        mode=rest
    assert mode in ('loom','single','temporal')
    for j in range(9):
        old=f' txa\n clc\n adc #216\nedgeplace{j}: sta ${17408+40*j:04x},x\n jsr queuetile'
        assert old in src
        src=src.replace(old,f' jsr queuetile\nedgeplace{j}: sta ${17408+40*j:04x},x')
    i=src.index('trimroof:');j=src.index('dispatchroof:',i)
    routine='''trimroof:
 ldx column
 ldy #63
 jsr queuetile
 ldy column
 sta (destptr),y
 lda destptr+1
 and #3
 ora #4
 sta destptr+1
 lda #14
 sta (destptr),y
 rts
queuetile:
 tya
 cmp lasttile,x
 bne lookowner
 lda slope
 cmp lastmask,x
 beq selftile
lookowner:
'''
    if mode=='single':
        routine+=''' cpx #0
 beq refreshrim
 tya
 cmp lasttile-1,x
 bne refreshrim
 lda slope
 cmp lastmask-1,x
 bne refreshrim
 txa
 adc #214
 rts
'''
    else:
        T['owners']=bytes(128)
        routine+=''' tya
 eor slope
 tay
 lda owners,y
 cmp column
 bcs ownerfail
 tax
 lda lastmask,x
 cmp slope
 bne ownerfail
 tya
 eor slope
 cmp lasttile,x
 bne ownerfail
 txa
 adc #215
 ldx column
 rts
ownerfail:
 ldx column
 txa
 sta owners,y
 tya
 eor slope
 tay
'''
    routine+='''refreshrim:
 tya
 sta lasttile,x
 lda slope
 sta lastmask,x
 ldy rimdirty
 txa
 sta dirtycols,y
 inc rimdirty
selftile:
 txa
 clc
 adc #216
 rts
'''
    src=src[:i]+routine+src[j:]
    return src

def span(src,T,kind):
    # One column interval replaces six independent X additions. Covered
    # columns use exactly the same floor rounding as the original sampler.
    assert T['maskoffset']==bytes(v%256 for v in (-20,-12,-4,4,12,20))
    start='setmasks:\n lda #0\n sta copyneeded'
    assert src.count(start)==1
    body='''setmasks:
 lda objpxhi
 bne slowmask
 lda widex
 bne slowmask
 lda objpx
 sec
 sbc #20
 bcc slowmask
 lsr
 lsr
 lsr
 tay
'''
    if kind=='run':
        body+=''' ldx #6
testspan:
 lda wallz,y
 cmp best
 bcc slowmask
 iny
 dex
 bne testspan
 jmp freepair
'''
    else:
        body+=''.join(f' lda wallz+{i},y\n cmp best\n bcc slowmask\n' for i in range(6))
        body+=' jmp freepair\n'
    body+='slowmask:\n lda #0\n sta copyneeded'
    src=src.replace(start,body)
    return src.replace(' bne maskedcopy\n',' bne maskedcopy\nfreepair:\n')
