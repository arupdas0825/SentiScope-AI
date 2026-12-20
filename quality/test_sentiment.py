import json
import unittest
from pathlib import Path
from backend.app.ml.engines.distilbert import DistilBertEngine


class Sentiment(unittest.TestCase):
    def test_real_neutral_label(self):
        engine = DistilBertEngine()
        scores = [dict(label=k, score=v) for k,v in zip(engine.classes, [.1,.7,.2])]
        for output in (scores, [scores]):
            engine._hf_pipeline = lambda *a, **kw: output
            self.assertEqual(engine.predict(["sample"])[0].label, "neutral")
        engine._hf_pipeline = lambda *a, **kw: scores[:2]
        with self.assertRaises(ValueError):
            engine.predict(["sample"])

    def test_table(self):
        lines = Path("README.md").read_text().splitlines()
        for i, model in enumerate(["tfidf-logreg", "keras-lstm", "vader"], 2):
            data = json.loads(Path(f"artifacts/models/{model}/metrics.json").read_text())
            for name, value in [("Test Accuracy", f"{data['accuracy']:.2%}"),
                                ("Macro-Averaged", f"{data['macro_f1']:.4f}"),
                                ("Weighted-Averaged", f"{data['weighted_f1']:.4f}")]:
                self.assertIn(value, next(x for x in lines if x.startswith("| **"+name)).split("|")[i])

    def test_metrics_contract(self):
        from backend.app.schemas.models import ModelEvaluationMetrics
        for path in Path("artifacts/models").glob("*/metrics.json"):
            model = ModelEvaluationMetrics(**json.loads(path.read_text()))
            matrix = model.confusion_matrix
            total = sum(map(sum, matrix))
            self.assertEqual(total, 12284)
            self.assertAlmostEqual(sum(matrix[i][i] for i in range(3))/total,
                                   model.accuracy, delta=0.00005)
