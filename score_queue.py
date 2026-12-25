"""Offline scoring of exported document features. Python 3.9+, no third-party imports."""
import json
import math
from pathlib import Path
import sys


FIELDS = ('cross', 'within', 'primary_missing', 'second_missing', 'lines_missing')


def rank(model, documents):
    intercept=model['intercept']
    weights=model['weights']
    if set(weights) != set(FIELDS):
        raise ValueError('expected all five model coefficients')
    if any(type(v) not in (float, int) or not math.isfinite(v)
           for v in [intercept, *weights.values()]):
        raise ValueError('invalid coefficients')
    result=[]
    seen=set()
    for row in documents:
        name=row['doc']
        if not isinstance(name,str) or not name.strip() or name in seen:
            raise ValueError('missing or repeated document ID')
        seen.add(name)
        x=row['features']
        if set(x)!=set(weights) or any(type(v) not in (float,int) or not 0<=v<=1 for v in x.values()):
            raise ValueError('expected exactly five feature fractions in [0,1]')
        loss=intercept+math.fsum(w*x[key] for key,w in weights.items())
        result.append(dict(doc=name,prediction=min(1.,max(0.,loss))))
    return sorted(result,key=lambda r:(-r['prediction'],r['doc']))


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('python -S score_queue.py queue_weights.json examples/inputs.json')
    print(json.dumps(rank(*(json.loads(Path(path).read_text(encoding='utf-8-sig'))
                              for path in sys.argv[1:])),indent=2,allow_nan=False))
