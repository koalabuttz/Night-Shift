"""Keep the original northern cameras for scoring, two new blind loops for evaluation."""
from .oldpaths import routes as previous,state
def routes(name):
    if name=='train':return previous('train')
    if name=='quay':return previous('holdout')
    if name=='holdout':
        out=[]
        for x0,sign in [(9,1),(118,-1)]:
            for i in range(64):
                # Two cul-de-sacs just inside the northern boundary. Turn on
                # the spot and reverse on foot, turning through the seam.
                phase=i if i<32 else 63-i
                x=x0+sign*(phase*21//31)
                h=sign*(phase*8+4+(i>=32)*8)
                out.append(state(x,10+(phase*3)%5,h,19017+205*i+x0,i//8%2))
        return out
    raise ValueError(name)
