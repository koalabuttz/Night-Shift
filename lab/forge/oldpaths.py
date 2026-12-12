"""Hand-authored, disjoint evaluation paths. Search sees only 'train'."""
def state(x,y,h,t,car=1):
    return dict(px=x,py=y,cyaw=h%256,yaw=h%256,driving=car,ride=1 if car else 255,
                ticks=t&255,clockH=t>>8,speed=6 if car else 1,validscene=0)
def routes(name):
    if name=='train':
        # All samples are well north of the bridge. Include steering,
        # sideways looks, a switch to walking and the wall recess.
        poses=[]
        for i in range(12):
            poses.append(state(92+i%3,29+i*3,0,4*i))
            poses.append(state(28+i*5,24+i%4,(64,72,64,32,64,128,48,68,60,92,196,244)[i],300+i*5,i%2))
            poses.append(state(34,64-i*3,128+i*4,1802+i*7))
            poses.append(state(110,38+i*2,i*20,5143+i*13))
        return poses
    if name=='holdout':
        poses=[]
        for i in range(32):
            poses.append(state(14+i*3,100,64,4020+4*i))
            poses.append(state(110-i*3,98,192,61750+5*i))
            poses.append(state(49+i,101,64+(i if i<16 else 31-i)*8,382+i*3,i%2))
        return poses
    raise ValueError(name)
