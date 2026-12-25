"""Local multi-document review queue with user-supplied table regions."""
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pdf_queue import evaluate_file, MODEL, review_plan
from tables_lab import fitz

NAMES={'cross':'两种解析器分歧','within':'线框与文本分歧','primary_missing':'主解析器缺失',
       'second_missing':'第二解析器缺失','lines_missing':'线框策略缺失'}


class Queue:
    def __init__(self,root):
        self.root=root
        root.title('TableGuard  /  文档复核排序')
        root.geometry('1120x780')
        root.minsize(950,620)
        self.files=[]
        self.boxes={}
        self.pages={}
        self.results={}
        self.current=None
        self.start=None
        bar=ttk.Frame(root,padding=10)
        bar.pack(fill='x')
        for title,action in [('添加 PDF',self.add),('示例',self.demo),('上一页',lambda:self.turn(-1)),
                             ('下一页',lambda:self.turn(1)),('撤销本页选框',self.undo),
                             ('移除文档',self.remove),('计算排序',self.compute),('导出 JSON',self.export)]:
            ttk.Button(bar,text=title,command=action).pack(side='left',padx=3)
        self.note=tk.StringVar(value='框选时请保留完整首末行和左右边列。每份文档至少选一处，可跨页。')
        ttk.Label(root,textvariable=self.note,padding=(14,4)).pack(fill='x')
        right=ttk.Frame(root,padding=12,width=410)
        right.pack(side='right',fill='y')
        right.pack_propagate(False)
        ttk.Label(right,text='复核顺序',font=('Microsoft YaHei UI',15,'bold')).pack(anchor='w')
        self.limit=tk.StringVar(root,value='')
        self.method=tk.StringVar(root,value='模型损失')
        self.summary=tk.StringVar(root)
        controls=ttk.Frame(right)
        controls.pack(fill='x',pady=5)
        ttk.Combobox(controls,textvariable=self.method,values=('模型损失','解析器分歧','预算优化'),
                     state='readonly',width=11).pack(side='left')
        ttk.Label(controls,text='  页数上限').pack(side='left')
        ttk.Entry(controls,textvariable=self.limit,width=6).pack(side='left',padx=4)
        ttk.Label(controls,text='留空不限').pack(side='left')
        ttk.Label(right,textvariable=self.summary,wraplength=374).pack(anchor='w')
        self.grid=ttk.Treeview(right,columns=('file','count','score','flag','pick'),show='headings',height=7)
        for key,title,width in [('file','文档',143),('count','页数',41),('score','损失',70),('flag','缺失',45),('pick','复核',64)]:
            self.grid.heading(key,text=title)
            self.grid.column(key,width=width,anchor='w' if key=='file' else 'center')
        self.grid.tag_configure('picked',background='#d9ede6')
        self.grid.pack(fill='x')
        self.grid.bind('<<TreeviewSelect>>',self.select)
        self.details=tk.StringVar(value='尚未计算')
        ttk.Label(right,textvariable=self.details,wraplength=375,justify='left',padding=(0,10)).pack(anchor='w')
        ttk.Separator(right).pack(fill='x')
        ttk.Label(right,text='同页多个框只算一页。预算优化追求入选文档预测损失总和最大，不保证逐页覆盖率。分数不是错误概率，缺失时请人工检查。\n\n只处理本地文件。导出含文件名、评分、特征及贡献值，不含页面文字或文件路径。',
                  wraplength=365,foreground='#47665e',justify='left').pack(anchor='w',pady=8)
        self.canvas=tk.Canvas(root,bg='#dce6e1',highlightthickness=0,cursor='crosshair')
        self.canvas.pack(fill='both',expand=True,padx=12,pady=10)
        self.canvas.bind('<Configure>',lambda e:self.draw())
        self.canvas.bind('<ButtonPress-1>',self.press)
        self.canvas.bind('<B1-Motion>',self.drag)
        self.canvas.bind('<ButtonRelease-1>',self.release)
        self.limit.trace_add('write',self.replan)
        self.method.trace_add('write',self.replan)
        self.replan()

    def add(self,paths=None):
        paths=paths or filedialog.askopenfilenames(parent=self.root,filetypes=[('PDF','*.pdf')])
        for item in paths:
            p=Path(item).resolve()
            if p in self.files:
                continue
            if any(p.name.casefold()==f.name.casefold() for f in self.files):
                messagebox.showerror('文件重名','不同文件夹中的同名 PDF 需分别处理。',parent=self.root)
                continue
            try:
                with fitz.open(p) as doc:
                    if not doc.is_pdf or doc.needs_pass or len(doc)==0:
                        raise ValueError('需要未加密的 PDF')
            except Exception as exc:
                messagebox.showerror('无法读取',str(exc),parent=self.root)
                continue
            self.files.append(p)
            self.boxes[p]=[]
            self.pages[p]=1
            if self.current is None:
                self.current=p
        self.refresh()

    def demo(self):
        base=Path(__file__).resolve().parent/'out/batch-00'
        self.add([base/f'{i}.pdf' for i in (0,1,35)])
        from tables_lab import sample
        for p in self.files:
            if p.parent==base and p.stem in ('0','1','35'):
                _,truth,_=sample(int(p.stem))
                self.boxes[p]=[(1,(45,60,45+95*len(truth[0]),60+29*len(truth)))]
                self.results.pop(p,None)
        self.compute()

    def select(self,event):
        ids=self.grid.selection()
        if ids:
            selected=self.files[int(ids[0])]
            if selected!=self.current:
                self.current=selected
                self.draw()

    def plan(self):
        return review_plan(self.results,self.boxes,self.limit.get(),
                           {'解析器分歧':'cross','预算优化':'optimal','模型损失':'prediction'}[self.method.get()])

    def replan(self,*_):
        self.grid.delete(*self.grid.get_children())
        self.grid.heading('score',text='分歧' if self.method.get()=='解析器分歧' else '损失')
        try:
            rows=self.plan()
            self.summary.set('全部文档计分后分配页数，同分按文件名排序。')
        except ValueError as exc:
            self.summary.set(str(exc))
            rows={}
        ready=bool(rows) and len(rows)==len(self.files)
        if ready:
            picked=[v for v in rows.values() if v['selected']]
            used=sum(v['pages'] for v in picked)
            cap=self.limit.get().strip() or '不限'
            extra=' · 文档总分最大' if self.method.get()=='预算优化' else ''
            self.summary.set(f'入选 {len(picked)}/{len(rows)} 份 · 已用 {used} 页 · 上限 {cap}{extra}')
        for p in list(rows)+[p for p in self.files if p not in rows]:
            r=rows.get(p)
            pages=len({n for n,_ in self.boxes[p]})
            choice=('入选' if r['selected'] else '跳过') if ready else '待定'
            self.grid.insert('','end',iid=str(self.files.index(p)),values=(
                p.name,pages,f"{r['score']:.4f}" if r else '待算',
                ('是' if r['needs_manual'] else '否') if r else '-',
                choice),tags=('picked',) if choice=='入选' else ())
        if self.current:
            index=str(self.files.index(self.current))
            self.grid.selection_set(index)
            self.grid.see(index)

    def refresh(self):
        self.replan()
        self.draw()

    def draw(self):
        self.canvas.delete('all')
        self.start=None
        self.bounds=None
        p=self.current
        self.details.set('拖动框选表格，点击计算排序。')
        if p is None:
            self.note.set('请选择 PDF 或打开示例。')
            return
        n=self.pages[p]
        try:
            with fitz.open(p) as doc:
                page=doc[n-1]
                w,h=page.rect.width,page.rect.height
                zoom=min((self.canvas.winfo_width()-12)/w,(self.canvas.winfo_height()-12)/h,2)
                if zoom<=0:
                    return
                pix=page.get_pixmap(matrix=fitz.Matrix(zoom,zoom),alpha=False,colorspace=fitz.csRGB)
                self.image=tk.PhotoImage(master=self.root,data=pix.tobytes('ppm'),format='PPM')
                self.note.set(f'{p.name}   /   第 {n} 页，共 {len(doc)} 页   /   {len(self.boxes[p])} 个选框')
        except Exception as e:
            self.note.set('预览失败 · '+str(e))
            return
        left=(self.canvas.winfo_width()-pix.width)//2
        self.canvas.create_image(left,6,anchor='nw',image=self.image)
        self.bounds=(left,6,zoom,w,h)
        for number,(x,y,u,v) in self.boxes[p]:
            if number==n:
                self.canvas.create_rectangle(left+zoom*x,6+zoom*y,left+zoom*u,6+zoom*v,outline='#008068',width=2)
        if p in self.results:
            r=self.results[p]
            lines=[f"模型基础分  {MODEL['intercept']:.4f}     特征比例  /  分数变化"]
            for key,name in NAMES.items():
                lines.append(f"{name}    {r['features'][key]:.1%}   /   {r['effects'][key]:+.4f}")
            lines.append('各项相加后限制在 0 到 1 之间。')
            self.details.set('\n'.join(lines))

    def turn(self,step):
        if self.current:
            p=self.current
            try:
                with fitz.open(p) as doc:
                    self.pages[p]=max(1,min(len(doc),self.pages[p]+step))
                self.draw()
            except Exception as e:
                self.note.set(str(e))

    def press(self,e):
        if self.bounds:
            x,y,z,w,h=self.bounds
            if x<=e.x<=x+w*z and y<=e.y<=y+h*z:
                self.start=(e.x,e.y)

    def drag(self,e):
        if self.start:
            self.canvas.delete('drag')
            self.canvas.create_rectangle(*self.start,e.x,e.y,outline='#b64d23',width=2,tags='drag')

    def release(self,e):
        if self.start:
            x,y,z,w,h=self.bounds
            a,b=self.start
            x0,x1=sorted(max(0,min(w,(u-x)/z)) for u in (a,e.x))
            y0,y1=sorted(max(0,min(h,(v-y)/z)) for v in (b,e.y))
            p=self.current
            item=(self.pages[p],(x0,y0,x1,y1))
            if x1-x0>5 and y1-y0>5 and item not in self.boxes[p]:
                self.boxes[p].append(item)
                self.results.pop(p,None)
            self.refresh()

    def undo(self):
        p=self.current
        if p:
            for i in reversed(range(len(self.boxes[p]))):
                if self.boxes[p][i][0]==self.pages[p]:
                    self.boxes[p].pop(i)
                    self.results.pop(p,None)
                    self.refresh()
                    break

    def remove(self):
        p=self.current
        if p:
            self.files.remove(p)
            self.results.pop(p,None)
            del self.boxes[p],self.pages[p]
            self.current=next(iter(self.files),None)
            self.refresh()

    def compute(self):
        self.results.clear()
        errors=[]
        for i,p in enumerate(self.files,1):
            self.note.set(f'正在处理 {i}/{len(self.files)}   {p.name}')
            self.root.update_idletasks()
            try:
                self.results[p]=evaluate_file(p,self.boxes[p])
            except Exception as e:
                errors.append(p.name+' · '+str(e))
        self.refresh()
        if errors:
            messagebox.showwarning('未计分文档','\n'.join(errors),parent=self.root)

    def export(self):
        if not self.results or len(self.results)!=len(self.files):
            self.note.set('请先为每个文档框选表格并完成计算。')
            return
        try:
            rows=self.plan()
        except ValueError as exc:
            self.note.set(str(exc))
            return
        payload=(list(self.results[p] for p in rows) if not self.limit.get().strip()
                 and self.method.get()=='模型损失' else list(rows.values()))
        path=filedialog.asksaveasfilename(parent=self.root,defaultextension='.json',filetypes=[('JSON','*.json')])
        if path:
            try:
                if Path(path).suffix.lower()!='.json':
                    raise ValueError('请使用 JSON 文件名')
                Path(path).write_text(json.dumps(payload,
                                      ensure_ascii=False,indent=2),encoding='utf8')
            except Exception as e:
                messagebox.showerror('保存失败',str(e),parent=self.root)


def launch(parent):
    window=tk.Toplevel(parent)
    return Queue(window)
