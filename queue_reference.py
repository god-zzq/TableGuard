"""Conditional benchmark on the 27 exported losses, using fixed-point comparisons."""
import json
from itertools import combinations
from math import comb
from pathlib import Path
from decimal import Decimal
def reference(data,case,k=7):
    rows={i:v[case] for i,v in data['documents'].items()}
    if not 0<k<len(rows):raise ValueError(k)
    ranked=sorted(rows,key=lambda i:(-rows[i]['prediction'],i))
    losses=[Decimal(str(rows[i]['loss'])) for i in ranked]
    scale=10**max(0,-min(v.as_tuple().exponent for v in losses))
    values=[int(x*scale) for x in losses]
    observed=sum(values[:k])
    count=sum(sum(group)>=observed for group in combinations(values,k))
    total=comb(len(rows),k)
    return dict(case=case,queues=total,at_least_as_good=count,tail=count/total,
                model=observed/sum(values),random=k/len(rows),oracle=sum(sorted(values,reverse=True)[:k])/sum(values))
if __name__=='__main__':
    data=json.loads((Path(__file__).parent/'out/box-sensitivity.json').read_text(),parse_float=Decimal)
    print(json.dumps([reference(data,c) for c in data['summary']],indent=2))
