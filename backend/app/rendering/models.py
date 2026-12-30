"""绘图输入来自应用层，面板参数由受信任的设备配置提供。"""

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path


class RenderError(ValueError):
    """让调用方能将错误定位到编辑字段、素材或设备配置。"""

    def __init__(self, field: str, message: str):
        self.field = field
        super().__init__(message)


_KNOWN_SIZES = {"5in65f": (600, 448)}


@dataclass(frozen=True)
class PanelProfile:
    """七色 4 bpp 面板。角度为从观看方向转到原生行序的逆时针角度。"""

    model: str
    native_size: tuple[int, int]
    rotation: int

    def __post_init__(self):
        width, height = self.native_size
        if not self.model.strip() or self.rotation not in (0, 90, 180, 270):
            raise RenderError("profile", "需要型号和有效的直角旋转方向")
        if not all(type(n) is int and n > 0 for n in (width, height)) or width % 2:
            raise RenderError("profile", "原生尺寸须为正数，每行须有偶数个像素")
        if self.model in _KNOWN_SIZES and self.native_size != _KNOWN_SIZES[self.model]:
            raise RenderError("profile", "原生尺寸与已知面板型号不匹配")

    @property
    def view_size(self) -> tuple[int, int]:
        return self.native_size[::-1] if self.rotation in (90, 270) else self.native_size

    @property
    def row_bytes(self) -> int:
        return self.native_size[0] // 2

    @property
    def frame_bytes(self) -> int:
        return self.row_bytes * self.native_size[1]


# M1 四角图实测，正对显示面、排线在左时，竖图逆时针旋转 90° 后按原生行序送屏。
PANEL_565F = PanelProfile("5in65f", _KNOWN_SIZES["5in65f"], 90)


@dataclass(frozen=True)
class Content:
    title: str = ""
    text: str = ""
    photo: bytes | None = None


@dataclass(frozen=True)
class Snapshot:
    day: date
    lunar: str = ""
    lunar_day: int | None = None
    holiday: str = ""
    solar_term: str = ""
    weather: str = ""
    temperature_c: int | None = None
    day_status: str = ""
    special_name: str = field(default="", repr=False)
    special_type: str = field(default="", repr=False)

    def __post_init__(self):
        if self.lunar_day is not None and not 1 <= self.lunar_day <= 30:
            raise RenderError("lunar_day", "农历日期应在 1 到 30 之间")

    @property
    def weekday(self) -> str:
        return "星期" + "一二三四五六日"[self.day.weekday()]

    @property
    def label(self) -> str:
        return self.special_name or self.holiday or self.solar_term or self.lunar

    @property
    def progress(self) -> str:
        current = self.day.timetuple().tm_yday
        total = date(self.day.year, 12, 31).timetuple().tm_yday
        return f"{current}/{total}"


@dataclass(frozen=True)
class Assets:
    font: Path
    icons: Path = Path(__file__).resolve().parents[3] / "my-love-project/public/weather"


@dataclass(frozen=True)
class RenderResult:
    preview_png: bytes
    frame_bin: bytes
    crc32: int
    profile: PanelProfile
    template_version: str

    @property
    def frame_size(self) -> int:
        return len(self.frame_bin)
