"""本机城市和公历特殊日期。错误消息不包含输入值或 YAML 原文。"""

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml


class CalendarConfigError(ValueError):
    pass


@dataclass(frozen=True, repr=False)
class SpecialDate:
    name: str
    kind: str
    when: str


@dataclass(frozen=True, repr=False)
class CalendarConfig:
    city: str = ""
    events: tuple[SpecialDate, ...] = ()

    def match(self, day: date) -> SpecialDate | None:
        iso = day.isoformat()
        for key in (iso, iso[5:]):
            for event in self.events:
                if event.when == key:
                    return event
        return None


def _event(item: object, index: int) -> SpecialDate:
    field = f"special_dates[{index}]"
    if not isinstance(item, dict) or set(item) != {"name", "type", "date"}:
        raise CalendarConfigError(f"{field} 仅允许且需要 name、type、date")
    name, kind, when = item["name"], item["type"], item["date"]
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 8 or not name.isprintable():
        raise CalendarConfigError(f"{field}.name 请填写 1–8 个可显示字符")
    if kind not in ("birthday", "anniversary", "custom"):
        raise CalendarConfigError(f"{field}.type 不支持")
    if type(when) is date:  # YAML 可将未加引号的完整日期解析为 date。
        when = when.isoformat()
    if not isinstance(when, str) or not re.fullmatch(r"(?:[0-9]{4}-)?[0-9]{2}-[0-9]{2}", when):
        raise CalendarConfigError(f"{field}.date 应为 MM-DD 或 YYYY-MM-DD")
    try:
        date.fromisoformat("2000-" + when if len(when) == 5 else when)
    except ValueError:
        raise CalendarConfigError(f"{field}.date 日期无效") from None
    return SpecialDate(name.strip(), kind, when)


def load_calendar_config(path: Path) -> CalendarConfig:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return CalendarConfig()
    except (OSError, ValueError, yaml.YAMLError, RecursionError):
        raise CalendarConfigError("calendar.local.yml 无法读取或格式错误") from None
    if raw is None:
        return CalendarConfig()
    if not isinstance(raw, dict) or set(raw) - {"city", "special_dates"}:
        raise CalendarConfigError("配置仅允许 city 和 special_dates")
    city = raw.get("city", "")
    if type(city) is int and city > 0:
        city = str(city)
    if not isinstance(city, str) or len(city) > 64 or not city.isprintable():
        raise CalendarConfigError("city 应为城市名或城市 ID")
    entries = raw.get("special_dates", [])
    if not isinstance(entries, list):
        raise CalendarConfigError("special_dates 应为列表")
    return CalendarConfig(city.strip(), tuple(_event(item, i) for i, item in enumerate(entries, 1)))
