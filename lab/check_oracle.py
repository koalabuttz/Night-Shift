"""Deliberately disable the v5 cache to test the screen comparison on one view."""
from bench import Build,cases
a=Build('baseline')
b=Build('baseline')
q=b.s['wallcache']
b.m[q:q+2048]=bytes(2048)
case=next(cases())
_,base,_=a.frame(case,0)
_,mutated,_=b.frame(case,0)
assert base['depth']==mutated['depth']
print('Identical depth at all 40 columns.')
differ=[]
for i in range(1000):
    k=1024+i
    if base['screens'][k]!=mutated['screens'][k] or base['colors'][i]!=mutated['colors'][i]:
        differ.append((i%40,i//40))
print('Changed character or color cells, zero-based (column, row)',differ)
print('Changed groups',{k:sum(x!=y for x,y in zip(v,mutated[k])) for k,v in base.items() if v!=mutated[k]})
assert differ
