"""Evaluate known table regions. No publication of PDF content."""
from collections import Counter
from pathlib import Path
import hashlib,json,statistics,unicodedata,xml.etree.ElementTree as ET
import pymupdf as fitz

DATA=Path(__file__).resolve().parent/'out'/'tabula'
REV="2cdf3b4fd3f7e921dca8cc6814cdd9316be40f0f"

def download():
    import urllib.request,re
    DATA.mkdir(exist_ok=True,parents=True)
    base='tabulapdf/tabula-java'
    inventory=DATA/'inventory.json'
    if not inventory.exists():
        url='https://api.github.com/repos/'+base+'/git/trees/'+REV+'?recursive=1'
        with urllib.request.urlopen(url,timeout=25) as response:
            files=json.load(response)['tree']
        inventory.write_text(json.dumps(files),encoding='utf8')
    for item in json.loads(inventory.read_text(encoding='utf8')):
        name=Path(item['path']).name
        if '/competition-dataset-us/' not in item['path'] or not re.fullmatch(r'us-\d{3}a?(?:-reg\.xml|-str\.xml|\.pdf)',name):continue
        target=DATA/name
        if target.exists():continue
        url='https://raw.githubusercontent.com/'+base+'/'+REV+'/'+item['path']
        with urllib.request.urlopen(url,timeout=25) as f:blob=f.read()
        if hashlib.sha1(b'blob %d\0'%len(blob)+blob).hexdigest()!=item['sha']:raise ValueError(name)
        target.write_bytes(blob)

def verify():
    paths=[]
    for item in json.loads((DATA/'inventory.json').read_text(encoding='utf8')):
        if '/competition-dataset-us/' not in item['path']:continue
        f=DATA/Path(item['path']).name
        if f.name.endswith(('b-str.xml','b-reg.xml')):continue
        if f.suffix not in ('.pdf','.xml'):continue
        blob=f.read_bytes()
        if hashlib.sha1(b'blob %d\0'%len(blob)+blob).hexdigest()!=item['sha']:
            raise ValueError(f.name)
        if f.suffix=='.pdf':paths.append(f)
    if len(paths)!=40:raise ValueError('incomplete inventory')
    return sorted(paths)

def regions(path,suffix):
    return {(t.get('id'),r.get('id'),int(r.get('page'))):r
            for t in ET.parse(path.with_name(path.stem+suffix+'.xml')).findall('table')
            for r in t.findall('region')}

def tokens(values):
    return Counter(s for s in (' '.join(unicodedata.normalize('NFKC',v or '').split()) for v in values) if s)

def f1(a,b):
    n=sum(a.values())+sum(b.values())
    return 2*sum((a&b).values())/n if n else 0.0

def extract(page,rect,strategy):
    ts=page.find_tables(clip=rect,strategy=strategy).tables
    if not ts:return Counter()
    matrix=max(ts,key=lambda t:t.row_count*t.col_count).extract()
    return tokens(cell for row in matrix for cell in row)

def assess(path,margin=3):
    annotations=regions(path,'-str')
    bounds=regions(path,'-reg')
    if path.stem=='us-035a':
        # Three overlapping structures refer to one rectangle. Exclude all three.
        annotations={k:r for k,r in annotations.items() if k[2]!=3}
        bounds={k:r for k,r in bounds.items() if k[2]!=3}
    if annotations.keys()!=bounds.keys():raise ValueError(path)
    with fitz.open(path) as doc:
        for key,r in annotations.items():
            item={'doc':path.stem,'table':key[0],'region':key[1],'page':key[2]}
            ref=tokens(c.findtext('content') for c in r.findall('cell'))
            if not ref:raise ValueError(item)
            try:
                page=doc[key[2]-1]
                box=bounds[key].find('bounding-box')
                rect=fitz.Rect(*(float(box.get(k)) for k in ['x1','y1','x2','y2']))*page.transformation_matrix
                rect=(rect+(-margin,-margin,margin,margin))&page.rect
                if rect.is_empty:raise ValueError('empty region')
                item['bounds']=list(rect)
                a=extract(page,rect,'lines')
                b=extract(page,rect,'text')
            except Exception as e:
                item['failure']=str(e)
                a,b=Counter(),Counter()
            pick=a or b
            yield dict(item,cells=sum(ref.values()),lines=f1(a,ref),text=f1(b,ref),
                       baseline=f1(pick,ref),coverage=f1(max((a,b),key=lambda x:sum(x.values())),ref),
                       agreement=f1(a,b),both=bool(a and b),miss=not pick)

def summarize(rows):
    group={}
    for x in rows:group.setdefault(x['doc'],[]).append(x)
    result=dict(documents=len(group),regions=len(rows),misses=sum(x['miss'] for x in rows),
        failures=sum('failure' in x for x in rows),both=sum(x['both'] for x in rows))
    for metric in ['lines','text','baseline','coverage']:
        result[metric]=round(statistics.mean(statistics.mean(r[metric] for r in items) for items in group.values()),4)
    return result

def main():
    files=verify()
    rows=[]
    logs={}
    for path in files:
        fitz.TOOLS.mupdf_warnings()
        rows.extend(assess(path))
        warnings=fitz.TOOLS.mupdf_warnings()
        if warnings:logs[path.name]=warnings[:500]
    if len(set(r["doc"] for r in rows))!=40:raise ValueError("missing regions")
    report={'excluded':['us-035a page 3: three overlapping structural annotations for one box'],'revision':REV,'engine':fitz.__version__,'summary':summarize(rows),'warnings':logs,'regions':rows}
    path=DATA.parent/'external.json'
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(report,indent=2),encoding='utf8')
    tmp.replace(path)
    print(report['summary'],len(logs))
if __name__=='__main__':main()

