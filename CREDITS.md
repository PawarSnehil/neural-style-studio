# Sources and acknowledgments

The idea for this independent implementation came from a [shared neural style transfer project](https://github.com/Deltagreedy/image-gen). Prism uses its own optimizer, gallery, measurements and interface.

The technique follows [A Neural Algorithm of Artistic Style](https://arxiv.org/abs/1508.06576) and the [PyTorch neural transfer tutorial](https://docs.pytorch.org/tutorials/advanced/neural_style_tutorial.html). The renderer loads [TorchVision VGG-19](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.vgg19.html) with ImageNet weights. The weights are downloaded separately.

## Photographs

These [CC0](https://creativecommons.org/publicdomain/zero/1.0/) photographs from Wikimedia Commons were cropped to 800 × 480, converted to RGB and encoded as JPEG for this gallery.

| Gallery label | File and photographer |
| --- | --- |
| Mt. Fuji | [Chureito Pagoda and Mount Fuji](https://commons.wikimedia.org/wiki/File:12-Chureito-pagoda-and-Mount-Fuji-Japan_%2829677439878%29.jpg) by Dang Son |
| Manarola | [Manarola](https://commons.wikimedia.org/wiki/File:Manarola_%2851334381296%29.jpg) by Salvatore Gerace |
| Tiger | [Siberian Tiger](https://commons.wikimedia.org/wiki/File:Siberian_Tiger_%2830329536892%29.jpg) by Mathias Appel |

## Style references

The gallery uses reduced JPEG copies of the following works from Wikimedia Commons. The black margins of the wave scan were cropped. The images under `docs/renders` are optimized outputs using these references and the photographs above.

| Work | Artist | Source status |
| --- | --- | --- |
| [The Starry Night](https://commons.wikimedia.org/wiki/File:Van_Gogh_-_Starry_Night_-_Google_Art_Project.jpg) | Vincent van Gogh | Public domain |
| [The Great Wave off Kanagawa](https://commons.wikimedia.org/wiki/File:The_Great_Wave_off_Kanagawa.png) | Katsushika Hokusai | CC0 scan |
| [Composition VII](https://commons.wikimedia.org/wiki/File:Vassily_Kandinsky%2C_1913_-_Composition_7.jpg) | Wassily Kandinsky | Public domain |
| [Impression, Sunrise](https://commons.wikimedia.org/wiki/File:Claude_Monet%2C_Impression%2C_soleil_levant.jpg) | Claude Monet | Public domain |

[Space Grotesk](https://github.com/google/fonts/tree/main/ofl/spacegrotesk) is bundled under the [SIL Open Font License](docs/fonts/OFL.txt).
