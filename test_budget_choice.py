"""Independent exact checks for page allocation. Standard library only."""
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
from random import Random
import unittest

from budget_choice import choose
from budget_comparison import compare

ROOT = Path(__file__).resolve().parent


def subsets(items):
    """Enumerate all subsets using exact rational sums as an oracle."""
    for bits in product((0, 1), repeat=len(items)):
        selected = [item for item, bit in zip(items, bits) if bit]
        total = sum(Fraction(score) for _, _, score in selected)
        cost = sum(pages for _, pages, _ in selected)
        key = total, len(selected), -cost, bits
        yield key, {name for name, _, _ in selected}


class BudgetChoiceTests(unittest.TestCase):
    def test_against_exact_subsets(self):
        rng = Random(715)
        for trial in range(24):
            items = [
                (i, rng.randint(1, 5), rng.choice([0, .1, .2, .3, .5, .5, 1]))
                for i in range(7)
            ]
            oracle = list(subsets(items))
            for cap in range(21):
                with self.subTest(trial=trial, cap=cap):
                    _, expected = max(row for row in oracle if -row[0][2] <= cap)
                    self.assertEqual(choose(items, cap), expected)

    def test_ties_and_unlimited(self):
        items = [("a", 3, .5), ("b", 2, .5), ("c", 2, .5)]
        self.assertEqual(choose(items, None), {"a", "b", "c"})
        self.assertEqual(choose(items, 3), {"b"})
        self.assertEqual(choose([], 2), set())
        items = [("large", 2, 1), ("a", 1, .5), ("b", 1, .5)]
        self.assertEqual(choose(items, 2), {"a", "b"})

    def test_reject_invalid_inputs(self):
        for bad in (-1, True, 2.5):
            with self.assertRaises(ValueError):
                choose([], bad)
        for bad in (("a", 0, 1), ("a", False, 1), ("a", 1, -1), ("a", 1, float("nan"))):
            with self.assertRaises(ValueError):
                choose([bad], 1)
        with self.assertRaises(ValueError):
            choose([("a", 1, .2), ("a", 2, .5)], 1)

    def test_synthetic_comparison(self):
        model = json.loads((ROOT / "queue_weights.json").read_text())
        docs = json.loads((ROOT / "examples/inputs.json").read_text())
        result = compare(model, docs, 2)
        self.assertEqual(result["highest_first"]["documents"], ["demo-long"])
        self.assertEqual(result["optimal"]["documents"], ["demo-short-a", "demo-short-b"])
        for cap in range(5):
            result = compare(model, docs, cap)
            for method in ("highest_first", "per_page", "optimal"):
                self.assertLessEqual(result[method]["pages"], cap)
                self.assertLessEqual(result[method]["predicted_sum"], result["optimal"]["predicted_sum"])


if __name__ == "__main__":
    unittest.main()
