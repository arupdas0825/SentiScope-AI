"""Run from the repository root. Never train on this split."""
from datetime import datetime, timezone
import csv
import hashlib
import json
import time
from pathlib import Path
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, classification_report
from backend.app.ml.engines.distilbert import DistilBertEngine


def main():
    test = Path("data/processed/test.csv")
    with test.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    engine = DistilBertEngine()
    truth = [row["sentiment"] for row in rows]
    assert len(rows) == 12284 and set(truth) == set(engine.classes)
    start = time.perf_counter()
    pred = [p.label for p in engine.predict([row["text"] for row in rows])]
    report = dict(dataset_name='TweetEval Sentiment (SemEval-2017 Task 4)',
                  evaluated_at=datetime.now(timezone.utc).isoformat(),
                  model_id=engine.id, model_version=engine.version, classes=engine.classes,
                  test_sample_count=len(rows), seconds_including_load=time.perf_counter()-start,
                  test_sha256=hashlib.sha256(test.read_bytes()).hexdigest(),
                  accuracy=accuracy_score(truth, pred),
                  macro_f1=f1_score(truth, pred, average="macro"),
                  weighted_f1=f1_score(truth, pred, average="weighted"),
                  confusion_matrix=confusion_matrix(truth, pred, labels=engine.classes).tolist(),
                  per_class={k: {"precision": v["precision"], "recall": v["recall"],
                                 "f1_score": v["f1-score"], "support": int(v["support"])}
                             for k,v in classification_report(truth, pred, output_dict=True,
                                                               zero_division=0).items()
                             if k in engine.classes})
    out = Path("artifacts/models/distilbert/metrics.json")
    out.parent.mkdir(exist_ok=True, parents=True)
    out.write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
