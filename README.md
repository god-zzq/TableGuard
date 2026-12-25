# TableGuard

Which PDF tables should a reviewer inspect first? Compare two parsers locally, mark regions and rank documents by estimated extraction loss.

```mermaid
flowchart LR
    Regions --> Parsers[PyMuPDF and pdfplumber] --> Features --> Queue
```

**[Explore the study](https://zaki-zzz.github.io/TableGuard/)** · [Download v0.2.0](https://github.com/zaki-zzz/TableGuard/releases/tag/v0.2.0)

At the original boundaries, the selected documents capture 35.73% of loss versus a uniform expectation of 25.93%. In 111,864 of 888,030 possible queues the loss captured is at least as high. [Exact comparison](reference.md).

![Study overview](study.png)

## Run from the repository root

```sh
python -m pip install -r requirements-tableguard.txt
python -S box_report.py
python viewer.py
python -m unittest discover -v
python -S queue_reference.py
# Open index.html for the offline interactive chart.
```

[中文安装与演示](START.md) · [Selection sensitivity](box-study.md) · [Ranking](ranking.md)

Use Python 3.9–3.11 with Tk. Try the three synthetic examples before using trusted, text-based documents. An empty extraction needs manual review. The score is a prioritization aid, not a probability of correctness. Only exported metrics and synthetic examples are included. Training scripts need external research data. Code under AGPL-3.0-only.

AI-assisted development. Research results are exploratory and unpublished.

[Exact comparison with all seven-document queues](reference.md)
