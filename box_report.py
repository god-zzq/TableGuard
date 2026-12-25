"""Independently recompute review statistics from exported per-document records."""
import json
from pathlib import Path
from math import isclose

def report(data):
    docs = data['documents']
    if len(docs)!=27 or len(data['summary'])!=13:
        raise ValueError('Wrong study size')
    base = data['summary']['original-0']['selected']
    lines = ['| Box change (pt) | Replaced | Mean loss | Captured | Outside queue | Change vs frozen queue (pp) |',
             '|---|---:|---:|---:|---:|---:|']
    for case, ref in data['summary'].items():
        rows = {i:v[case] for i,v in docs.items()}
        if sum(v['regions'] for v in rows.values())!=76:
            raise ValueError('Wrong number of regions')
        ranked = sorted(rows,key=lambda i:(-rows[i]['prediction'],i))
        top = ranked[:7]
        losses = {i:r['loss'] for i,r in rows.items()}
        total = sum(losses.values())
        inside = sum(losses[i] for i in top)
        frozen = sum(losses[i] for i in base)
        outside = sum(losses[i] for i in ranked[7:])
        changed = set(base)-set(top)
        if (ref['selected']!=top or sorted(changed)!=ref['dropped']
            or sorted(set(top)-set(base))!=ref['added']
            or not isclose(inside/total,ref['capture']) or not isclose(total/27,ref['mean_loss'])
            or rows[top[-1]]['prediction']==rows[ranked[7]]['prediction']
            or any(v['clipped'] for v in rows.values())):
            raise ValueError(case)
        lines.append(f'| {case} | {len(changed)} | {total/27:.2%} | {inside/total:.2%} | {outside/27:.2%} | {100*(inside-frozen)/total:+.2f} |')
    return '\n'.join(lines)


if __name__=='__main__':
    print(report(json.loads((Path(__file__).resolve().parent/'out/box-sensitivity.json').read_text())))
