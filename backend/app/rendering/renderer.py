from .frame import encode
from .layout import CalendarLayout
from .models import Assets, Content, PanelProfile, RenderResult, Snapshot


def render(
    content: Content, snapshot: Snapshot, profile: PanelProfile, assets: Assets
) -> RenderResult:
    """一次合成，同步返回观看方向的 PNG 和原生方向的 BIN，不读时钟或写文件。"""
    layout = CalendarLayout(profile, assets)
    image = layout.compose(content, snapshot)
    version = "photo-v1" if content.photo is not None else "text-v1"
    return encode(image, profile, version)
