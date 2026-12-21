"""Optimize RGB pixels against frozen VGG features. No model training required."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import torch
from PIL import Image, ImageOps
from torch import nn
from torch.nn import functional as F
from torchvision.models import VGG19_Weights
from torchvision.transforms.functional import pil_to_tensor, to_pil_image

WEIGHTS_SHA256 = "dcbb9e9dad569fff7a846263a77324fc34978fea2bfb039c012d710e1776ae44"
STYLE_LAYERS = (1, 6, 11, 20, 29)  # relu1_1 through relu5_1
CONTENT_LAYER = 22  # relu4_2
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)


def load_features(device, weights=None):
    """Construct just the required VGG-19 prefix, dropping the classifier."""
    if weights is None:
        url = VGG19_Weights.IMAGENET1K_V1.url
        weights = Path(torch.hub.get_dir()) / "checkpoints" / url.rsplit("/", 1)[1]
        if not weights.exists():
            weights.parent.mkdir(parents=True, exist_ok=True)
            torch.hub.download_url_to_file(url, str(weights), hash_prefix=WEIGHTS_SHA256)
    with open(weights, "rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != WEIGHTS_SHA256:
            raise ValueError("Expected the official VGG19 IMAGENET1K_V1 weights")
    state = torch.load(weights, map_location="cpu", weights_only=True)
    layers = []
    channels = 3
    for width, depth in [(64, 2), (128, 2), (256, 4), (512, 4), (512, 1)]:
        if layers:
            layers.append(nn.AvgPool2d(2))
        for _ in range(depth):
            key = f"features.{len(layers)}."
            conv = nn.Conv2d(channels, width, 3, padding=1)
            conv.load_state_dict({part: state[key + part] for part in ("weight", "bias")})
            layers.extend([conv, nn.ReLU()])
            channels = width
    return nn.Sequential(*layers).eval().requires_grad_(False).to(
        device=device, memory_format=torch.channels_last
    )


def read_rgb(path, device, width):
    with Image.open(path) as image:
        rgb = ImageOps.exif_transpose(image).convert("RGB")
        height = max(16, round(width * rgb.height / rgb.width))
        if height > width * 4:
            raise ValueError("Please crop very tall images to an aspect ratio of at most 1:4.")
        rgb = rgb.resize((width, height), Image.Resampling.LANCZOS)
        return pil_to_tensor(rgb).unsqueeze(0).to(
            device=device, dtype=torch.float32, memory_format=torch.channels_last
        ).div_(255)


def gram(x):
    """One channel correlation matrix per image, independent of pixel count."""
    features = x.flatten(2)
    return features @ features.transpose(1, 2) / features.size(2)


def relative_error(x, target):
    return F.mse_loss(x, target) / target.square().mean().clamp_min(1e-8)


def variation(x):
    return (x.diff(dim=2).abs().mean() + x.diff(dim=3).abs().mean()) / 2


def describe(model, pixels, mean, std):
    x = (pixels - mean) / std
    styles = []
    for i, layer in enumerate(model):
        x = layer(x)
        if i in STYLE_LAYERS:
            styles.append(gram(x))
        if i == CONTENT_LAYER:
            structure = x
    return structure, styles


def optimize(model, photo, painting, weight, steps, checkpoints, smoothness=0.35):
    """Yield detached frames and losses at the requested update counts, including zero."""
    if not math.isfinite(weight) or weight <= 0 or steps < 1:
        raise ValueError("Use a positive style weight and at least one step.")
    if not set(checkpoints).issubset(range(steps + 1)):
        raise ValueError("Checkpoint outside the optimization run.")
    mean = photo.new_tensor(MEAN)[None, :, None, None]
    std = photo.new_tensor(STD)[None, :, None, None]
    with torch.no_grad():
        target, _ = describe(model, photo, mean, std)
        _, textures = describe(model, painting, mean, std)
    if photo.is_cuda:
        torch.cuda.empty_cache()
    pixels = photo.detach().clone().requires_grad_(True)
    optimizer = torch.optim.Adam([pixels], lr=0.035)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, steps, eta_min=0.002)
    for step in range(steps + 1):
        optimizer.zero_grad(set_to_none=True)
        features, grams = describe(model, pixels, mean, std)
        content = relative_error(features, target)
        style = torch.stack([relative_error(g, t) for g, t in zip(grams, textures)]).mean()
        tv = variation(pixels)
        loss = content + weight * style + smoothness * tv
        if step in checkpoints:
            values = torch.stack([content, style, tv, loss]).detach().tolist()
            if not all(map(math.isfinite, values)):
                raise RuntimeError("Non-finite loss. Try a lower style weight.")
            record = dict(zip(("content", "style", "variation", "loss"), values))
            yield {"step": step, **record}, pixels.detach().clone()
        if step < steps:
            loss.backward()
            optimizer.step()
            schedule.step()
            with torch.no_grad():
                pixels.clamp_(0, 1)


def as_image(pixels):
    return to_pil_image((255 * pixels[0].cpu()).round().byte())


def choose_device():
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photo", type=Path)
    parser.add_argument("painting", type=Path)
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--weights", type=Path, help="Path to vgg19-dcbb9e9d.pth (optional)")
    parser.add_argument("--width", type=int, default=512)
    parser.add_argument("--steps", type=int, default=160)
    parser.add_argument("--weight", type=float, default=20)
    args = parser.parse_args()
    if not 64 <= args.width <= 2048 or args.steps < 1 or not 0 < args.weight <= 1000:
        parser.error("Use width 64–2048, steps >= 1 and weight in (0, 1000].")
    device = choose_device()
    photo = read_rgb(args.photo, device, args.width)
    painting = read_rgb(args.painting, device, args.width)
    model = load_features(device, args.weights)
    args.output.mkdir(parents=True, exist_ok=True)
    history = []
    points = {round(i * args.steps / 5) for i in range(6)}
    for stats, frame in optimize(model, photo, painting, args.weight, args.steps, points):
        print(f"Step {stats['step']:4d}  loss {stats['loss']:.5f}", flush=True)
        as_image(frame).save(args.output / f"step-{stats['step']}.png")
        history.append(stats)
    report = {"weight": args.weight, "history": history}
    (args.output / "metrics.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
