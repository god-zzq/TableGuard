"""Local Tk smoke test. Run with a logged-in graphical session."""
import json
import tkinter as tk
from types import SimpleNamespace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from queue_window import Queue
from tables_lab import fitz


def run():
    root=tk.Tk()
    root.attributes('-alpha',0)
    try:
        q=Queue(root)
        root.update()
        with patch('queue_window.messagebox.showwarning',side_effect=AssertionError),patch(
                'queue_window.messagebox.showerror',side_effect=AssertionError):
            q.demo()
            root.update()
            assert len(q.results)==3 and q.image.width()>100
            assert q.grid.winfo_width()>=350
            scores=[float(q.grid.item(i,'values')[2]) for i in q.grid.get_children()]
            assert scores==sorted(scores,reverse=True)
            with TemporaryDirectory() as folder:
                path=Path(folder)/'result.json'
                with patch('queue_window.filedialog.asksaveasfilename',return_value=str(path)):
                    q.export()
                data=json.loads(path.read_text(encoding='utf8'))
                assert len(data)==3 and all(r['doc']==Path(r['doc']).name for r in data)
                assert all(set(r)=={'doc','features','effects','regions','prediction','needs_manual'} for r in data)
                q.limit.set('1')
                q.method.set('解析器分歧')
                root.update()
                assert '入选 1/3' in q.summary.get()
                assert q.grid.heading('score','text')=='分歧'
                with patch('queue_window.filedialog.asksaveasfilename',return_value=str(path)):
                    q.export()
                bounded=json.loads(path.read_text(encoding='utf8'))
                assert [r['selected'] for r in bounded]==[True,False,False]
                assert all(r['pages']==r['page_limit']==1 and r['remaining']==0 for r in bounded)
                assert all(r['method']=='cross' and r['score']==r['features']['cross'] for r in bounded)
                q.method.set('预算优化')
                root.update()
                assert '入选 1/3' in q.summary.get() and '文档总分最大' in q.summary.get()
                with patch('queue_window.filedialog.asksaveasfilename',return_value=str(path)):
                    q.export()
                planned=json.loads(path.read_text(encoding='utf8'))
                assert all(r['method']=='optimal' for r in planned)
                assert sum(r['selected'] for r in planned)==1
                assert planned[0]['selected'] and planned[0]['score']==max(r['prediction'] for r in planned)
                q.method.set('解析器分歧')
                q.limit.set('-1')
                with patch('queue_window.filedialog.asksaveasfilename',side_effect=AssertionError):
                    q.export()
                assert '整数' in q.summary.get()
                q.limit.set('2')
                assert '入选 2/3' in q.summary.get()
                q.grid.selection_set('2')
                root.update()
                assert q.current.name=='35.pdf'
                q.undo()
                assert q.current not in q.results
                assert all(q.grid.item(item,'values')[-1]=='待定' for item in q.grid.get_children())
                with patch('queue_window.filedialog.asksaveasfilename',side_effect=AssertionError):
                    q.export()
                x,y,z,w,h=q.bounds
                q.press(SimpleNamespace(x=x+300*z,y=y+200*z))
                q.release(SimpleNamespace(x=x+30*z,y=y+40*z))
                assert len(q.boxes[q.current])==1
                q.compute()
                assert len(q.results)==3
                while q.files:
                    q.remove()
                root.update()
                assert q.current is None
                assert '全部文档' in q.summary.get()
                local=Path(folder)/'two.pdf'
                with fitz.open() as doc:
                    doc.new_page()
                    doc.new_page().set_rotation(90)
                    doc.save(local)
                q.add([local])
                q.turn(1)
                root.update()
                assert q.pages[q.current]==2 and q.bounds[3]>q.bounds[4]
                q.boxes[local]=[(1,(5,5,60,60)),(1,(80,80,160,160)),(2,(1,1,100,100))]
                q.compute()
                assert q.plan()[local]['pages']==2 and q.plan()[local]['selected']
                q.limit.set('1')
                assert not q.plan()[local]['selected']
                q.turn(-1)
                assert q.pages[q.current]==1
        print('Tk: example, sort, page cap, method, export, switch, undo, reverse drag, rescore, removal, rotation and paging OK')
    finally:
        root.destroy()


if __name__=='__main__':
    run()
