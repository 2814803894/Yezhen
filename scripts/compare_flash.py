"""Standalone paired test. Remote image uploads require --send."""
import argparse
import base64
import csv
import json
from pathlib import Path
import random
import sys

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
LABELS = json.loads((ROOT / "splits/class_to_idx.json").read_text(encoding="utf-8"))
NAMES = {i: label for label, i in LABELS.items()}
PROMPT = "请对这张植物叶片照片做单标签分类。根据作物和叶片外观从以下38个类别中选出最匹配的一个。只返回类别编号0至37，不附加解释。\n" + "\n".join(
    f"{i}. {NAMES[i].replace('___', ' / ').replace('_', ' ')}" for i in range(len(NAMES))
)


def sample(csv_file, count, seed):
    rng = random.Random(seed)
    with csv_file.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    selected = []
    for i in range(len(NAMES)):
        group = [r for r in rows if int(r["true_label_id"]) == i]
        selected.extend(rng.sample(group, count))
    rng.shuffle(selected)
    paths = []
    for r in selected:
        label = int(r["true_label_id"])
        name = r["image_path"].replace("\\", "/").split("/")[-1]
        path = ROOT / "data/raw/color" / NAMES[label] / name
        if not path.is_file() or path.suffix.lower() not in {".jpg", ".jpeg"}:
            raise FileNotFoundError(path)
        paths.append((path, label))
    if len(set(paths)) != len(paths):
        raise ValueError("Duplicate samples in test manifest")
    return paths


def predict_remote(client, endpoint, image):
    source = {"type": "base64", "media_type": "image/jpeg",
              "data": base64.b64encode(image).decode("ascii")}
    content = [{"type": "image", "source": source}, {"type": "text", "text": PROMPT}]
    response = client.post(endpoint, json={
        "model": "deepseek-flash", "temperature": 0, "max_tokens": 40,
        "thinking": {"type": "disabled"},
        "messages": [{"role": "user", "content": content}],
    })
    response.raise_for_status()
    payload = response.json()
    answer = "".join(b["text"] for b in payload["content"] if b.get("type") == "text").strip()
    if not answer.isdecimal() or int(answer) not in NAMES:
        raise ValueError("Invalid model reply; comparison incomplete")
    return int(answer), payload.get("model", "")


def metrics(truth, predicted):
    correct = sum(a == b for a, b in zip(truth, predicted))
    f1 = sum(2 * sum(a == b == i for a, b in zip(truth, predicted)) /
             (truth.count(i) + predicted.count(i)) for i in NAMES) / len(NAMES)
    return {"correct": correct, "total": len(truth), "accuracy": correct / len(truth), "macro_f1": f1}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--send", action="store_true", help="Send sampled JPEGs to the configured API (may incur fees)")
    parser.add_argument("--per-class", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--csv", type=Path, default=ROOT / "results/mobilenetv3/test_predictions.csv")
    args = parser.parse_args()
    if args.per_class < 1:
        parser.error("--per-class must be positive")
    pairs = sample(args.csv, args.per_class, args.seed)
    print(f"{len(pairs)} images selected, seed={args.seed}")
    if not args.send:
        print("Dry run. No API calls or file uploads.")
        return
    from webapp.model import LeafClassifier
    cfg = json.loads((ROOT / "ai.local.json").read_text(encoding="utf-8-sig"))["env"]
    token = cfg["ANTHROPIC_AUTH_TOKEN"].strip()
    base = cfg["ANTHROPIC_BASE_URL"].strip().rstrip("/")
    url = httpx.URL(base)
    if not token or url.scheme != "https" or not url.host or url.userinfo or url.query or url.fragment:
        parser.error("Check API URL and token")
    endpoint = base + ("/messages" if base.endswith("/v1") else "/v1/messages")
    classifier = LeafClassifier()
    directory = ROOT / "results/flash"
    directory.mkdir(exist_ok=True, parents=True)
    dest = directory / f"paired-{args.seed}-{args.per_class}.csv"
    truth, local, remote = [], [], []
    with dest.open("x", encoding="utf-8-sig", newline="") as f, httpx.Client(
        headers={"Authorization": f"Bearer {token}", "anthropic-version": "2023-06-01"},
        timeout=30, follow_redirects=False, trust_env=False
    ) as client:
        writer = csv.writer(f)
        writer.writerow(["filename", "true_id", "local_id", "flash_id", "model"])
        for path, label in pairs:
            data = path.read_bytes()
            pred = classifier.predict(data)[0][0][0]
            other, model = predict_remote(client, endpoint, data)
            writer.writerow([path.name, label, pred, other, model])
            f.flush()
            truth.append(label)
            local.append(pred)
            remote.append(other)
    print("MobileNetV3-Large", metrics(truth, local))
    print("deepseek-flash", metrics(truth, remote))


if __name__ == "__main__":
    main()
