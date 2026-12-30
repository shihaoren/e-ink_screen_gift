"""按旧 ImgCreate.dithering 的索引顺序，仅为照片开启误差扩散。"""

from PIL import Image

COLORS = (
    (0, 0, 0),
    (255, 255, 255),
    (0, 255, 0),
    (0, 0, 255),
    (255, 0, 0),
    (255, 255, 0),
    (255, 128, 0),
)
PALETTE = bytes(channel for color in COLORS for channel in color)
BLACK, WHITE = 0, 1


def blank(size: tuple[int, int]) -> Image.Image:
    image = Image.new("P", size, WHITE)
    image.putpalette(PALETTE)
    return image


def quantize(image: Image.Image, *, dither: bool) -> Image.Image:
    method = Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE
    return image.convert("RGB").quantize(palette=blank((1, 1)), dither=method)
