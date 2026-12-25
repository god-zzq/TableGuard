"""Demonstrate page allocation with synthetic inputs and frozen scores."""
import argparse
import json
from math import fsum
from pathlib import Path

from budget_choice import choose
from score_queue import rank

ROOT = Path(__file__).resolve().parent


def compare(model, documents, cap):
    """Compare three whole-document rules on the same predictions."""
    scores = {row["doc"]: row["prediction"] for row in rank(model, documents)}
    cost = {row["doc"]: row["pages"] for row in documents}
    names = sorted(scores, key=lambda s: (s.casefold(), s))
    optimal = choose([(s, cost[s], scores[s]) for s in names], cap)

    def greedy(priority):
        chosen = set()
        remaining = cap
        for name in sorted(names, key=priority, reverse=True):
            if cost[name] <= remaining:
                chosen.add(name)
                remaining -= cost[name]
        return chosen

    def summarize(chosen):
        return {
            "documents": [s for s in names if s in chosen],
            "pages": sum(cost[s] for s in chosen),
            "predicted_sum": fsum(scores[s] for s in chosen),
        }

    return {
        "cap": cap,
        "highest_first": summarize(greedy(scores.get)),
        "per_page": summarize(greedy(lambda s: scores[s] / cost[s])),
        "optimal": summarize(optimal),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pages", type=int, default=2)
    args = parser.parse_args()
    if args.pages < 0:
        parser.error("--pages must be nonnegative")
    model = json.loads((ROOT / "queue_weights.json").read_text(encoding="utf8"))
    docs = json.loads((ROOT / "examples/inputs.json").read_text(encoding="utf8"))
    print(json.dumps({"synthetic": True, **compare(model, docs, args.pages)}, indent=2))
