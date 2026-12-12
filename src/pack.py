"""Optimal token boundaries for the existing backwards loader.
Nearby matches use a two-byte instruction. Keep the longest match for
each cost class and price every valid prefix, including overlapping copies.
"""
from collections import defaultdict,deque

def compress(raw):
    data=raw[::-1];n=len(data)
    costs=[0]*(n+1);moves=[0]*n;offset=[0]*n
    # The nearest next position on this reversed sweep points to bytes
    # that would still be empty. Index earlier occurrences instead.
    index=defaultdict(list)
    for i in range(n-2):
        index[data[i:i+3]].append(i)
    # Each literal span ending at k costs k-i+1. Track the minimum of
    # k+costs[k] over feasible endings in a monotone deque.
    queue=deque()
    for i in reversed(range(n)):
        while queue and queue[0]>i+63:queue.popleft()
        while queue and costs[queue[-1]]+queue[-1]>=costs[i+1]+i+1:queue.pop()
        queue.append(i+1)
        k=queue[0]
        costs[i]=costs[k]+k-i+1;moves[i]=k-i
        if i+3>n:continue
        old=index[data[i:i+3]]
        last=old.pop()
        assert last==i
        limit=min(130,n-i)
        length=2
        nearby=2
        for p in reversed(old):
            if length==limit:break
            if data[p+length]!=data[i+length]:continue
            if data[p:p+length]!=data[i:i+length]:continue
            l=length+1
            while l<limit and data[p+l]==data[i+l]:l+=1
            length=l;offset[i]=i-p
            if i-p<2048:
                nearby=min(10,l)
                near_offset=i-p
        if length>=3:
            least=min(costs[i+3:i+length+1])
            if least+3<costs[i]:
                costs[i]=least+3
                moves[i]=i-costs.index(least,i+3,i+length+1)
        if nearby>=3:
            least=min(costs[i+3:i+nearby+1])
            if least+2<costs[i]:
                costs[i]=least+2
                moves[i]=i-costs.index(least,i+3,i+nearby+1)
                offset[i]=near_offset
    packed=bytearray();i=0
    while i<n:
        l=moves[i]
        if l<0:
            d=offset[i]
            if d<2048 and -l<=10:
                packed.extend((64+(-l-3)*8+(d>>8),d&255))
            else:
                packed.extend((125-l,d&255,d>>8))
        else:
            packed.append(l);packed.extend(data[i:i+l])
        i+=abs(l)
    assert costs[0]==len(packed)
    packed.append(0)
    return bytes(reversed(packed))
