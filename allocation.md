# Is a higher predicted total a better use of 14 pages?

TableGuard · AI-assisted engineering experiment · retrospective analysis

Suppose a two-page document scores 0.90. Two one-page documents score 0.51 each. Starting with the highest score spends both pages on one document. The two shorter files fit the same budget and score 1.02 in total. The new optional allocation mode solves this selection problem. Whether its choices contain more extraction errors is an empirical question.

## What the tool optimizes

Each file costs the number of distinct marked pages. Its value is a frozen model estimate of mean content loss across that file's marked regions. The calculation sees only identifiers, page counts and estimated values. The reference losses enter the evaluation after selection. Files are indivisible. Missing extraction results remain marked for human review even outside the chosen set.

For each attainable page total, retain the subset with the largest sum of estimated document losses. Process a snapshot of the previous states for each new file so that a file cannot be selected twice. For equal sums prefer more documents, then fewer pages, then inclusion of the first differing filename in sorted order. Integer scaling preserves exact sums of the stored binary scores. A blank limit selects everything. The method implements a standard 0–1 knapsack recurrence.

## Outcomes on the EU sample

The frozen model was fitted on US documents. These 27 European files were inspected before this comparison. Their 76 table regions occupy 55 annotated pages. The budget of 14 marked pages comes from the earlier page-budget analysis. All three rules use the same model predictions. The density comparator ranks by prediction divided by marked pages. Both greedy rules skip oversized documents and continue.

| Rule | Files | Pages | Predicted sum | Document capture | Page capture |
|---|---:|---:|---:|---:|---:|
| Highest prediction first | 7 | 14 | 2.3878 | 35.73% | 45.54% |
| Highest prediction per page first | 14 | 14 | 4.0365 | 43.48% | 19.29% |
| Maximum predicted sum | 14 | 14 | 4.0365 | 43.48% | 19.29% |

The two cost-aware rules selected exactly the same files here. Their gain of 7.75 percentage points in document capture coincided with a drop of 26.25 points in page capture, using rounded display values. Each one-page document carries the same weight as a long document in the first metric. The second adds up losses on each annotated page. Both divide captured loss by the corresponding total over all documents.

## Varying the limit

For each cap from 1 through 55, compare the maximum-sum selection to the indicated alternative. Counts are higher, equal and lower outcomes for the maximum-sum rule, in that order.

| Quantity | Versus highest prediction | Versus prediction per page |
|---|---:|---:|
| Predicted sum | 51 / 4 / 0 | 19 / 36 / 0 |
| Document capture | 30 / 4 / 21 | 13 / 36 / 6 |
| Page capture | 9 / 4 / 42 | 15 / 36 / 4 |

The 55 caps reuse the same files. They are dependent scenarios. The optimizer guarantees a maximum of its predicted objective, and neither measured coverage metric has that guarantee. The application keeps the original ranking as its default. No human review times, completed corrections or cost savings were measured.

## Reproduction

Extract the allocation bundle. Run `python -S test_budget_choice.py` and `python -S budget_comparison.py` with Python 3.9 or later. The first enumerates all subsets of 24 seven-item examples for 21 capacities each. The second reconstructs all choices using frozen scores, verifies each page cap and prints the selected filenames at 14 pages. A separate local integration test replays both desktop modes at all 55 caps using the exported predictions and counts of distinct marked pages. It does not repeat PDF extraction.

For the desktop demonstration select 批量复核排序, then 预算优化. Choose a page cap and compare the selected rows against 模型损失. The included three synthetic examples each have one page. Use files of unequal length to see the effect of document cost.
