"""Recompute accuracy and macro F1 from notebook prediction CSV files."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LABELS = json.loads((ROOT / "splits/class_to_idx.json").read_text(encoding="utf-8"))
FILES = [
    ("CNN", "baseline_test/predictions.csv", "true", "pred"),
    ("ResNet18", "resnet18/test_predictions.csv", "true_label", "predicted_label"),
    ("MobileNetV3-Large", "mobilenetv3/test_predictions.csv", "true_label_id", "pred_label_id"),
    ("Weighted CE", "model_optimization/test_predictions.csv", "true_label_id", "pred_label_id"),
]


def label_id(value):
    i = LABELS[value] if value in LABELS else int(value)
    if i not in LABELS.values():
        raise ValueError(f"Unknown label {value}")
    return i


def evaluate(path, y, pred):
    truth, predicted, hits = Counter(), Counter(), Counter()
    with path.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            a, b = label_id(row[y]), label_id(row[pred])
            truth[a] += 1
            predicted[b] += 1
            if a == b:
                hits[a] += 1
    if len(truth) != len(LABELS):
        raise ValueError(f"{path}: expected all {len(LABELS)} test classes")
    macro = sum(2 * hits[i] / (truth[i] + predicted[i]) for i in truth) / len(truth)
    n, ok = sum(truth.values()), sum(hits.values())
    return f"{ok}/{n}  accuracy={ok/n:.4%}  macro-F1={macro:.4%}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    seen = False
    for name, relpath, y, pred in FILES:
        path = args.results / relpath
        if path.exists():
            print(name, evaluate(path, y, pred))
            seen = True
        else:
            print("Skipped missing file:", path)
    if not seen:
        parser.error("No predictions found. Run the evaluation cells in notebooks 04–07 first.")
