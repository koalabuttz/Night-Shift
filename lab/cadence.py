"""Report actual full street passes separately from actor-only refreshes."""
import csv
from pathlib import Path

def stats(key,budget):
    with open(f'proof/{key}-{budget}.csv') as f:
        rows=list(csv.DictReader(f))
    # Start just after the taxi pickup. Stop as the last handbrake turn
    # ends, before the long stop. Count completions at tick resolution.
    leg=[r for r in rows if 31<=int(r['tick'])<345]
    full=sum(1-int(r['cached']) for r in leg)
    seconds=(345-31)/25
    return rows,leg,full,seconds

if __name__=='__main__':
    for key in ('play','joy'):
        for budget in (19700,17200):
            rows,leg,full,seconds=stats(key,budget)
            print(key,budget,'leg seconds',seconds,'full',full,'cached',len(leg)-full,
                  'street Hz',round(full/seconds,2),'whole run loops',len(rows))
