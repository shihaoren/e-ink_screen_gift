"""原生行序编码，帧内无头部。CRC32 针对最终传输的字节。"""

from io import BytesIO
from zlib import crc32

from PIL import Image

from .models import PanelProfile, RenderError, RenderResult
from .palette import COLORS, PALETTE

_ROTATIONS = {
    90: Image.Transpose.ROTATE_90,
    180: Image.Transpose.ROTATE_180,
    270: Image.Transpose.ROTATE_270,
}


def pack_indices(indices: bytes, profile: PanelProfile) -> bytes:
    """沿用 ImgCreate.buffImg 的左高右低顺序，逐对打包前检查所有索引。"""
    if len(indices) != profile.frame_bytes * 2:
        raise RenderError("frame", "像素数量与面板规格不匹配")
    if max(indices) >= len(COLORS):
        raise RenderError("frame", "像素含非法颜色码")
    pixels = iter(indices)
    return bytes((left << 4) | right for left, right in zip(pixels, pixels, strict=True))


def verify_frame(result: RenderResult, expected: PanelProfile) -> None:
    """传入目标设备登记的配置。相同长度的帧未必适配同一块屏。"""
    if result.profile != expected:
        raise RenderError("profile", "帧的型号、尺寸或方向与目标设备不匹配")
    data = result.frame_bin
    if len(data) != expected.frame_bytes:
        raise RenderError("frame", "帧长度与面板规格不匹配")
    if crc32(data) != result.crc32:
        raise RenderError("frame", "帧 CRC32 不匹配")
    if any((b >> 4) >= len(COLORS) or (b & 15) >= len(COLORS) for b in data):
        raise RenderError("frame", "帧含非法颜色码")


def encode(image: Image.Image, profile: PanelProfile, template_version: str) -> RenderResult:
    if image.size != profile.view_size:
        raise RenderError("frame", "预览尺寸与面板方向不匹配")
    if image.mode != "P" or image.getpalette() != list(PALETTE) or "transparency" in image.info:
        raise RenderError("frame", "需要不透明的标准七色索引图")
    native = image.transpose(_ROTATIONS[profile.rotation]) if profile.rotation else image
    data = pack_indices(native.tobytes(), profile)
    preview = BytesIO()
    image.save(preview, format="PNG", bits=4)
    return RenderResult(preview.getvalue(), data, crc32(data), profile, template_version)
