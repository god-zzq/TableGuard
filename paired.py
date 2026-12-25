"""A second parser and paired bootstrap resampling entire source PDFs."""
from pathlib import Path
import random,statistics,json,sys
from collections import defaultdict
import benchmark as b
import pdfplumber
def paired(rows,candidate,base='baseline'):
    docs=defaultdict(list)
    for r in rows:docs[r['doc']].append(r[candidate]-r[base])
    vals=[statistics.mean(v) for v in docs.values()]
    rng=random.Random(268)
    samples=sorted(sum(rng.choices(vals,k=len(vals)))/len(vals) for _ in range(10000))
    return dict(n=len(vals),delta=round(statistics.mean(vals),5),lo=round(samples[249],5),hi=round(samples[9749],5),
        wins=sum(x>1e-9 for x in vals),losses=sum(x< -1e-9 for x in vals))
def measure(rows):
    methods=['baseline','text','plines','ptext','pfallback']
    return {k:dict(f1=b.summarize([dict(r,lines=r[k]) for r in rows])['lines'],**paired(rows,k)) for k in methods}
def main():
    report=json.loads((b.DATA.parent/'external.json').read_text())
    rows=report['regions']
    for path in b.verify():
        mapping=b.regions(path,'-str')
        with pdfplumber.open(path) as pdf:
            for r in rows:
                if r['doc']!=path.stem:continue
                key=r['table'],r['region'],r['page']
                truth=b.tokens(c.findtext('content') for c in mapping[key].findall('cell'))
                if sum(truth.values())!=r['cells']: raise ValueError('reference mismatch')
                page=pdf.pages[r['page']-1].crop(tuple(r['bounds']),strict=False)
                candidates=[]
                for strategy in ['lines','text']:
                    tables=page.extract_tables({'vertical_strategy':strategy,'horizontal_strategy':strategy})
                    matrix=max(tables,key=lambda m:len(m)*len(m[0]),default=[])
                    pred=b.tokens(x for row in matrix for x in row)
                    candidates.append(pred)
                    r['p'+strategy]=b.f1(pred,truth)
                r['pfallback']=b.f1(candidates[0] or candidates[1],truth)
                r['pmiss']=not any(candidates)
    groups={'all':rows,'clean':[x for x in rows if x['doc']+'.pdf' not in report['warnings']]}
    result={'version':pdfplumber.__version__,'scores':{k:measure(v) for k,v in groups.items()},'regions':rows}
    tmp=b.DATA.parent/'paired.tmp'
    tmp.write_text(json.dumps(result,indent=2),encoding='utf8')
    tmp.replace(b.DATA.parent/'paired.json')
    print(result['scores'])
if __name__=='__main__':main()
