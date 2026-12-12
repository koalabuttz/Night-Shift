import numpy as np

def curb_tiles(T, slots, low, chars, pack):
    # Atlas describes the three rows touched by an inclined curb inside a single wall column.
    saved={};bands=[[],[],[]]
    for delta in (-8,-4,0,4,8):
        for level in (0,2,4,6):
            for j,offset in enumerate((-8,0,8)):
                points=level+delta*(np.arange(4)-1.5)/4
                y=offset+np.arange(8)[:,None]
                pixels=np.where(y<points,2,np.where(y<points+1,0,1))
                if np.all(pixels==2) or np.all(pixels==1):
                    bands[j].append(0);continue
                data=pack(pixels)
                if data not in saved:
                    code=slots.pop(0)
                    if not code:code=slots.pop(0) # zero denotes a continuation outside this tile
                    saved[data]=code
                    if code<64:low[8*code:8*code+8]=data
                    else:chars[code-64]=data
                bands[j].append(saved[data])
    for name,row in zip(('curbupper','curbmiddle','curblower'),bands):T[name]=bytes(row)
    T['edgeclass']=bytes(0 if n<-2 else 4 if n<0 else 8 if n==0 else 12 if n<=2 else 16 for n in range(-8,9))
