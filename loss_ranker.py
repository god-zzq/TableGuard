"""Exploratory cross-source review ranking. Requires NumPy only."""
from pathlib import Path
import argparse
import json
import statistics
import numpy as np
from score_queue import FIELDS, rank as score_documents

OUT=Path(__file__).resolve().parent/'out'
PENALTIES=(0.01,0.1,1.,10.,100.,1000.)


def features(doc):
    rows=doc['rows']
    if not rows:
        raise ValueError('no regions')
    vectors=[]
    for r in rows:
        missing=r['missing']
        if len(missing)!=3 or any(type(x) is not bool for x in missing):
            raise ValueError('invalid parser flags')
        vectors.append([r['cross'],r['within'],*missing])
    a=np.asarray(vectors,dtype=float)
    if not np.all((a>=0)&(a<=1)):
        raise ValueError('invalid disagreement')
    return a.mean(axis=0)


def fit(x,y,penalty):
    if penalty<=0 or len(x)<2 or len(x)!=len(y):
        raise ValueError('training inputs')
    center=x.mean(axis=0)
    spread=x.std(axis=0)
    spread[spread<1e-12]=1.
    z=(x-center)/spread
    beta=np.linalg.solve(z.T@z+penalty*np.eye(x.shape[1]),z.T@(y-y.mean()))
    # Export coefficients in original units, with an unpenalized intercept.
    weights=beta/spread
    return dict(intercept=float(y.mean()-center@weights),weights=dict(zip(FIELDS,weights.tolist())))


def predict(model,x):
    return np.clip(model['intercept']+x@np.array([model['weights'][f] for f in FIELDS]),0.,1.)


def train(docs):
    if len(docs)<3:
        raise ValueError('leave-one-out fitting requires at least three documents')
    if len({d['doc'] for d in docs}) != len(docs):
        raise ValueError('duplicate document')
    if any(type(r['loss']) not in (float, int) or not 0 <= r['loss'] <= 1
           for d in docs for r in d['rows']):
        raise ValueError('invalid regional target')
    x=np.stack([features(d) for d in docs])
    y=np.array([statistics.mean(r['loss'] for r in d['rows']) for d in docs])
    if not np.all((y>=0)&(y<=1)):
        raise ValueError('invalid target')
    errors=[]
    for penalty in PENALTIES:
        held=[]
        for i in range(len(x)):
            keep=np.arange(len(x))!=i
            model=fit(x[keep],y[keep],penalty)
            held.append(float(predict(model,x[i])))
        errors.append(dict(penalty=penalty,mae=float(np.mean(np.abs(y-held)))))
    winner=min(errors,key=lambda r:(r['mae'],-r['penalty']))
    return dict(**fit(x,y,winner['penalty']),penalty=winner['penalty'],validation=errors,
                training_mean=float(y.mean()))


def rank(train_docs,evaluation_docs):
    train_ids={d['doc'] for d in train_docs}
    eval_ids={d['doc'] for d in evaluation_docs}
    if train_ids & eval_ids or len(train_ids)!=len(train_docs) or len(eval_ids)!=len(evaluation_docs):
        raise ValueError('duplicate document')
    model=train(train_docs)
    x=np.stack([features(d) for d in evaluation_docs])
    return model,predict(model,x)


def choose(scores,k):
    # Equal expected inclusion probability for an entire tied boundary.
    if k<1 or k>len(scores):
        raise ValueError('budget')
    a=np.array(scores)
    cut=np.sort(a)[-k]
    selected=(a>cut).astype(float)
    selected[a==cut]=(k-selected.sum())/np.sum(a==cut)
    return selected


def share(weights,losses):
    if not np.sum(losses):
        return None
    return float(weights@losses/np.sum(losses))


def run():
    source=json.loads((OUT/'triage.json').read_text())
    us,eu=source['US']['docs'],source['EU']['docs']
    if len(us)!=40 or len(eu)!=27:
        raise ValueError('wrong sample')
    model,scores=rank(us,eu)
    # Evaluation labels are read only after predictions have been computed.
    grids=json.loads((OUT/'fixed-columns.json').read_text())['EU']['rows']
    grid={(r['doc'],*r['key']):r['text_fixed'] for r in grids}
    if len(grid)!=len(grids):
        raise ValueError('duplicate region')
    content=np.array([d['loss'] for d in eu])
    fixed=np.array([statistics.mean(1-grid.pop((d['doc'],*r['key'])) for r in d['rows']) for d in eu])
    if grid:
        raise ValueError('extra region')
    x=np.stack([features(d) for d in eu])
    ranks=dict(ridge=scores,cross=x[:,0],within=x[:,1])
    result=dict(model=model,numpy=np.__version__,mae=float(np.abs(scores-content).mean()),
                constant_mae=float(np.abs(model['training_mean']-content).mean()),budgets=[],
                documents=[dict(doc=d['doc'],prediction=float(scores[i]),content_loss=float(content[i]),
                                fixed_loss=float(fixed[i]),features=dict(zip(FIELDS,x[i].tolist())))
                           for i,d in enumerate(eu)])
    for baseline in source['EU']['budgets']:
        k=baseline['budget']
        row=dict(k=k,random=k/len(eu))
        for name,values in ranks.items():
            weights=choose(values,k)
            selected={d['doc']:float(w) for d,w in zip(eu,weights) if w}
            if name!='ridge' and selected!=baseline[name]['selected']:
                raise ValueError(('baseline changed',name,k))
            row[name]=dict(content=share(weights,content),fixed=share(weights,fixed),selected=selected)
        result['budgets'].append(row)
    # Diagnose sensitivity to individual US documents, keeping the selected penalty fixed.
    xtrain=np.stack([features(d) for d in us])
    ytrain=np.array([d['loss'] for d in us])
    original=choose(scores,7)
    overlap=[]
    for i in range(len(us)):
        keep=np.arange(len(us))!=i
        revised=predict(fit(xtrain[keep],ytrain[keep],model['penalty']),x)
        overlap.append(float(np.abs(original-choose(revised,7)).sum()/2))
    result['slot_change']=dict(maximum=max(overlap),mean=statistics.mean(overlap),
                               changed=sum(x>1e-10 for x in overlap))
    tmp=OUT/'ridge.tmp'
    tmp.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
    tmp.replace(OUT/'ridge.json')
    print(model)
    print(result['mae'],result['constant_mae'],result['slot_change'])
    for row in result['budgets']:
        print(row['k'],[(name,round(row[name]['content'],5),round(row[name]['fixed'],5)) for name in ranks])


def demo():
    """Exercise the actual fitter without reading or writing study files."""
    examples = Path(__file__).resolve().parent / 'examples'
    docs = json.loads((examples / 'training.json').read_text(encoding='utf8'))
    inputs = json.loads((examples / 'inputs.json').read_text(encoding='utf8'))
    if {d['doc'] for d in docs} & {d['doc'] for d in inputs}:
        raise ValueError('duplicate document')
    model = train(docs)
    return {
        'synthetic': True,
        'training_documents': len(docs),
        'model': model,
        'queue': score_documents(model, inputs),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--demo', action='store_true', help='use synthetic records (default)')
    mode.add_argument('--research', action='store_true', help='requires separately held study records')
    args = parser.parse_args()
    if args.research:
        if not all((OUT / name).is_file() for name in ('triage.json', 'fixed-columns.json')):
            parser.error('Study records are not distributed. Use --demo for the synthetic example.')
        run()
    else:
        print(json.dumps(demo(), indent=2, allow_nan=False))
