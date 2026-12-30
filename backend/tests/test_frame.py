from dataclasses import replace
from io import BytesIO
from zlib import crc32

import pytest
from PIL import Image, ImageDraw

from app.rendering import PANEL_565F, PanelProfile, RenderError, verify_frame
from app.rendering.frame import encode, pack_indices
from app.rendering.palette import COLORS, blank


def test_nibble_order_and_panel_shape():
    assert PANEL_565F.view_size == (448, 600)
    assert PANEL_565F.row_bytes == 300
    assert PANEL_565F.frame_bytes == 134400
    tiny = PanelProfile("fixture", (4, 2), 0)
    assert pack_indices(bytes([2, 5, 4, 6, 0, 1, 3, 0]), tiny) == bytes.fromhex("25460130")
    with pytest.raises(RenderError):
        pack_indices(bytes(7), tiny)
    with pytest.raises(RenderError):
        pack_indices(bytes(7) + bytes([7]), tiny)


@pytest.mark.parametrize(
    "rotation,corners",
    [
        (0, (0, 4, 3, 2)),
        (90, (4, 3, 2, 0)),
        (180, (3, 2, 0, 4)),
        (270, (2, 0, 4, 3)),
    ],
)
def test_corner_mapping_and_border(rotation, corners):
    profile = replace(PANEL_565F, rotation=rotation)
    image = blank(profile.view_size)
    w, h = image.size
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, w - 1, h - 1), outline=6)
    for point, index in zip(
        [(0, 0), (w - 1, 0), (w - 1, h - 1), (0, h - 1)], [0, 4, 3, 2], strict=True
    ):
        draw.point(point, index)
    result = encode(image, profile, "fixture")
    data = result.frame_bin
    row = profile.row_bytes
    assert (data[0] >> 4, data[row - 1] & 15, data[-1] & 15, data[-row] >> 4) == corners
    assert data[1 : row - 1] == b"\x66" * (row - 2)
    assert data[row] == 0x61 and data[2 * row - 1] == 0x16
    assert result.crc32 == crc32(data)


def test_seven_bars():
    profile = PanelProfile("fixture", (14, 5), 0)
    image = blank(profile.view_size)
    for i in range(7):
        image.paste(i, (2 * i, 0, 2 * i + 2, 5))
    result = encode(image, profile, "bars")
    assert result.frame_bin == bytes.fromhex("00 11 22 33 44 55 66") * 5
    with Image.open(BytesIO(result.preview_png)) as png:
        assert [png.convert("RGB").getpixel((x, 0)) for x in range(0, 14, 2)] == list(COLORS)


@pytest.mark.parametrize("size,rotation", [((3, 2), 0), ((0, 8), 90), ((4, -4), 90), ((2, 2), 45)])
def test_invalid_profile(size, rotation):
    with pytest.raises(RenderError):
        PanelProfile("fixture", size, rotation)


def test_reject_mismatched_panel_even_if_length_matches():
    with pytest.raises(RenderError):
        replace(PANEL_565F, native_size=(800, 480))
    result = encode(blank(PANEL_565F.view_size), PANEL_565F, "fixture")
    for target in (
        replace(PANEL_565F, model="another"),
        replace(PANEL_565F, rotation=270),
        PanelProfile("fixture", (448, 600), 0),
    ):
        assert target.frame_bytes == result.frame_size
        with pytest.raises(RenderError, match="目标设备"):
            verify_frame(result, target)


def test_reject_wrong_image_and_bad_frames():
    profile = PanelProfile("fixture", (4, 2), 90)
    for image in (blank((4, 2)), Image.new("RGB", (2, 4)), Image.new("P", (2, 4))):
        with pytest.raises(RenderError):
            encode(image, profile, "fixture")
    result = encode(blank(profile.view_size), profile, "fixture")
    data = result.frame_bin
    verify_frame(result, profile)
    with pytest.raises(RenderError, match="长度"):
        verify_frame(replace(result, frame_bin=data[:-1]), profile)
    with pytest.raises(RenderError, match="CRC"):
        verify_frame(replace(result, crc32=crc32(data) ^ 1), profile)
    for first in (0x70, 0x07):
        corrupt = bytes([first]) + data[1:]
        with pytest.raises(RenderError, match="颜色"):
            verify_frame(replace(result, frame_bin=corrupt, crc32=crc32(corrupt)), profile)
