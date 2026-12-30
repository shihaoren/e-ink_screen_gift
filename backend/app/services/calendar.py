"""按需合成当天的绘图快照。每个后端进程复用一个 CalendarService。"""

import logging
from datetime import date, datetime, timedelta, timezone
from threading import Lock
from time import monotonic

from ..config import Settings
from ..rendering import Assets, Content, PanelProfile, RenderResult, Snapshot, render
from . import juhe
from .calendar_config import CalendarConfig, CalendarConfigError, load_calendar_config

_CHINA = timezone(timedelta(hours=8))
_WEATHER_TTL = 30 * 60
_RETRY = 60


def _today() -> date:
    return datetime.now(_CHINA).date()


class CalendarService:
    def __init__(self, settings: Settings):
        self._settings = settings
        try:
            self._config = load_calendar_config(settings.calendar_file)
        except CalendarConfigError as error:
            logging.getLogger(__name__).warning("本机日历配置未启用，%s", error)
            self._config = CalendarConfig()
        self._lock = Lock()
        self._date: date | None = None
        self._calendar: juhe.DayInfo | None = None
        self._calendar_retry = 0.0
        self._weather: juhe.Weather | None = None
        self._weather_until = 0.0

    def today(self) -> Snapshot:
        # 单台相框固定一个城市，配置变更时随服务重启清空缓存。
        with self._lock:
            day = _today()
            if day != self._date:
                self._date = day
                self._calendar = self._weather = None
                self._calendar_retry = self._weather_until = 0.0
            if self._calendar is None and monotonic() >= self._calendar_retry:
                self._calendar = juhe.get_day(self._settings.juhe_calendar_key, day)
                self._calendar_retry = monotonic() + _RETRY
            if monotonic() >= self._weather_until:
                self._weather = juhe.get_weather(self._settings.juhe_weather_key, self._config.city)
                self._weather_until = monotonic() + (_WEATHER_TTL if self._weather else _RETRY)
            event = self._config.match(day)
            info, weather = self._calendar, self._weather
            return Snapshot(
                day=day,
                holiday=info.holiday if info else "",
                solar_term=info.solar_term if info else "",
                lunar=info.lunar if info else "",
                lunar_day=info.lunar_day if info else None,
                day_status=info.status if info else "",
                weather=weather.info if weather else "",
                temperature_c=weather.temperature_c if weather else None,
                special_name=event.name if event else "",
                special_type=event.kind if event else "",
            )

    def render_today(self, content: Content, profile: PanelProfile, assets: Assets) -> RenderResult:
        return render(content, self.today(), profile, assets)
