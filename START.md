# TableGuard | 本地表格复核

## 不安装依赖，离线试用

解压源码后在项目根目录运行。以下示例仅使用 Python 标准库。

~~~powershell
python -S score_queue.py queue_weights.json examples/inputs.json
python -S budget_comparison.py --pages 2
python -S test_budget_choice.py
~~~

三份虚构文档中，排名第一的长文档占两页。预算为两页时，优化器会选择两份各占一页的短文档。输入没有真实损失标签，只用于展示选择规则。

安装下方依赖后，可用 `.\.venv\Scripts\python.exe loss_ranker.py --demo` 对六份手写合成记录拟合模型。原始训练和逐页标注数据未随项目发布。离线复算已导出的数值统计请参阅 [README](README.md)。

## Windows 源码包

需要带 Tk 的 Python，已用 64 位 Python 3.9.12 验证。解压到新文件夹，在该目录打开 PowerShell。首次安装依赖需要联网。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-tableguard.txt
.\TableGuard.cmd --check
.\TableGuard.cmd
```

以后可双击 TableGuard.cmd。首页“示例”仅比较第一页最大表格。进入“批量复核排序”后点击“示例”，查看三份合成 PDF 的排序和五项特征贡献。移除示例后添加不同文件名的未加密文本 PDF，逐页拖框选中各表，每张表只选一次，点击“计算排序”。修改选框后重新计算。无解析结果的文件需要人工复核。

评分估计内容损失，无法解释为错误概率。边界会影响排序。没有 OCR。程序在本机处理文件，导出的排序 JSON 含文件名，单表导出可能包含原文。仅使用可信文件。

## English quick tour

Run the commands above from an extracted folder. Choose 批量复核排序 (batch review), then 示例 (examples). Inspect the five feature contributions. For your own text PDFs, remove the examples, choose 添加 PDF, drag a rectangle around each table once and select 计算排序. Export with 导出 JSON. Higher scores indicate higher predicted loss, not a calibrated error probability. Manually check missing outputs. See ranking.md for the study and limitations.

框选对排序的影响见 box-study.md。运行 python -S box_report.py 可离线复算表格。

## 按页安排复核

在批量窗口选择“模型损失”或“解析器分歧”，上限框输入正整数即可即时调整名单。空白表示不限。每份文档只计算框选过的不同页数，同页多个框只计一次。按分数从高到低分配，整份文件超出剩余页数就跳过，继续尝试下一份。请逐份检查“缺失”提示，包括被跳过的文件。改动选框后需重新计算才能导出。

默认模型且不限页数时，导出沿用原有 JSON 格式。其他设置会保留所有文件，增加 method、score、pages、page_limit、selected、remaining 字段。selected 表示是否入选，remaining 表示处理本行后的剩余页数。选用分歧排序时，右侧的贡献明细仍用于解释模型损失。

本工具同分按文件名排序以便复现。研究报告对同分排列取平均。只有选中“解析器分歧”时才对应研究的跨解析器排序。14 页案例来自带标注的欧洲文档，不是三份合成示例的结果。实际人工耗时未测量。

Select 解析器分歧 for cross-parser disagreement or 模型损失 for predicted loss. Enter a positive page cap, or leave it blank for unlimited review. Only distinct marked pages count. The tool skips a whole file if it no longer fits and continues down the list. Ties use filenames. Check missing outputs even when the file was skipped.

兼容性说明。两个解析器读取的页数不同会停止该文档的计分。请检查原始文件能否正常打开，必要时另存为新 PDF。软件不自动改写原始文档。页面裁剪框偏移仅在两个解析器对未旋转页面的坐标系能互相核对时换算。纯图片 PDF 需另行识别内容。

## 预算优化 / Budget allocation

“预算优化”按整份文档选择，在页数上限内使入选文件的预测损失之和最大。总分相同时优先文件更多、使用页数更少的组合，再按文件名顺序决定。入选文件排在前面，导出 method 为 optimal。不限页数时全部入选。此方式可能偏向短文件，不能保证真实错误数量或按页计算的损失覆盖率增加。仍需逐份检查“缺失”标志。

Choose 预算优化 to maximize the sum of predicted document losses within the marked-page cap. Selected files appear first. This can favor short documents and reduce page-level coverage. See allocation.md for the comparison. The default remains 模型损失.
