"""Checks use invented examples. No annotated study documents are needed."""
import json
from pathlib import Path
import unittest

import numpy as np

import loss_ranker as lr
from score_queue import rank

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


class RankingTests(unittest.TestCase):
    def setUp(self):
        self.docs = load("examples/training.json")
        self.inputs = load("examples/inputs.json")
        self.model = load("queue_weights.json")

    def test_frozen_queue(self):
        self.assertTrue(all(set(r) == {"doc", "pages", "features"} for r in self.inputs))
        expected = ["demo-long", "demo-short-a", "demo-short-b"]
        scores = rank(self.model, self.inputs[::-1])
        self.assertEqual([s["doc"] for s in scores], expected)
        self.assertAlmostEqual(scores[0]["prediction"], 0.42140934911101996)

    def test_tiebreak_and_clipping(self):
        a = self.inputs[0]
        b = dict(a, doc="another")
        for start, prediction in ((5, 1.), (-5, 0.)):
            result = rank(dict(self.model, intercept=start), [a, b])
            self.assertEqual([r["doc"] for r in result], ["another", a["doc"]])
            self.assertEqual([r["prediction"] for r in result], [prediction] * 2)

    def test_invalid_input(self):
        row = self.inputs[0]
        for val in (-1, True, 1.1, float("nan")):
            with self.assertRaises(ValueError):
                rank(self.model, [dict(row, features=dict(row["features"], cross=val))])
        for rows in ([row, row], [dict(row, features={})], [dict(row, doc=" ")]):
            with self.assertRaises(ValueError):
                rank(self.model, rows)
        for model in (dict(self.model, weights={}), dict(self.model, intercept=float("inf"))):
            with self.assertRaises(ValueError):
                rank(model, self.inputs)

    def test_fit_and_export(self):
        demo = lr.demo()
        self.assertIs(demo["synthetic"], True)
        self.assertEqual(demo["training_documents"], len(self.docs))
        model = demo["model"]
        errors = model["validation"]
        self.assertEqual([r["penalty"] for r in errors], list(lr.PENALTIES))
        self.assertEqual(model["penalty"], min(errors, key=lambda r: (r["mae"], -r["penalty"]))["penalty"])
        scored = {r["doc"]: r["prediction"] for r in demo["queue"]}
        matrix = np.array([[r["features"][key] for key in lr.FIELDS] for r in self.inputs])
        actual = [scored[d["doc"]] for d in self.inputs]
        np.testing.assert_allclose(actual, lr.predict(model, matrix), atol=1e-12)

    def test_holdout_labels_not_used(self):
        training, held = self.docs[:-1], self.docs[-1:]
        model, scores = lr.rank(training, held)
        del held[0]["rows"][0]["loss"]
        fresh, result = lr.rank(training, held)
        self.assertEqual(fresh, model)
        np.testing.assert_array_equal(result, scores)
        with self.assertRaises(ValueError):
            lr.rank(training, [training[0]])

    def test_invalid_training_and_regions(self):
        with self.assertRaises(ValueError):
            lr.train(self.docs[:2])
        self.docs[0]["rows"][0]["loss"] = -0.01
        with self.assertRaises(ValueError):
            lr.train(self.docs)
        self.docs[0]["rows"][0]["missing"] = [0, 0, 0]
        with self.assertRaises(ValueError):
            lr.features(self.docs[0])

    def test_fractional_ties(self):
        np.testing.assert_equal(lr.choose([1, .5, .5], 2), [1, .5, .5])
        self.assertIsNone(lr.share(np.ones(2), np.zeros(2)))
