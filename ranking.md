# Does a learned ranking beat a disagreement rule?

**TableGuard | Exploratory study | AI-assisted, unpublished**

A reviewer can open seven of 27 documents. A trained model and a disagreement rule choose six of the same files. The model replaces eu-019 with eu-010. The observed content loss of the incoming document is 0.1304, slightly below the 0.1368 of the outgoing document. That small exchange reduces the share of loss in the queue by 0.11 percentage points.

## What the model sees

This experiment uses the numerical records of 67 ICDAR 2013 PDFs from the [Tabula mirror](https://github.com/tabulapdf/tabula-java/tree/2cdf3b4fd3f7e921dca8cc6814cdd9316be40f0f/src/test/resources/technology/tabula/icdar2013-dataset). The region locations are supplied. Both groups had already been analyzed before this extension. This is a retrospective transfer experiment. Neither the choice of features nor the evaluation design was blinded to the earlier work.

[Camelot's quickstart](https://github.com/camelot-dev/camelot/blob/master/docs/user/quickstart.rst) already describes quality-based filtering. Here the question is whether a small fitted model adds value over existing review rules for a fixed queue. No performance comparison with Camelot was made.

Each input row represents one PDF. Average the following five values over its known regions.

| Field | Regional value |
|---|---|
| cross | One minus multiset F1 between PyMuPDF text and pdfplumber text |
| within | One minus multiset F1 between PyMuPDF text and PyMuPDF lines |
| primary_missing | One if PyMuPDF text returned no nonempty values, otherwise zero |
| second_missing | The corresponding indicator for pdfplumber text |
| lines_missing | The corresponding indicator for PyMuPDF lines |

Missing output on either side gives maximum disagreement. Predictions use no reference cell values. The target is the document mean of one minus PyMuPDF text F1 against the reference multiset of nonempty values. All documents have equal weight.

## Training and evaluation

On 40 US PDFs, the script fits a ridge regression minimizing the sum of squared residuals plus a penalty on the squared coefficients. Within each leave-one-document-out fold, it centers and scales features using the training fold only. Constant columns have scale one. Predictions are clipped to [0,1]. The intercept is unpenalized. Trials use penalties 0.01, 0.1, 1, 10, 100 and 1000. The lowest mean absolute error selected 100, narrowly ahead of 10. The final fit uses all 40 US documents. No EU labels enter fitting, standardization or penalty selection.

The 27 EU documents have mean absolute prediction error 0.1839 under ridge and 0.1999 under the constant US training mean. The prediction is a loss estimate, not a probability of a faulty page. Choosing a model by absolute error need not optimize which files appear in a short queue.

| Slots | Random expectation | Ridge | Cross-parser | Within-library |
|---|---:|---:|---:|---:|
| 3 | 11.11% | 26.69% | 26.69% | 7.54% |
| 7 | 25.93% | 35.73% | 35.84% | 26.65% |
| 14 | 51.85% | 69.07% | 56.73% | 72.52% |

Values are the share of total content loss concentrated in the selected files. Ties at the cutoff receive equal expected inclusion weights. The learned ranking never exceeds both simple rules at these budgets. Under the separate fixed-column criterion the same seven-file ridge queue captures 25.53% of total loss, compared with 25.60% for cross-parser disagreement and 30.61% for within-library disagreement.

## Stability and limits

With the selected penalty held fixed, removing each US training document in turn changes the seven-slot queue in three of 40 refits. Each changed queue reallocates one slot. This sensitivity check does not cover penalty selection uncertainty. The second parser never returned empty content on the US set, so the model learned a zero coefficient for that indicator even though four EU regions had this failure. Known locations, related document templates and small samples all restrict transfer claims.

The next useful evaluation would freeze the exported coefficients and measure review time and corrections on a new source. No change to the desktop tool's default behavior follows from this experiment.

## Offline reproduction

From the repository root, score three invented documents with the same exported model used by the desktop app. Only the standard library is required.

~~~
python -S score_queue.py queue_weights.json examples/inputs.json
~~~

Each input has a unique string ID in `doc` and the five fractions above in `features`. The additional `pages` field feeds the [budget example](allocation.md). The scorer clips predictions to [0,1] and displays ties by ID. These examples contain no labels or extracted document text.

With the packages in `requirements-tableguard.txt` installed, exercise ridge fitting and leave-one-document-out selection on six hand-written synthetic documents.

~~~
python -m unittest test_ranker -q
python loss_ranker.py --demo
~~~

The default invocation also runs this demo. Each `examples/training.json` record has a document ID and a list of regions. A region supplies `cross`, `within`, the three Boolean `missing` flags in the order above, and an invented `loss` target. The script scores the separate unlabeled inputs with the newly fitted demo model. It prints JSON marked `synthetic` and leaves the shipped coefficients unchanged.

The original training and fixed-column records are not distributed. The explicitly selected `--research` mode needs separate `out/triage.json` and `out/fixed-columns.json` and writes `out/ridge.json`. The reported fitted model, validation errors and fixed-column study cannot be rebuilt from this release alone. The [exact queue comparison](reference.md) uses only exported predictions and losses.
