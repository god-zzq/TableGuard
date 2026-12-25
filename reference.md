# Where does the learned queue rank?

Exploratory supplement to [the ranking study](ranking.md). AI-assisted, unpublished.

With seven reviews available among 27 documents, there are 888,030 equally sized queues. We evaluated the sum of document losses in each queue, counting ties with the learned queue as at least as good. This is a finite, descriptive comparison on fixed outcomes. Rerun with `python -S queue_reference.py`. The program converts decimal losses to a shared integer scale before comparing sums.

| Original regions | Share of total loss |
|---|---:|
| Uniform random queue, expectation | 25.93% |
| Learned queue | 35.73% |
| Best possible queue with hindsight | 63.49% |

111,864 queues (12.60%) did at least as well as the learned queue. Under an eight-point inward shift the corresponding count fell to 2,863. The shift changes both the ranking and the losses. This comparison does not recommend cropping tables more tightly. See [selection sensitivity](box-study.md) for absolute loss outside the queue.

The 13 conditions reuse the same documents. The tail fractions describe attainable alternatives, without a claim of randomized assignment or out-of-sample significance. The simple disagreement rule remains an important baseline. [All conditions](queue-reference.json).
