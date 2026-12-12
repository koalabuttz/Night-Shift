"""Hires neon letters and multicolor rear light streaks."""
def compile_signs(T,codes,glyphs,take):
    font={
       'H':[17,17,31,17,17],'O':[14,17,17,17,14],'T':[31,4,4,4,4],
       'E':[31,16,30,16,31],'L':[16,16,16,16,31],'B':[30,17,30,17,30],
       'A':[14,17,31,17,17],'R':[30,17,30,18,17],'C':[15,16,16,16,15],
       'F':[31,16,30,16,16],'J':[7,2,2,18,12],'Z':[31,2,4,8,31],
       'I':[14,4,4,4,14],'N':[17,25,21,19,17],'+':[4,4,31,4,4],
       'V':[17,17,17,10,4],'!':[4,4,4,0,4],'-':[0,0,31,0,0],
       '>':[4,4,21,14,4],' ':[0,0,0,0,0]}
    letters={}
    def letter(c):
        if c not in letters:
            n=codes.pop(0)
            glyphs[8*n:8*n+8]=bytes([128]+[128+(v<<1) for v in font[c]]+[128,128])
            letters[c]=n
        return letters[c]
    words=['HOTEL','CAFE>','JAZZ>','BAR>>','INN>>']
    T['letters']=bytes(letter(c) for word in words for c in word[::-1])
    T['signink']=bytes(x for x in (3,7,4,1,3) for _ in range(5))
    # Building material and bay determine the sign. The center of the
    # projected window is the anchor, irrespective of the viewer's heading.
    choices=[(),((4,0),(10,3)),((7,4),(9,1)),((8,2),(2,0)),((4,1),),((7,3),(10,1)),((6,1),)]
    T['marquee']=bytes(255 if b not in dict(row) else dict(row)[b]*5 for row in choices for b in range(16))
    trail=[take(z) for z in [
        '0000 0222 0022 0000 1110 0020 0000 0000',
        '0000 2200 2000 0000 0010 2220 0000 1000',
        '0000 0000 0100 0022 0000 0000 0000 0111',
        '1100 0000 0000 2000 0000 0010 0000 0000',
        '0000 0100 0000 0000 0020 0000 0000 1000',
        '0000 0000 0000 0100 2000 0000 0000 0000']]
    T['reflection']=bytes(trail)
