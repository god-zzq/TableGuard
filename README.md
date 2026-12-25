# TableGuard

Which PDF tables should a reviewer inspect first? Compare two parsers locally, mark regions and rank documents by estimated extraction loss.

```mermaid
flowchart LR
    Regions --> Parsers[PyMuPDF and pdfplumber] --> Features --> Queue
```

## Run from the repository root

```sh
python -m pip install -r requirements-tableguard.txt
python -S box_report.py
python viewer.py
python -m unittest discover -v
```

[中文安装与演示](START.md) · [Selection sensitivity](box-study.md) · [Ranking](ranking.md)

Use Python 3.9–3.11 with Tk. Try the three synthetic examples before using trusted, text-based documents. An empty extraction needs manual review. The score is a prioritization aid, not a probability of correctness. Only exported metrics and synthetic examples are included. Training scripts need external research data. Code under AGPL-3.0-only.

AI-assisted development. Research results are exploratory and unpublished.

[Exact comparison with all seven-document queues](reference.md)
