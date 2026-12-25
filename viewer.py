import tkinter as tk
from tkinter import filedialog,messagebox,ttk
from pathlib import Path
from tables_lab import compare,export
import json
def launch():
    root=tk.Tk()
    root.title('TableGuard  /  本地 PDF 审查')
    root.geometry('960x600')
    result={}
    bar=ttk.Frame(root,padding=14)
    bar.pack(fill='x')
    info=tk.StringVar(value='选择本机 PDF · 仅处理第一页最大表格 · 不上传文件')
    grid=ttk.Treeview(root,show='headings')
    grid.tag_configure('warn',background='#ffdfae')
    def load(p=None):
        path=p or filedialog.askopenfilename(filetypes=[('PDF','*.pdf')])
        if not path:return
        try:
            data=compare(Path(path).read_bytes())
        except Exception as exc:
            messagebox.showerror('解析失败',str(exc))
            return
        result.clear()
        result.update(data)
        render()
    def render():
        rows=result.get('alternate' if other.get() else 'rows',[])
        grid.delete(*grid.get_children())
        grid['columns']=tuple('c'+str(i) for i in range(max(map(len,rows),default=0)))
        for i,c in enumerate(grid['columns']):
            grid.heading(c,text=str(i+1))
            grid.column(c,width=90,minwidth=45)
        bad={x for x,y in result.get('flags',[])}
        for i,row in enumerate(rows,1):
            grid.insert('','end',values=row,tags=('warn',) if i in bad else ())
        flags=result.get('flags',[])
        info.set(f"一致度 {result.get('agreement')}   ·   差异坐标（行,列） {flags[:6]}   ·   一致也可能出错" if rows else '未识别表格或文件为扫描件')
    def write(kind):
        if not result:return
        path=filedialog.asksaveasfilename(defaultextension='.'+kind,filetypes=[(kind,'*.'+kind)])
        if path:Path(path).write_text(export(result['alternate' if other.get() else 'rows']) if kind=='csv' else json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8-sig' if kind=='csv' else 'utf8')
    def queue_window():
        try:
            from queue_window import launch as show_queue
            show_queue(root)
        except Exception as exc:
            messagebox.showerror('无法打开复核排序',str(exc))
    other=tk.BooleanVar()
    for name,action in [('打开 PDF',load),('批量复核排序',queue_window),('示例',lambda:load(Path(__file__).parent/'out/batch-00/1.pdf')),('导出 CSV',lambda:write('csv')),('导出 JSON',lambda:write('json'))]:
        ttk.Button(bar,text=name,command=action).pack(side='left',padx=4)
    ttk.Checkbutton(bar,text='查看文本策略',variable=other,command=render).pack(side='right')
    ttk.Label(root,textvariable=info,padding=14).pack(fill='x')
    scroll=ttk.Scrollbar(root,orient='horizontal',command=grid.xview)
    scroll.pack(side='bottom',fill='x')
    grid.configure(xscrollcommand=scroll.set)
    grid.pack(fill='both',expand=True)
    root.mainloop()
if __name__=='__main__':launch()
