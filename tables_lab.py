"""Single-table digital PDF benchmark. No network or model calls."""
import pymupdf as fitz
import random, csv, io, time
from itertools import zip_longest

def sample(i,mixed=False):
    rng=random.Random(i)
    doc=fitz.open()
    page=doc.new_page()
    rows=5+rng.randrange(4)
    cols=3+rng.randrange(3)
    truth=[[str(rng.randrange(1000,9999)) for c in range(cols)] for r in range(rows)]
    kind=['grid','missing','plain','shift','blank','split'][i%6]
    x,y=45,60
    cycle=i//120 if i<3600 else 0
    w,h=95,29
    font=10 if not cycle else [8,10,12,14,16][(cycle-1)%5]
    if cycle: h=[29,24,20,18,26,32][(cycle-1)//5]
    if kind!='plain':
        for c in range(cols+1):
            if kind=='missing' and c==1: continue
            page.draw_line((x+c*w,y),(x+c*w,y+h*rows))
        for r in range(rows+1):
            page.draw_line((x,y+h*r),(x+w*cols,y+h*r))
    for r,row in enumerate(truth):
        for c,v in enumerate(row):
            if kind=='blank' and r==2 and c==1:
                row[c]=''
                continue
            offset=54 if kind=='shift' and r==1 and c==0 else 0
            if mixed and c==0:
                v=['-'+v,v[:2]+'.'+v[2:],v[:2]+' '+v[2:]][r%3]
                row[c]=v
            if kind=='split' and r==1 and c==1: v=v[:2]+'   '+v[2:]
            page.insert_text((x+c*w+8+offset,y+r*h+min(18,h-3)),v,fontsize=font)
    data=doc.tobytes()
    doc.close()
    return data,truth,kind

def parse(page,strategy):
    tables=page.find_tables(strategy=strategy).tables
    if not tables:return []
    raw=max(tables,key=lambda t:t.row_count*t.col_count).extract()
    return [[(s or '').strip() for s in row] for row in raw if any(row)]

def compare(data):
    with fitz.open(stream=data,filetype='pdf') as doc:
        if doc.needs_pass or not len(doc): raise ValueError('需要未加密的 PDF')
        page=doc[0]
        a=parse(page,'lines')
        b=parse(page,'text')
    primary=a or b
    if not primary:return dict(rows=[],alternate=[],flags=[],review=True,agreement=None)
    flags=[]
    for i,(left,right) in enumerate(zip_longest(a,b,fillvalue=[])):
        for j,(x,y) in enumerate(zip_longest(left,right)):
            if x!=y:flags.append([i+1,j+1])
    size=sum(max(len(x),len(y)) for x,y in zip_longest(a,b,fillvalue=[]))
    return dict(rows=primary,alternate=b,flags=flags,review=bool(flags),
                agreement=round(1-len(flags)/max(1,size),4))

def export(rows):
    out=io.StringIO()
    csv.writer(out).writerows([["'"+s if s.lstrip().startswith(('=','+','-','@')) else s for s in row] for row in rows])
    return out.getvalue()

def run(i,folder,mixed=False):
    data,truth,kind=sample(i,mixed)
    (folder/f'{i}.pdf').write_bytes(data)
    t=time.perf_counter()
    result=compare(data)
    return dict(id=i,layout=kind,truth=truth,error=result['rows']!=truth,
                ms=round((time.perf_counter()-t)*1000,2),**result)

def metrics(items):
    counts=[sum(x['error']==e and x['review']==r for x in items)
            for e,r in [(1,1),(0,1),(1,0),(0,0)]]
    tp,fp,fn,tn=counts
    def ratio(a,b):return round(a/b,4) if b else None
    return dict(n=len(items),tp=tp,fp=fp,fn=fn,tn=tn,precision=ratio(tp,tp+fp),
                recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fp+fn),
                exact=ratio(tn+fp,len(items)),mean_ms=ratio(sum(x['ms'] for x in items),len(items)))

