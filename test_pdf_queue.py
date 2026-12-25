import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from tables_lab import sample,fitz
from pdf_queue import evaluate_file,order,MODEL


class QueueTests(unittest.TestCase):
    def test_sample(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'table.pdf'
            data,truth,_=sample(35)
            path.write_bytes(data)
            rect=(45,60,45+95*len(truth[0]),60+29*len(truth))
            r=evaluate_file(path,[(1,rect)])
            self.assertEqual(r['regions'],1)
            self.assertAlmostEqual(r['prediction'],MODEL['intercept']+sum(r['effects'].values()))
            self.assertNotIn('rows',r)
            self.assertEqual(path.read_bytes(),data)
            for regions in [[],[(1,rect),(1,rect)],[(2,rect)],[(1,(-1,1,3,4))],[(1,(0,1,0,2))]]:
                with self.assertRaises(ValueError):
                    evaluate_file(path,regions)

    def test_blank(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'blank.pdf'
            with fitz.open() as doc:
                doc.new_page()
                doc.new_page().set_rotation(90)
                doc.save(path)
            result=evaluate_file(path,[(1,(1,1,100,100)),(2,(2,2,120,115))])
            self.assertTrue(result['needs_manual'])
            self.assertEqual(result['regions'],2)
            self.assertEqual(result['features']['primary_missing'],1)

    def test_order(self):
        self.assertEqual(order({1:dict(prediction=.3),2:dict(prediction=.5)}),[2,1])


class BudgetTests(unittest.TestCase):
    def test_synthetic_queue_matches_desktop_plan(self):
        import json
        from score_queue import rank
        from budget_comparison import compare
        from pdf_queue import review_plan

        root = Path(__file__).resolve().parent
        inputs = json.loads((root / "examples/inputs.json").read_text(encoding="utf8"))
        values = {r["doc"]: r["prediction"] for r in rank(MODEL, inputs)}
        results = {
            Path(row["doc"]): dict(prediction=values[row["doc"]], regions=row["pages"])
            for row in inputs
        }
        boxes = {
            path: [(n + 1, None) for n in range(row["regions"])]
            for path, row in results.items()
        }
        for cap in range(1, 5):
            expected = compare(MODEL, inputs, cap)
            for mode, key in (("prediction", "highest_first"), ("optimal", "optimal")):
                plan = review_plan(results, boxes, str(cap), mode)
                selected = {p.name for p, r in plan.items() if r["selected"]}
                self.assertEqual(selected, set(expected[key]["documents"]))

    def test_plan(self):
        from pdf_queue import review_plan
        large,small,tie=map(Path,['d/long.pdf','z/a.pdf','a/B.pdf'])
        boxes={large:[(1,None),(1,None),(2,None)],small:[(1,None)],tie:[(1,None)]}
        results={p:dict(prediction=.9 if p==large else .2,regions=len(v),
                        features=dict(cross=.7 if p==tie else 0)) for p,v in boxes.items()}
        plan=review_plan(results,boxes,'1')
        self.assertEqual(list(plan),[large,small,tie])
        self.assertEqual([v['selected'] for v in plan.values()],[False,True,False])
        self.assertEqual([v['remaining'] for v in plan.values()],[1,0,0])
        self.assertEqual(plan[large]['pages'],2)
        self.assertEqual(next(iter(review_plan(results,boxes,'1','cross'))),tie)
        self.assertTrue(all(v['selected'] for v in review_plan(results,boxes).values()))
        self.assertNotIn('selected',results[small])
        for invalid in ('-1','0','1.5','x','1234567890'):
            with self.assertRaises(ValueError):
                review_plan(results,boxes,invalid)
        boxes[large].pop()
        with self.assertRaises(ValueError):
            review_plan(results,boxes,'1')


class FrameTests(unittest.TestCase):
    def test_inset(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'grid.pdf'
            data,truth,_=sample(0)
            path.write_bytes(data)
            box=(45,60,45+95*len(truth[0]),60+29*len(truth))
            base=evaluate_file(path,[(1,box)])
            self.assertEqual(base['features']['cross'],0)
            with fitz.open(stream=data,filetype='pdf') as doc:
                doc[0].set_cropbox(fitz.Rect(37,48,580,800))
                doc.save(path)
            shifted=tuple(x-d for x,d in zip(box,(37,48,37,48)))
            self.assertEqual(evaluate_file(path,[(1,shifted)]),base)

    def test_uncertain_origin(self):
        from types import SimpleNamespace
        from pdf_queue import frame_offset
        page=SimpleNamespace(rotation=0,mediabox=fitz.Rect(0,0,120,120),
            cropbox=fitz.Rect(10,10,110,110),rect=fitz.Rect(0,0,100,100))
        aux=SimpleNamespace(rotation=0,bbox=(0,0,120,120),cropbox=(5,5,105,105))
        with self.assertRaises(ValueError):
            frame_offset(page,aux)
