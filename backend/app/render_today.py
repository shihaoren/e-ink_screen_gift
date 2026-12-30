"""生成一份本机预览，不发布、不连接设备。"""

import argparse
from pathlib import Path

from .config import Settings
from .rendering import PANEL_565F, Assets, Content, RenderError, verify_frame
from .services.calendar import CalendarService


def main() -> None:
    parser = argparse.ArgumentParser(description="生成当日七色日历预览")
    parser.add_argument("--font", type=Path, required=True, help="本机中文字体路径")
    args = parser.parse_args()
    settings = Settings.from_env()
    service = CalendarService(settings)
    try:
        result = service.render_today(
            Content(title="今日寄语", text="愿今天也有好心情。"), PANEL_565F, Assets(args.font)
        )
        verify_frame(result, PANEL_565F)
    except RenderError as exc:
        parser.error(f"{exc.field} {exc}")
    output = settings.data_dir / "render-demo"
    output.mkdir(parents=True, exist_ok=True)
    (output / "today.png").write_bytes(result.preview_png)
    (output / "today.bin").write_bytes(result.frame_bin)
    print(f"已生成 today.png 和 today.bin，帧长 {result.frame_size} 字节。")


if __name__ == "__main__":
    main()
