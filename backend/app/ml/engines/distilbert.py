"""Three-class multilingual DistilBERT. No synthetic predictions."""
import math
from backend.app.ml.engines.base import BaseEngine, EnginePrediction

CHECKPOINT = "lxyuan/distilbert-base-multilingual-cased-sentiments-student"


class DistilBertEngine(BaseEngine):
    id = "distilbert"
    kind = "transformer"
    version = CHECKPOINT
    classes = ["negative", "neutral", "positive"]
    supports_neutral = True

    def __init__(self):
        self._hf_pipeline = None

    def predict(self, texts, explain=False):
        if self._hf_pipeline is None:
            from transformers import pipeline
            self._hf_pipeline = pipeline("sentiment-analysis", model=CHECKPOINT,
                                         top_k=None, device=-1, trust_remote_code=False,
                                         model_kwargs={"use_safetensors": True})
        results = []
        for text in texts:
            scores = self._hf_pipeline(str(text or ""), truncation=True, max_length=512)
            if scores and isinstance(scores[0], list):
                scores = scores[0]
            probs = {item["label"].lower(): float(item["score"]) for item in scores}
            if (len(scores) != 3 or set(probs) != set(self.classes)
                    or any(not 0 <= p <= 1 for p in probs.values())
                    or not math.isclose(sum(probs.values()), 1, abs_tol=1e-5)):
                raise ValueError("Expected three normalized sentiment probabilities")
            label = max(probs, key=probs.get)
            results.append(EnginePrediction(label=label, confidence=probs[label],
                                            score=probs["positive"] - probs["negative"],
                                            probabilities=probs))
        return results
