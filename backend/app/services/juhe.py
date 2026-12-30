"""固定 HTTPS 主机。禁用重定向，不记录带密钥的 URL、响应和底层异常。"""

import json
import re
from contextlib import closing
from dataclasses import dataclass
from datetime import date
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urlencode

_HOST = "apis.juhe.cn"
_MAX_RESPONSE = 128 * 1024


def _request(method: str, path: str, fields: dict[str, str]) -> dict | None:
    encoded = urlencode(fields, encoding="utf-8")
    body = encoded if method == "POST" else None
    if method == "GET":
        path += "?" + encoded
    try:
        with closing(HTTPSConnection(_HOST, timeout=5)) as connection:
            connection.set_debuglevel(0)
            connection.request(
                method,
                path,
                body=body,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            response = connection.getresponse()
            if response.status != 200:
                return None
            data = response.read(_MAX_RESPONSE + 1)
            if len(data) > _MAX_RESPONSE:
                return None
            payload = json.loads(data)
    except (HTTPException, OSError, ValueError, RecursionError):
        return None
    if not isinstance(payload, dict) or payload.get("error_code") != 0:
        return None
    result = payload.get("result")
    return result if isinstance(result, dict) else None


def _text(value: object, limit: int = 8) -> str:
    if not isinstance(value, str):
        return ""
    value = value.strip()
    return value if value.isprintable() and len(value) <= limit else ""


@dataclass(frozen=True)
class Weather:
    info: str
    temperature_c: int | None


def get_weather(key: str, city: str) -> Weather | None:
    if not key or not city:
        return None
    result = _request("POST", "/simpleWeather/query", {"city": city, "key": key})
    current = result.get("realtime") if result else None
    if not isinstance(current, dict):
        return None
    info = _text(current.get("info"), 32)
    raw = str(current.get("temperature", "")).strip()
    temperature = None
    if re.fullmatch(r"[+-]?[0-9]{1,2}(?:\.[0-9]+)?", raw):
        temperature = round(float(raw))
    if not info and temperature is None:
        return None
    return Weather(info, temperature)


@dataclass(frozen=True)
class DayInfo:
    holiday: str
    solar_term: str
    lunar: str
    lunar_day: int | None
    status: str


def get_day(key: str, day: date) -> DayInfo | None:
    if not key or day.year < 2021:
        return None
    result = _request(
        "GET", "/fapig/calendar/day", {"date": day.isoformat(), "detail": "1", "key": key}
    )
    if not result or result.get("date") != day.isoformat():
        return None
    lunar_number = str(result.get("lunarDate", "")).strip()
    number = int(lunar_number) if re.fullmatch(r"[0-9]{1,2}", lunar_number) else 0
    month = _text(result.get("lMonth"), 4).removesuffix("月")
    lunar_date = _text(result.get("lDate"), 3)
    status = {"1": "节假日", "2": "工作日"}.get(str(result.get("status")))
    return DayInfo(
        holiday=_text(result.get("value")) or _text(result.get("desc")),
        solar_term=_text(result.get("term")),
        lunar=f"{month}月{lunar_date}" if month and lunar_date else "",
        lunar_day=number if 1 <= number <= 30 else None,
        status=status or _text(result.get("statusDesc")),
    )
