from io import BytesIO

from PIL import Image, ImageOps

from .models import RenderError
from .palette import quantize

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 50_000_000
MAX_EDGE = 16_384


def white_background(image: Image.Image) -> Image.Image:
    if "A" not in image.getbands() and "transparency" not in image.info:
        return image.convert("RGB")
    rgba = image.convert("RGBA")
    background = Image.new("RGB", image.size, "white")
    background.paste(rgba, mask=rgba.getchannel("A"))
    return background


def photo_region(data: bytes, size: tuple[int, int]) -> Image.Image:
    if not data or len(data) > MAX_BYTES:
        raise RenderError("photo", "请选择不超过 5 MB 的 JPG 或 PNG 图片")
    try:
        with Image.open(BytesIO(data), formats=("JPEG", "PNG")) as source:
            if max(source.size) > MAX_EDGE or source.width * source.height > MAX_PIXELS:
                raise RenderError("photo", "图片像素过多，请缩小后再试")
            if getattr(source, "is_animated", False):
                raise RenderError("photo", "请选择静态照片")
            ImageOps.exif_transpose(source, in_place=True)
            image = ImageOps.fit(white_background(source), size, Image.Resampling.LANCZOS)
    except RenderError:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise RenderError("photo", "图片损坏或格式不受支持") from exc
    return quantize(image, dither=True)
