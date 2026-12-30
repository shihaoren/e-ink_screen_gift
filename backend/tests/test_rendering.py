import os
from dataclasses import replace
from datetime import date
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image, ImageFont

from app.config import Settings
from app.rendering import (
    PANEL_565F,
    Assets,
    Content,
    PanelProfile,
    RenderError,
    Snapshot,
    render,
    verify_frame,
)
from app.rendering.layout import moon_icon, weather_icon
from app.rendering.palette import COLORS
from app.rendering.photo import MAX_BYTES, photo_region
from app.rendering.typography import wrap
from app.services.calendar import CalendarService

SNAPSHOT = Snapshot(
    date(2024, 2, 29), lunar="正月二十", lunar_day=20, weather="阴", temperature_c=-8
)


@pytest.fixture(scope="module")
def assets():
    candidates = [
        os.getenv("INK_TEST_FONT"),
        "C:/Windows/Fonts/msyh.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if path and Path(path).is_file():
            return Assets(Path(path))
    pytest.skip("未安装测试字体，请设置 INK_TEST_FONT")


def picture(image, fmt="PNG", **options):
    output = BytesIO()
    image.save(output, fmt, **options)
    return output.getvalue()


@pytest.mark.parametrize(
    "profile",
    [
        PANEL_565F,
        PanelProfile("test-only", (800, 480), 270),
        PanelProfile("portrait", (360, 540), 0),
        PanelProfile("portrait", (360, 540), 180),
    ],
)
@pytest.mark.parametrize("with_photo", [True, False])
def test_all_pixels_and_repeatability(assets, profile, with_photo):
    photo = picture(Image.linear_gradient("L").convert("RGB")) if with_photo else None
    content = Content("山间来信", "给明天的你\nGood day", photo)
    result = render(content, SNAPSHOT, profile, assets)
    assert result == render(content, SNAPSHOT, profile, assets)
    assert result.profile == profile
    assert result.template_version == ("photo-v1" if with_photo else "text-v1")
    assert result.frame_size == profile.frame_bytes
    verify_frame(result, profile)
    # 独立按原生坐标读半字节，逐一比对 PNG 可见颜色，避免复用编码器的旋转逻辑。
    w, h = profile.view_size
    with Image.open(BytesIO(result.preview_png)) as png:
        assert png.size == (w, h) and png.mode == "P"
        rgb = png.convert("RGB")
        pixels = rgb.load()
        for y in range(h):
            for x in range(w):
                match profile.rotation:
                    case 0:
                        u, v = x, y
                    case 90:
                        u, v = y, w - 1 - x
                    case 180:
                        u, v = w - 1 - x, h - 1 - y
                    case 270:
                        u, v = h - 1 - y, x
                value = result.frame_bin[v * profile.row_bytes + u // 2]
                color = (value & 15) if u % 2 else (value >> 4)
                assert COLORS[color] == pixels[x, y]


def test_calendar_and_icons():
    assert SNAPSHOT.weekday == "星期四" and SNAPSHOT.progress == "60/366"
    assert Snapshot(date(2025, 1, 1)).progress == "1/365"
    assert Snapshot(date(2024, 12, 31)).progress == "366/366"
    assert SNAPSHOT.label == "正月二十"
    assert replace(SNAPSHOT, solar_term="立春").label == "立春"
    assert replace(SNAPSHOT, solar_term="立春", holiday="春节").label == "春节"
    assert [moon_icon(n) for n in (1, 5, 6, 11, 19, 20, 26)] == [
        "moon_0",
        "moon_0",
        "moon_2",
        "moon_1",
        "moon_1",
        "moon_2",
        "moon_0",
    ]
    assert weather_icon("多云转小雨") == "雨"
    assert weather_icon("") == "未知"
    with pytest.raises(RenderError):
        replace(SNAPSHOT, lunar_day=31)


def test_no_weather_and_title_only(assets):
    snapshot = Snapshot(date(2025, 12, 31))
    result = render(Content("Happy 2026"), snapshot, PANEL_565F, assets)
    assert result.template_version == "text-v1"
    assert (
        result.frame_bin
        != render(
            Content("Happy 2026"), replace(snapshot, temperature_c=0), PANEL_565F, assets
        ).frame_bin
    )


def test_wrap(assets):
    font = ImageFont.truetype(str(assets.font), 20)
    width = font.getbbox("测试")[2]
    assert wrap("测试字\r\n\nX", font, width, 4) == ["测试", "字", "", "X"]
    with pytest.raises(RenderError):
        wrap("测试字", font, width, 1)


@pytest.mark.parametrize(
    "content,field",
    [
        (Content(), "content"),
        (Content("标题" * 100), "title"),
        (Content(text="x\n" * 80), "text"),
        (Content(photo=b""), "photo"),
        (Content(photo=b"not a png"), "photo"),
        (Content(photo=picture(Image.new("RGB", (8, 8)), "GIF")), "photo"),
    ],
)
def test_field_errors(content, field, assets):
    with pytest.raises(RenderError) as error:
        render(content, SNAPSHOT, PANEL_565F, assets)
    assert error.value.field == field


def test_bad_resources(tmp_path):
    with pytest.raises(RenderError) as error:
        render(Content("hi"), SNAPSHOT, PANEL_565F, Assets(tmp_path / "missing.ttf"))
    assert error.value.field == "font"


def test_exif_alpha_and_crop():
    source = Image.new("RGB", (80, 40), "red")
    source.paste("blue", (40, 0, 80, 40))
    exif = Image.Exif()
    exif[274] = 6
    rotated = photo_region(picture(source, "JPEG", exif=exif, quality=100), (20, 40))
    assert rotated.getpixel((10, 5)) == 4 and rotated.getpixel((10, 35)) == 3
    transparent = Image.new("RGBA", (6, 3), (255, 0, 0, 0))
    assert photo_region(picture(transparent), (20, 40)).getextrema() == (1, 1)
    for size in [(600, 200), (200, 600)]:
        image = Image.new("RGB", size, "blue")
        x, y = size[0] // 2, size[1] // 2
        image.paste("red", (x - 50, y - 50, x + 50, y + 50))
        crop = photo_region(picture(image), (100, 100))
        assert crop.getpixel((50, 50)) == 4
        assert crop.getpixel((8, 8)) == 3


def test_photo_limits(monkeypatch):
    with pytest.raises(RenderError, match="5 MB"):
        photo_region(bytes(MAX_BYTES + 1), (2, 2))
    monkeypatch.setattr("app.rendering.photo.MAX_PIXELS", 15)
    with pytest.raises(RenderError, match="像素"):
        photo_region(picture(Image.new("RGB", (4, 4))), (2, 2))


@pytest.mark.parametrize("kind", ["birthday", "anniversary", "custom"])
def test_personal_dates_render_without_keys(assets, monkeypatch, tmp_path, kind):
    monkeypatch.setattr("app.services.calendar._today", lambda: date(2024, 2, 29))
    path = tmp_path / "calendar.local.yml"
    path.write_text(
        f'special_dates:\n  - {{name: 特别的一天, type: {kind}, date: "02-29"}}',
        encoding="utf8",
    )
    service = CalendarService(Settings(tmp_path, calendar_file=path))
    assert service.today().special_type == kind
    assert service.today().label == "特别的一天"
    content = Content("今天", "早安")
    result = service.render_today(content, PANEL_565F, assets)
    verify_frame(result, PANEL_565F)
    ordinary = render(content, Snapshot(date(2024, 2, 29)), PANEL_565F, assets)
    assert result.frame_bin != ordinary.frame_bin
