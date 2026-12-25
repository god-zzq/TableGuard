# How much does a selection error change the review queue?

TableGuard · exploratory sensitivity analysis · AI-assisted · unpublished

On the same 27 EU documents as the ranking study, every systematic change displaced one or two of the first seven PDFs. Even a four-point translation could move a file across the cutoff. The direction of the effect varied. These 12 deterministic stress tests do not estimate how often a person draws an inaccurate box.

For each of 76 annotated regions, translate the whole selection or move all four edges inward or outward by the stated number of PDF points (72 per inch). Apply the same change throughout a run, then apply the desktop tool's three-point padding. No selection hit a page boundary. Re-extract text and recompute both the features and the observed loss for every condition. Keep the trained US model and original reference cells fixed. The original predictions and document losses match the saved experiment within 1e-10. No score tie crossed the cutoff.

Each document contributes its mean regional loss (one minus multiset F1 for nonempty cell values). Mean loss averages all 27 documents. Captured divides loss in the selected seven by total loss in that condition. Outside queue sums the other 20 losses and divides by 27 to preserve the original scale. The final column compares capture against keeping the original seven under the same changed extraction, in percentage points.

| Box change (pt) | Replaced | Mean loss | Captured | Outside queue | Change vs frozen queue (pp) |
|---|---:|---:|---:|---:|---:|
| original-0 | 0 | 21.43% | 35.73% | 13.77% | +0.00 |
| expand-4 | 2 | 21.58% | 42.76% | 12.35% | +7.26 |
| expand-8 | 1 | 22.17% | 35.39% | 14.33% | +0.11 |
| shrink-4 | 1 | 21.30% | 33.97% | 14.07% | -1.97 |
| shrink-8 | 2 | 33.77% | 41.96% | 19.60% | +7.67 |
| left-4 | 1 | 21.49% | 35.74% | 13.81% | +0.11 |
| left-8 | 1 | 26.37% | 45.57% | 14.36% | +7.73 |
| right-4 | 1 | 21.43% | 35.84% | 13.75% | +0.11 |
| right-8 | 1 | 24.52% | 40.93% | 14.48% | +6.09 |
| up-4 | 1 | 20.69% | 45.15% | 11.35% | +8.14 |
| up-8 | 1 | 26.29% | 32.81% | 17.66% | -0.08 |
| down-4 | 2 | 21.67% | 37.97% | 13.44% | +2.62 |
| down-8 | 2 | 20.82% | 34.47% | 13.64% | -2.58 |

## Why both measures matter

With eight points removed on each side, eu-011 and eu-020 replaced eu-016 and eu-017. Re-ranking captured 7.67 percentage points more of the changed loss than keeping the original list. Yet the loss outside the queue grew from 13.77% at the original coordinates to 19.60% after shrinking. A larger captured fraction can coexist with more unreviewed loss. No reviewer corrected these documents in this experiment.

The original queue retained eu-007, eu-013 and eu-025 in all conditions. The sample is small and the shifts are perfectly correlated within each run. Irregular edge errors, missed tables, scans, reading time and correction accuracy remain untested. Keep the complete first and last rows and outer columns visible before scoring.

## Reproduction

From the extracted TableGuard source bundle run python -S box_report.py to regenerate the table using only standard Python and the exported numeric records. The bundle excludes third-party PDFs. See ranking.md for the source and study design. For a full reparse in the research repository with the verified EU cache and out/ridge.json, run python box_sensitivity.py then python -S box_report.py.
