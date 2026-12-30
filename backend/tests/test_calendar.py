import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services import calendar, juhe
from app.services.calendar import CalendarService
from app.services.calendar_config import CalendarConfigError, load_calendar_config

DAY = date(2024, 2, 29)
EVENTS = """
city: "苏州"
special_dates:
  - {type: birthday, name: 生日快乐, date: "02-29"}
  - {type: anniversary, name: 纪念日, date: "02-29"}
  - {type: custom, name: 特别的一天, date: 2024-02-29}
"""


@pytest.fixture(autouse=True)
def fixed_day(monkeypatch):
    monkeypatch.setattr(calendar, "_today", lambda: DAY)
    monkeypatch.setattr(juhe, "HTTPSConnection", lambda *a, **kw: pytest.fail("意外的网络请求"))


@pytest.fixture
def settings(tmp_path):
    path = tmp_path / "calendar.local.yml"
    path.write_text(EVENTS, encoding="utf8")
    return Settings(
        tmp_path, juhe_weather_key="test-W+&", juhe_calendar_key="test-C?=", calendar_file=path
    )


def test_env_and_blank_keys(monkeypatch, tmp_path):
    monkeypatch.setenv("INK_JUHE_WEATHER_KEY", "  test-W  ")
    monkeypatch.setenv("INK_JUHE_CALENDAR_KEY", " test-C ")
    cfg = Settings.from_env()
    assert (cfg.juhe_weather_key, cfg.juhe_calendar_key) == ("test-W", "test-C")
    assert "test-W" not in repr(cfg) and "test-C" not in repr(cfg)
    path = tmp_path / "dates.yml"
    path.write_text(EVENTS, encoding="utf-8")
    snapshot = CalendarService(Settings(tmp_path, calendar_file=path)).today()
    assert snapshot.label == "特别的一天"
    assert snapshot.temperature_c is None and snapshot.weather == ""
    assert snapshot.special_name not in repr(snapshot)
    assert juhe.get_weather("unused", "") is None
    assert juhe.get_day("unused", date(2020, 12, 31)) is None


def test_annual_exact_and_leap(settings):
    cfg = load_calendar_config(settings.calendar_file)
    assert cfg.city == "苏州"
    assert cfg.match(DAY).kind == "custom"
    assert cfg.match(date(2028, 2, 29)).kind == "birthday"
    assert cfg.match(date(2025, 2, 28)) is None
    assert cfg.match(date(2025, 3, 1)) is None
    assert load_calendar_config(settings.data_dir / "absent").events == ()


@pytest.mark.parametrize(
    "source",
    [
        "key: private-marker",
        "city: [private-marker]",
        "special_dates: [{name: private-marker, type: custom, date: '03-10'}]",
        "special_dates: [{name: x, type: birthday, date: '02-30'}]",
        "special_dates: [{name: x, type: wrong, date: '03-10'}]",
        "special_dates: !!python/object/apply:print ['private-marker']",
        "special_dates: [private-marker",
    ],
)
def test_reject_bad_config_without_disclosure(source, settings, caplog):
    settings.calendar_file.write_text(source, encoding="utf8")
    with pytest.raises(CalendarConfigError) as exc:
        load_calendar_config(settings.calendar_file)
    assert "private-marker" not in str(exc.value)
    snapshot = CalendarService(
        Settings(settings.data_dir, calendar_file=settings.calendar_file)
    ).today()
    assert snapshot.day == DAY
    assert "private-marker" not in caplog.text


class StubConnection:
    def __init__(self, host, timeout):
        assert host == "apis.juhe.cn" and 0 < timeout <= 5
        self.status = 200

    def set_debuglevel(self, level):
        assert level == 0

    def close(self):
        pass

    def getresponse(self):
        return self


def test_request_contract_and_priority(monkeypatch, settings, caplog):
    calls = []

    class Juhe(StubConnection):
        def request(self, method, path, body, headers):
            assert headers["Content-Type"] == "application/x-www-form-urlencoded"
            calls.append(method)
            if method == "POST":
                assert path == "/simpleWeather/query"
                assert parse_qs(body) == {"city": ["苏州"], "key": ["test-W+&"]}
                self.result = {"realtime": {"info": "阴", "temperature": "4"}}
            else:
                assert method == "GET" and body is None
                url = urlsplit(path)
                assert url.path == "/fapig/calendar/day"
                assert parse_qs(url.query) == {
                    "key": ["test-C?="],
                    "detail": ["1"],
                    "date": ["2024-02-29"],
                }
                self.result = {
                    "date": DAY.isoformat(),
                    "lMonth": "三",
                    "lDate": "廿八",
                    "lunarDate": "28",
                    "term": "节气",
                    "value": "节日",
                    "status": "2",
                }

        def read(self, size):
            return json.dumps({"error_code": 0, "result": self.result}).encode()

    monkeypatch.setattr(juhe, "HTTPSConnection", Juhe)
    with TestClient(create_app(settings)) as client:
        assert not calls
        service = client.app.state.calendar
        with ThreadPoolExecutor(4) as pool:
            snapshots = list(pool.map(lambda _: service.today(), range(8)))
    assert calls == ["GET", "POST"]
    assert all(item == snapshots[0] for item in snapshots)
    s = snapshots[0]
    assert (s.lunar, s.lunar_day, s.holiday, s.solar_term) == ("三月廿八", 28, "节日", "节气")
    assert (s.weather, s.temperature_c, s.day_status) == ("阴", 4, "工作日")
    assert s.label == "特别的一天"
    assert not any(word in caplog.text for word in ("test-W", "test-C", "特别的一天"))


@pytest.mark.parametrize(
    "value,expected", [("", None), (None, None), ("-8", -8), ("0", 0), ("4.3", 4)]
)
def test_optional_temperature(value, expected, monkeypatch):
    monkeypatch.setattr(
        juhe, "_request", lambda *args: {"realtime": {"info": "晴", "temperature": value}}
    )
    assert juhe.get_weather("test", "123") == juhe.Weather("晴", expected)


def test_incomplete_calendar(monkeypatch):
    raw = {"date": DAY.isoformat(), "desc": "母亲节", "lunarDate": "31", "statusDesc": "周末"}
    monkeypatch.setattr(juhe, "_request", lambda *args: raw)
    result = juhe.get_day("test", DAY)
    assert result == juhe.DayInfo("母亲节", "", "", None, "周末")
    assert juhe.get_day("test", date(2025, 1, 1)) is None


@pytest.mark.parametrize("failure", ["timeout", "redirect", "broken", "api", "oversize"])
def test_provider_errors_do_not_leak(failure, monkeypatch, settings, caplog):
    class Failing(StubConnection):
        def request(self, method, path, body, headers):
            if failure == "timeout":
                raise TimeoutError(path + str(body))
            if failure == "redirect":
                self.status = 302

        def read(self, size):
            assert failure != "redirect"
            if failure == "api":
                return b'{"error_code": 101, "reason": "test-C"}'
            return b"x" * size if failure == "oversize" else b"test-W"

    monkeypatch.setattr(juhe, "HTTPSConnection", Failing)
    s = CalendarService(settings).today()
    assert s.label == "特别的一天" and not s.weather and not s.lunar
    assert "test-W" not in caplog.text and "test-C" not in caplog.text


def test_independent_retry_cache_and_rollover(settings, monkeypatch):
    calls = []
    now = 100
    monkeypatch.setattr(calendar, "monotonic", lambda: now)

    def request(method, path, fields):
        calls.append(method)
        if method == "POST":
            return {"realtime": {"info": "多云", "temperature": "0"}}
        if calls.count("GET") == 1:
            return None
        return {"date": fields["date"], "value": "节日"}

    monkeypatch.setattr(juhe, "_request", request)
    service = CalendarService(settings)
    assert service.today().temperature_c == 0
    now += 59
    assert not service.today().holiday
    assert calls == ["GET", "POST"]
    now += 1
    assert service.today().holiday == "节日"
    now += 1740
    service.today()
    assert calls == ["GET", "POST", "GET", "POST"]
    monkeypatch.setattr(calendar, "_today", lambda: date(2024, 3, 1))
    assert service.today().label == "节日"
    assert calls[-2:] == ["GET", "POST"]
