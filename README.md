# TableGuard

[简体中文](README.zh-CN.md)

Which PDF tables should a reviewer inspect first? Compare two parsers locally, mark regions and rank documents by estimated extraction loss.

```mermaid
flowchart LR
    Regions --> Parsers[PyMuPDF and pdfplumber] --> Features --> Queue
```

**[Explore the study](https://zaki-zzz.github.io/TableGuard/)** · [Download v0.2.1](https://github.com/zaki-zzz/TableGuard/releases/tag/v0.2.1) · [中文安装与演示](START.md)

## Try the queue offline

Extract the source and open a terminal in the repository root. These commands use only Python 3.9–3.11 and the standard library. They need no downloads, PDF files, training records or display.

```sh
python -S score_queue.py queue_weights.json examples/inputs.json
python -S budget_comparison.py --pages 2
python -S test_budget_choice.py
```

Three invented documents have a combined cost of four marked pages. The shipped model ranks `demo-long` first. At a two-page cap, taking that file fills the budget. Maximizing predicted total chooses `demo-short-a` and `demo-short-b` together. Try a different cap. The inputs contain no reference losses, so this example shows the selection rule only. [Allocation details](allocation.md).

## Replay the exported analysis offline

```sh
python -S box_report.py
python -S queue_reference.py
```

These commands recompute the [sensitivity table](box-study.md) and [exact queue comparison](reference.md) from the included numeric export. Open `index.html` locally for the interactive chart. At the original boundaries the chosen queue captures 35.73% of loss versus a uniform expectation of 25.93%. Of 888,030 queues, 111,864 capture at least as much.

![Study overview](study.png)

## Run the desktop app and synthetic fit

Use Python 3.9–3.11 with Tk and a fresh virtual environment. Installing the pinned packages requires internet access or a local wheel cache. Subsequent commands run offline.

```sh
python -m pip install -r requirements-tableguard.txt
python loss_ranker.py --demo
python -m unittest discover -v
python viewer.py
```

In the desktop app, choose 批量复核排序 and then 示例 to try three generated PDFs. These are separate from the JSON examples. Use trusted, text-based documents only. Check empty extractions manually. A score estimates loss and cannot establish correctness.

The fit uses six invented training documents and prints a synthetic model and queue. It leaves the bundled weights and study outputs unchanged. The original annotated corpus, original refit and full page-allocation study are outside this release. See [ranking](ranking.md) for the scope and input schema.

AI-assisted development. Research results are exploratory and unpublished. Code under [AGPL-3.0-only](LICENSE).
