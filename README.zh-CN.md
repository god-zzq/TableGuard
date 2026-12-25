# TableGuard · 先复核哪些 PDF 表格

[English](README.md) · [交互图表](https://zaki-zzz.github.io/TableGuard/) · [下载 v0.2.1](https://github.com/zaki-zzz/TableGuard/releases/tag/v0.2.1) · [安装与演示](START.md)

一天只够检查两页，应该选一份长文档，还是两份短文档？TableGuard 对比 PyMuPDF 和 pdfplumber 的解析结果，估计每份文档的抽取损失，并按人工复核的页数限制安排顺序。

## 两分钟试排

在源码根目录用 Python 3.9–3.11 运行，无需安装依赖或准备 PDF。

~~~sh
python -S score_queue.py queue_weights.json examples/inputs.json
python -S budget_comparison.py --pages 2
python -S test_budget_choice.py
~~~

三份合成文档共四页。按单份分数排序，排第一的 `demo-long` 用完两页预算。要让预计能检查到的损失总量最大，程序会选 `demo-short-a` 和 `demo-short-b`。试着调整页数看看选择怎样改变。示例没有真实损失标签。[分配算法](allocation.md)

## 重算实测结果

~~~sh
python -S box_report.py
python -S queue_reference.py
~~~

在原标注边界下，选中的队列覆盖了 35.73% 的抽取损失，均匀抽取的期望为 25.93%。枚举的 888,030 个队列里，有 111,864 个达到或超过这一水平。打开本地 `index.html` 可查看交互图。两条命令用仓库内导出的数字重算[边界敏感性](box-study.md)和[队列比较](reference.md)。

![复核队列与边界敏感性](study.png)

## 桌面演示

在带 Tk 的 Python 虚拟环境中安装依赖。依赖就绪后可离线运行。

~~~sh
python -m pip install -r requirements-tableguard.txt
python loss_ranker.py --demo
python -m unittest discover -v
python viewer.py
~~~

选择“批量复核排序”再点“示例”，查看自动生成的三份 PDF。建议使用来源可信的文本型文档，空结果须人工复核。拟合示例使用六份合成训练文档，保留原有权重。仓库提供数值导出，原始标注语料未随包分发。[输入格式与评分方法](ranking.md)

开发使用 AI 辅助。研究结果尚未发表。代码采用 [AGPL-3.0-only](LICENSE)。
