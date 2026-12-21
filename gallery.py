"""Render the gallery locally. Only frames and scalar measurements go to Pages."""
import argparse
import json
import time
from pathlib import Path

from transfer import as_image, choose_device, load_features, optimize, read_rgb

DOCS = Path(__file__).resolve().parent / "docs"
PHOTOS = ("fuji", "harbor", "tiger")
PAINTINGS = ("night", "wave", "abstract", "sunrise")
WEIGHTS = (35, 1.5)
STEPS = (0, 4, 12, 28, 60, 120)
WIDTH = 800


def key(photo, painting, weight):
    return f"{photo}-{painting}-{weight:g}"


def render(model, photo, painting, weight, folder):
    folder.mkdir(parents=True, exist_ok=True)
    history = []
    for row, pixels in optimize(model, photo, painting, weight, STEPS[-1], STEPS):
        if row["step"]:
            as_image(pixels).save(folder / f"{row['step']}.webp", quality=89, method=4)
        history.append({k: round(v, 7) for k, v in row.items()})
    return history


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, help="Optional local VGG-19 checkpoint")
    args = parser.parse_args()
    device = choose_device()
    model = load_features(device, args.weights)
    inputs = {k: read_rgb(DOCS / "media" / f"{k}.jpg", "cpu", WIDTH)
              for k in PHOTOS + PAINTINGS}
    report = {"steps": STEPS, "weights": WEIGHTS, "width": WIDTH, "runs": {}}
    total = len(WEIGHTS) * len(PHOTOS) * len(PAINTINGS)
    print(f"Rendering {total} runs on {device}", flush=True)
    for photo in PHOTOS:
        for painting in PAINTINGS:
            for weight in WEIGHTS:
                name = key(photo, painting, weight)
                started = time.perf_counter()
                history = render(model, inputs[photo].to(device), inputs[painting].to(device), weight,
                                 DOCS / "renders" / name)
                report["runs"][name] = history
                elapsed = time.perf_counter() - started
                print(f"{len(report['runs']):2d}/{total} {name:22s} {elapsed:.1f}s "
                      f"loss {history[0]['loss']:.3f} -> {history[-1]['loss']:.3f}", flush=True)
    payload = json.dumps(report, indent=2, allow_nan=False)
    (DOCS / "runs.js").write_text(f"const GALLERY = {payload};\n", encoding="utf-8")


if __name__ == "__main__":
    main()
