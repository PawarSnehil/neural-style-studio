# Prism · Neural Style Studio

[Open the studio](https://pawarsnehil.github.io/neural-style-studio/) · [Browse the gallery](https://pawarsnehil.github.io/neural-style-studio/#gallery) · [How it works](https://pawarsnehil.github.io/neural-style-studio/#method)

How much structure does a photograph lose when you push it toward a painting? Prism lets you compare two independently optimized images of the same scene and inspect the loss at each saved step.

| Original photograph | Subtle · 1.5 | Bold · 35 |
| --- | --- | --- |
| ![Mount Fuji and the Chureito pagoda](docs/media/fuji.jpg) | ![Mount Fuji at a lower style weight](docs/renders/fuji-night-1.5/120.webp) | ![Mount Fuji at a higher style weight](docs/renders/fuji-night-35/120.webp) |

Try **Tiger** with **The Great Wave**. Drag the divider over the eyes and switch from Subtle to Bold. Then press play or select a point on a loss curve to see when the stripes start to change.

## What I measured

Each of three photos is paired with four paintings. I optimized each pair twice from identical starting pixels, changing only the style weight. These are the median relative losses at step 120 across 12 pairs per setting.

| Style weight | Content loss ↓ | Style loss ↓ |
| --- | ---: | ---: |
| Subtle · 1.5 | 0.1799 | 0.0876 |
| Bold · 35 | 0.8371 | 0.0114 |

All 12 pairs showed the same trade-off. The higher weight matched the reference texture more closely and moved further from the source features. The measurements describe this small gallery. They do not rate visual quality. A useful next experiment would be to compare these changes with blind human preferences, especially on faces and fine edges.

## Explore locally

Open [docs/index.html](docs/index.html) directly, or serve it from the repository root with Python.

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Visit [localhost](http://127.0.0.1:8000/). The web demo replays real PyTorch runs using saved images and measurements. All assets are local. There are no API keys, image uploads, build steps or model downloads for the viewer.

## Run on your own images

Use Python 3.11 in a fresh virtual environment. Install the dependencies once, then replace the two example paths with any photo and painting.

```sh
python -m pip install -r requirements.txt
python transfer.py docs/media/fuji.jpg docs/media/night.jpg --width 800 --weight 35 --steps 120
```

The first render downloads the [official VGG-19 weights](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.vgg19.html) into the Torch cache and checks their SHA-256 digest. The download is about 548 MiB. Use `--weights PATH` for an existing copy. CUDA is selected when available. For a quick CPU trial use `--width 192 --steps 8`.

The CLI writes PNG snapshots and `metrics.json` to `output/`. Use `--output` for separate runs. To regenerate all 24 examples with the gallery's checkpoint schedule, run `python gallery.py`. This replaces the saved frames and [measurements](docs/runs.js). Hardware and library changes can affect floating-point results.

## Implementation

- [transfer.py](transfer.py) freezes the VGG-19 convolutional layers, replaces max pooling with average pooling and optimizes RGB pixels using Adam with a cosine learning-rate schedule.
- Content error compares spatial activations at `relu4_2`. Style error averages the relative squared error of five Gram matrices, from `relu1_1` through `relu5_1`. Dividing each correlation matrix by its spatial size lets the photo and artwork have different aspect ratios.
- The objective is `content + weight × style + 0.35 × total variation`. Total variation penalizes sharp differences between adjacent pixels. The total is meaningful within one run because the scale changes with the weight.
- [gallery.py](gallery.py) saves the original and five optimized checkpoints per run. Losses are recorded before lossy WebP encoding. The [viewer](docs/studio.js) spaces checkpoints equally to make the early changes easy to inspect.

## Verification

```sh
python -m unittest discover -s tests -v
```

The tests check the feature math, pixel updates on a tiny network, input handling, the 24-run grid, all 120 generated images, the objective and the reported median losses. No model download or GPU is required to run the tests.

See [credits and image sources](CREDITS.md) for the project inspiration, research, artwork and photo licenses.
