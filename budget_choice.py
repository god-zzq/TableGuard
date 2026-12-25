"""Whole-file page-budget allocation using model scores alone."""
from math import isfinite


def choose(items,limit):
    """Return selected keys for ordered (key, marked page count, score) triples.

    Maximize summed scores, then number of files, then minimize pages.
    Among remaining ties prefer inclusion of the earliest input file.
    """
    items=list(items)
    if limit is not None and (type(limit)!=int or limit<0):
        raise ValueError('Invalid limit')
    if len({key for key,_,_ in items})!=len(items):
        raise ValueError('Duplicate file')
    for _,cost,value in items:
        if type(cost)!=int or cost<1 or type(value) not in (float,int) or not isfinite(value) or not 0<=value<=1:
            raise ValueError('Invalid page count or score')
    if limit is None or limit>=sum(c for _,c,_ in items):
        return {key for key,_,_ in items}
    # Binary floats have power-of-two denominators. Scale to a common unit
    # so equally valued subsets tie regardless of accumulation order.
    denominator=max((v.as_integer_ratio()[1] for _,_,v in items),default=1)
    states={0:(0,0,0)}
    for i,(_,cost,value) in enumerate(items):
        if cost>limit:
            continue
        numerator,divisor=value.as_integer_ratio()
        weight=numerator*(denominator//divisor)
        bit=1<<(len(items)-1-i)
        for used,(total,count,mask) in list(states.items()):
            target=used+cost
            if target>limit:
                continue
            candidate=(total+weight,count+1,mask|bit)
            if target not in states or candidate>states[target]:
                states[target]=candidate
    _,_,_,mask=max((v,n,-used,bits) for used,(v,n,bits) in states.items())
    return {key for i,(key,_,_) in enumerate(items) if mask & (1<<(len(items)-1-i))}
