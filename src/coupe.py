"""Draw the close rear of the car directly on its four-sprite grid."""
from PIL import Image
def tail():
    rows=[
    '................................................',
    '................................................',
    '..............kkkkkkkkkkkkkkkkkkkk..............',
    '............kkwwwwwwwwwwwwwwwwwwwwkk............',
    '...........krkkkkkkkkkkkkkkkkkkkkkkrk...........',
    '..........krkkwwwwwwwkkkkkkkkkkwwkkkrk..........',
    '.........krkkwwwwwwkkkkkkkkkkwwkkkkkkrk.........',
    '........krkkwwwwwkkkkkkkkkkwwkkkkkkkkkrk........',
    '...kkkkkrkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkrkkkkk...',
    '..kwwkrwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwrkwwk..',
    '...krrrrrrrrrrrkkkkkkkkkkkkkkkkkkrrrrrrrrrrrk...',
    '...krwwwwwwwwwwrrrrrrrrrrrrrrrrrrwwwwwwwwwwrk...',
    '..krkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkrk..',
    '..krkwwwwkwwwwkwwwwkkkkkkkkkkwwwwkwwwwkwwwwkrk..',
    '..krkrrrrkrrrrkrrrrkkkkwwkkkkrrrrkrrrrkrrrrkrk..',
    '..krkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkrk..',
    '...krrrrrrrrrrrrrkkkwwwwwwwwkkkrrrrrrrrrrrrrk...',
    '...krwwwwwwrrrrrrkkkwwkkwwwwkkkrrrrrrwwwwwwrk...',
    '....kkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk....',
    '.....kkkkkwwkkkkkkkkkkkkkkkkkkkkkkkkwwkkkkk.....',
    '......kkkkkkkk....................kkkkkkkk......']
    im=Image.new('P',(48,21))
    for y,line in enumerate(rows):
        assert len(line)==48,(len(line),line)
        for x,c in enumerate(line):im.putpixel((x,y),'.krw'.index(c))
    return im

def turn(pose):
    """Three-quarter rear poses share the grille, louvers, glass and wheels."""
    from PIL import ImageDraw
    if not pose:return tail()
    im=Image.new('P',(48,21))
    draw=ImageDraw.Draw(im)
    def poly(col,*pts):draw.polygon(pts,fill=col)
    def line(col,*pts):draw.line(pts,fill=col)
    # The camera lags behind the car. Keep the wheelbase planted while
    # steering into the corner. Coordinate units are multicolor samples.
    wide=abs(pose)==2
    x=24 if wide else 32
    n=46 if wide else 45
    y=14 if wide else 15
    a=10 if wide else 8
    draw.ellipse((1,15,n-2,20),fill=1)
    poly(1,(1,13),(3,10),(a+3,8),(a+8,3),(x+5,2),(x+10,7),(n-2,8),(n,10),(n,y-1),(x+4,19),(3,20))
    poly(2,(2,13),(4,10),(a+3,9),(a+8,3),(x+5,3),(x+10,8),(n-2,8),(n-1,10),(n-1,y-2),(x+3,18),(3,19))
    # Roof and rear glass
    poly(1,(a,10),(a+7,4),(x-4,4),(x+1,9))
    line(3,(a+7,4),(x-4,4),(x+5,3))
    line(3,(a+1,10),(x,9))
    poly(3,(a+5,9),(a+8,5),(a+12,5),(a+8,9))
    line(3,(x-8,5),(x-11,8))
    # Door glass, chrome strip, sill
    poly(1,(x-2,5),(x+4,4),(x+9,8),(x+2,9))
    line(3,(x+2,5),(x+5,8))
    line(3,(x+2,10),(n-2,8))
    line(1,(x+2,13),(n-1,10))
    line(1,(x+2,17),(n-1,y-2))
    line(1,(x+8,10),(x+9,14))
    line(3,(x+5,11),(x+7,11))
    # Rear fascia and paired tail lamps
    line(1,(4,11),(x+1,10))
    line(3,(3,12),(x+1,11))
    poly(1,(2,13),(x+1,12),(x+1,15),(2,16))
    for light in (4,x-9):
        iy=14 if light==4 else 13
        for j in range(3):
            left=light+j*3
            line(3,(left,iy),(left+1,iy))
            line(2,(left,iy+1),(left+1,iy+1))
    mid=(x+2)//2
    draw.rectangle((mid-2,15,mid+2,16),fill=3)
    draw.point((mid,16),fill=1)
    line(3,(4,17),(8,17))
    line(3,(x-6,16),(x,16))
    line(1,(3,18),(x+2,17))
    # Tire arcs over the panel. One hub highlight faces the street.
    for cx,cy,w in ((x+4,16,3),(n-4,y-2,2)):
        draw.ellipse((cx-w,cy-3,cx+w,cy+3),fill=1)
        draw.ellipse((cx-1,cy-1,cx+1,cy+1),fill=3)
        draw.point((cx,cy),fill=1)
    draw.line((7,20,11,20),fill=1)
    if pose<0:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im
