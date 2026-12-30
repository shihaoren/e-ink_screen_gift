"""沿用旧版照片、图文日历和署名三区，按面板观看尺寸分配空间。"""

from PIL import Image, ImageDraw

from .models import Assets, Content, PanelProfile, RenderError, Snapshot
from .palette import BLACK, blank, quantize
from .photo import photo_region, white_background
from .typography import Box, Typography


def weather_icon(weather: str) -> str:
    # 只返回固定素材名，不把外部天气描述当作文件路径。
    for keywords, icon in (
        ("雪", "雪"),
        ("冰", "冰"),
        ("雨", "雨"),
        ("雾霾", "雾"),
        ("沙尘", "沙"),
        ("云阴", "云"),
        ("晴", "晴"),
    ):
        if any(word in weather for word in keywords):
            return icon
    return "未知"


def moon_icon(day: int) -> str:
    if day <= 5 or day >= 26:
        return "moon_0"
    return "moon_1" if 11 <= day <= 19 else "moon_2"


class CalendarLayout:
    def __init__(self, profile: PanelProfile, assets: Assets):
        self.w, self.h = profile.view_size
        # 两栏共约 28 个基本字宽，同时用画布高度约束日期及页脚字号。
        self.scale = min(self.w / 28, self.h / 37.5)
        if self.w > self.h or self.scale < 8:
            raise RenderError("profile", "该日历模板需要能容纳两栏文字的竖版画布")
        self.assets = assets
        self.image = blank(profile.view_size)
        self.draw = ImageDraw.Draw(self.image)
        self.type = Typography(self.draw, assets.font)
        self.split = round(self.h * 0.55)
        self.footer = round(self.h * 14 / 15)
        self.margin = round(self.w * 0.022)

    def size(self, em: float) -> int:
        return round(self.scale * em)

    def icon(self, name: str, x: int, y: int, side: int) -> None:
        try:
            with Image.open(self.assets.icons / f"{name}.png") as source:
                rgb = white_background(source).resize((side, side), Image.Resampling.LANCZOS)
        except OSError as exc:
            raise RenderError("icons", f"无法读取图标 {name}") from exc
        self.image.paste(quantize(rgb, dither=False), (x, y))

    def message(self, content: Content, box: Box, *, center: bool) -> None:
        left, top, right, bottom = box
        if content.title.strip():
            title_height = self.size(3.0 if center else 2.5)
            title_font = self.type.font(self.size(1.6 if center else 0.95))
            if not content.text.strip():
                self.type.line(content.title, box, title_font, "title")
                return
            self.type.line(
                content.title,
                (left, top, right, top + title_height),
                title_font,
                "title",
                center=center,
            )
            top += title_height
            self.draw.line((left, top, right - 1, top), BLACK, width=max(1, self.size(0.12)))
            top += self.size(0.5)
        self.type.paragraph(
            content.text,
            (left, top, right, bottom),
            self.size(1.5 if center else 1.25),
            center=center,
        )

    def conditions(self, snapshot: Snapshot, box: Box) -> None:
        left, top, right, bottom = box
        side = min(self.size(2.5), bottom - top)
        gap = self.size(0.5)
        names = [weather_icon(snapshot.weather)]
        if snapshot.lunar_day is not None:
            names.append(moon_icon(snapshot.lunar_day))
        temperature = ""
        font = self.type.font(self.size(1.2))
        if snapshot.temperature_c is not None:
            temperature = f"{snapshot.temperature_c}°C"
        text_width = round(font.getlength(temperature)) + gap if temperature else 0
        width = len(names) * (side + gap) - gap + text_width
        if width > right - left:
            raise RenderError("temperature_c", "天气信息超出显示区域")
        x = left + (right - left - width) // 2
        for name in names:
            self.icon(name, x, (top + bottom - side) // 2, side)
            x += side + gap
        if temperature:
            self.type.line(
                temperature, (x, top, right, bottom), font, "temperature_c", center=False
            )

    def date_number(self, snapshot: Snapshot, box: Box) -> None:
        left, top, right, bottom = box
        middle = left + round((right - left) * 0.31)
        month = f"{snapshot.day.month}月"
        self.type.line(
            month,
            (left, top + (bottom - top) // 3, middle, bottom),
            self.type.font(self.size(1.55)),
            "month",
        )
        self.type.line(
            f"{snapshot.day.day:02}",
            (middle, top, right, bottom),
            self.type.font(self.size(6.25)),
            "day",
        )

    def calendar(self, snapshot: Snapshot, left: int, *, wide: bool) -> None:
        top, bottom = self.split, self.footer
        right = self.w - self.margin
        if wide:
            self.date_number(snapshot, (left, top, self.w // 2, bottom))
            left = self.w // 2 + self.margin
        height = bottom - top
        end = top + round(height * (0.5 if wide else 0.26))
        self.conditions(snapshot, (left, top, right, end))
        details = top + round(height * (0.5 if wide else 0.71))
        if not wide:
            self.date_number(snapshot, (left, end, right, details))
        mid = (details + bottom) // 2 if snapshot.label else bottom
        self.type.line(
            snapshot.weekday,
            (left, details, right, mid),
            self.type.font(self.size(1.25)),
            "weekday",
        )
        if snapshot.label:
            # 特殊日期只替换附加文字，天气、月相和用户图文保持不变。
            label_font = self.type.font(self.size(1.12))
            icon = {"birthday": "生日", "anniversary": "烟花"}.get(snapshot.special_type)
            if icon and snapshot.special_name:
                side = min(self.size(1.5), bottom - mid)
                gap = self.size(0.3)
                width = round(label_font.getlength(snapshot.label))
                start = left + (right - left - side - gap - width) // 2
                if start >= left:
                    self.icon(icon, start, (mid + bottom - side) // 2, side)
                    left = start + side + gap
                    right = min(right, left + width + 1)
            self.type.line(
                snapshot.label,
                (left, mid, right, bottom),
                label_font,
                "calendar",
            )

    def signature(self, snapshot: Snapshot) -> None:
        text = f"©Jimmy  {snapshot.progress}"
        font = self.type.font(self.size(1.2))
        side = self.size(1.85)
        gap = self.size(0.3)
        left = (self.w - side - gap - round(font.getlength(text))) // 2
        self.icon("日历", left, (self.footer + self.h - side) // 2, side)
        self.type.line(
            text, (left + side + gap, self.footer, self.w, self.h), font, "progress", center=False
        )

    def compose(self, content: Content, snapshot: Snapshot) -> Image.Image:
        margin = self.margin
        if content.photo is not None:
            self.image.paste(photo_region(content.photo, (self.w, self.split)), (0, 0))
            divide = round(self.w * 0.53)
            self.message(content, (margin, self.split, divide - margin, self.footer), center=False)
            self.calendar(snapshot, divide + margin, wide=False)
        else:
            if not content.title.strip() and not content.text.strip():
                raise RenderError("content", "请至少提供照片、标题或正文中的一项")
            self.message(
                content, (2 * margin, margin, self.w - 2 * margin, self.split), center=True
            )
            self.calendar(snapshot, margin, wide=True)
        self.signature(snapshot)
        return self.image
