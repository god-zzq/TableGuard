"""User-selected rectangles only. Units are displayed PDF points before padding."""
import json
import math
from pathlib import Path
import benchmark as b
from paired import pdfplumber
from loss_ranker import features, FIELDS
from score_queue import rank
from budget_choice import choose

MODEL=json.loads(Path(__file__).with_name('queue_weights.json').read_text())


def frame_offset(page,aux):
    def same(a,b):
        return len(a)==len(b) and all(abs(x-y)<=.01 for x,y in zip(a,b))
    if same(page.rect,aux.bbox):
        return 0,0
    crop=page.cropbox
    if (not page.rotation and not aux.rotation and tuple(page.mediabox[:2])==(0,0)
            and same(page.mediabox,aux.bbox) and aux.cropbox and same(crop,aux.cropbox)
            and page.mediabox.contains(crop) and same((crop.width,crop.height),page.rect[2:])):
        return crop.x0,crop.y0
    raise ValueError('两种解析器的页面边界不同，不能可靠对齐')


def signals(path, regions):
    if not regions:
        raise ValueError('请先框选表格')
    rows=[]
    seen=set()
    with b.fitz.open(path) as doc, pdfplumber.open(path) as other:
        for page_no, coords in regions:
            if not 1<=page_no<=len(doc) or len(coords)!=4 or not all(map(math.isfinite,coords)):
                raise ValueError('页码或坐标无效')
            key=(page_no,*coords)
            if key in seen:
                raise ValueError('同一个区域重复选择')
            seen.add(key)
            page=doc[page_no-1]
            if page.rotation:
                page.remove_rotation()
            if len(other.pages)!=len(doc):
                raise ValueError('解析器识别到的页数不一致，请检查 PDF 文件头或重新导出文档。')
            aux=other.pages[page_no-1]
            dx,dy=frame_offset(page,aux)
            rect=b.fitz.Rect(coords)
            if rect.is_empty or not page.rect.contains(rect):
                raise ValueError('框选区域越界')
            rect=(rect+(-3,-3,3,3)) & page.rect
            first=b.extract(page,rect,'text')
            lines=b.extract(page,rect,'lines')
            choices=aux.crop(tuple(rect+(dx,dy,dx,dy)),strict=False).extract_tables(
                {'vertical_strategy':'text','horizontal_strategy':'text'})
            matrix=max(choices,key=lambda m:len(m)*len(m[0]),default=[])
            second=b.tokens(x for row in matrix for x in row)
            rows.append(dict(cross=1-b.f1(first,second),within=1-b.f1(first,lines),
                             missing=[not first,not second,not lines]))
    return dict(zip(FIELDS,features({'rows':rows}).tolist()))


def evaluate_file(path,regions):
    path=Path(path)
    x=signals(path,regions)
    row=dict(doc=path.name,features=x,regions=len(regions))
    row['effects']={k:v*MODEL['weights'][k] for k,v in x.items()}
    row['prediction']=rank(MODEL,[row])[0]['prediction']
    row['needs_manual']=x['primary_missing']>0 or x['second_missing']>0
    return row


def order(items):
    # Missing outputs remain visible at any score. Equal scores are tied.
    return sorted(items,key=lambda key:(-items[key]['prediction'],str(key)))


def review_plan(results, boxes, limit='', method='prediction'):
    """Whole-file selection, greedy by default. Count each marked page once per document."""
    raw=limit.strip()
    if raw and (len(raw)>9 or not raw.isascii() or not raw.isdecimal() or int(raw)<1):
        raise ValueError('页数上限请填 1 至 999999999 的整数，或留空。')
    if method not in ('prediction','cross','optimal'):
        raise ValueError('未知排序方式')
    cap=int(raw) if raw else None
    left=cap
    scores={p:(r['prediction'] if method!='cross' else r['features']['cross'])
            for p,r in results.items()}
    costs={}
    for p in scores:
        pages=len({n for n,_ in boxes[p]})
        if not pages or len(boxes[p])!=results[p]['regions']:
            raise ValueError('选框已更改，请重新计算。')
        costs[p]=pages
    winners=None
    if method=='optimal':
        winners=choose([(p,costs[p],scores[p]) for p in sorted(scores,key=lambda f:(f.name.casefold(),f.name))],cap)
    plan={}
    for p in sorted(scores,key=lambda f:(winners is not None and f not in winners,-scores[f],f.name.casefold(),f.name)):
        pages=costs[p]
        picked=(p in winners) if winners is not None else (left is None or pages<=left)
        if picked and left is not None:
            left-=pages
        plan[p]=dict(results[p],method=method,score=scores[p],pages=pages,
                     page_limit=cap,selected=picked,remaining=left)
    return plan
