import io
import json
import time
from pathlib import Path

import torch
from PIL import Image, ImageOps, UnidentifiedImageError
from torch import nn
from torchvision import models, transforms

PROJECT = Path(__file__).resolve().parents[1]
MODEL_NAME = "MobileNetV3-Large"
LABELS = json.loads((PROJECT / "splits/class_to_idx.json").read_text(encoding="utf-8"))
SAMPLE = PROJECT / "data/raw/color/Apple___Apple_scab/0261a6e4-21f8-481a-8827-b674e6955644___FREC_Scab 3055.JPG"
MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 24_000_000


class InvalidImage(ValueError):
    pass


class LeafClassifier:
    def __init__(self):
        checkpoint = torch.load(
            PROJECT / "models/mobilenetv3_best.pth", map_location="cpu", weights_only=True
        )
        ordered_labels = sorted(LABELS, key=LABELS.get)
        if checkpoint["class_to_idx"] != LABELS or checkpoint["class_names"] != ordered_labels:
            raise RuntimeError("权重文件中的类别顺序与训练标签映射不一致。")
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        network = models.mobilenet_v3_large(weights=None)
        network.classifier[-1] = nn.Linear(network.classifier[-1].in_features, len(LABELS))
        network.load_state_dict(checkpoint["model_state_dict"], strict=True)
        self.network = network.to(self.device).eval()
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])

    def predict(self, data):
        try:
            with Image.open(io.BytesIO(data)) as image:
                if image.format not in {"JPEG", "PNG", "WEBP"}:
                    raise InvalidImage("请选择 JPG、PNG 或 WebP 图片。")
                if image.width * image.height > MAX_PIXELS:
                    raise InvalidImage("图片分辨率过高，请压缩到 2400 万像素以内。")
                rgb = ImageOps.exif_transpose(image).convert("RGB")
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError) as exc:
            raise InvalidImage("无法读取图片，请选择清晰的 JPG、PNG 或 WebP 文件。") from exc

        tensor = self.transform(rgb).unsqueeze(0).to(self.device)
        start = time.perf_counter()
        with torch.inference_mode():
            probabilities = torch.softmax(self.network(tensor), dim=1)[0]
            scores, indices = probabilities.topk(3)
            predictions = list(zip(indices.tolist(), scores.tolist()))
        return predictions, round((time.perf_counter() - start) * 1000, 2)
