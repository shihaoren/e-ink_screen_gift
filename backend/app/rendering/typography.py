"""按可见像素边界排版，超出区域时将具体字段返回给编辑器。"""

from pathlib import Path

from PIL import ImageDraw, ImageFont

from .models import RenderError
from .palette import BLACK

Box = tuple[int, int, int, int]
Font = ImageFont.FreeTypeFont


class Typography:
    def __init__(self, draw: ImageDraw.ImageDraw, path: Path):
        self.draw = draw
        self.path = path
        self.fonts: dict[int, Font] = {}

    def font(self, size: int) -> Font:
        if size not in self.fonts:
            try:
                self.fonts[size] = ImageFont.truetype(str(self.path), size)
            except OSError as exc:
                raise RenderError("font", "无法加载指定的中文字体") from exc
        return self.fonts[size]

    def line(self, text: str, box: Box, font: Font, field: str, *, center: bool = True) -> None:
        if not text.strip():
            return
        if len(text) > 256 or "\n" in text or "\r" in text:
            raise RenderError(field, "该内容需要放在一行内")
        left, top, right, bottom = box
        x0, y0, x1, y1 = font.getbbox(text)
        dx = right - left - (x1 - x0)
        dy = bottom - top - (y1 - y0)
        if dx < 0 or dy < 0:
            raise RenderError(field, "文字超出显示区域，请缩短内容")
        x = left + (dx // 2 if center else 0) - x0
        self.draw.text((x, top + dy // 2 - y0), text, fill=BLACK, font=font)

    def paragraph(self, text: str, box: Box, size: int, *, center: bool) -> None:
        if not text.strip():
            return
        left, top, right, bottom = box
        font = self.font(size)
        advance = round(size * 1.5)
        count = (bottom - top) // advance
        lines = wrap(text, font, right - left, count)
        y = top + (bottom - top - len(lines) * advance) // 2
        for line in lines:
            self.line(line, (left, y, right, y + advance), font, "text", center=center)
            y += advance


def wrap(text: str, font: Font, width: int, max_lines: int) -> list[str]:
    """保留显式换行，同时限制极长输入和不可见字符造成的测量开销。"""
    if len(text) > 2048:
        raise RenderError("text", "正文过长，请缩短内容")
    lines: list[str] = []
    for paragraph in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = ""
        for char in paragraph:
            left, _, right, _ = font.getbbox(line + char)
            if right - left > width:
                if not line or len(lines) + 1 >= max_lines:
                    raise RenderError("text", "正文超出显示区域，请缩短内容")
                lines.append(line)
                line = ""
            line += char
        lines.append(line)
        if len(lines) > max_lines:
            raise RenderError("text", "正文超出显示区域，请缩短内容")
    return lines
