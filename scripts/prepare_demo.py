"""Copy only runtime assets from an existing, trusted PlantDisease project."""
import argparse
import json
from pathlib import Path
from shutil import copyfile

ROOT = Path(__file__).resolve().parents[1]
MODEL = Path("models/mobilenetv3_best.pth")
SAMPLE = "0261a6e4-21f8-481a-8827-b674e6955644___FREC_Scab 3055.JPG"


def assets(source):
    labels = json.loads((ROOT / "splits/class_to_idx.json").read_text(encoding="utf8"))
    if not (source / MODEL).is_file():
        raise SystemExit(f"Missing {source / MODEL}")
    selected = [MODEL]
    for label in labels:
        folder = source / "data/raw/color" / label
        files = sorted(p for p in folder.glob("*") if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg"})
        if len(files) < 3:
            raise SystemExit(f"Expected at least three JPEGs in {folder}")
        if label == "Apple___Apple_scab":
            if folder / SAMPLE not in files:
                raise SystemExit(f"Missing sample {SAMPLE}")
            files.sort(key=lambda p: p.name != SAMPLE)
        selected.extend(p.relative_to(source) for p in files[:3])
    cam = next((source / "results/gradcam").glob(Path(SAMPLE).stem + "_gradcam_*.png"), None)
    if cam:
        selected.append(cam.relative_to(source))
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-project", type=Path, help="Path to the source PlantDisease directory")
    args = parser.parse_args()
    source = args.from_project.resolve() if args.from_project else ROOT
    selected = assets(source)
    if source != ROOT:
        for path in selected:
            target = ROOT / path
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                copyfile(source / path, target)
    files = assets(ROOT)
    print("Ready: model and 114 JPEGs. Grad-CAM:", any(p.suffix == ".png" for p in files))
    print("Existing files are never overwritten.")


if __name__ == "__main__":
    main()
