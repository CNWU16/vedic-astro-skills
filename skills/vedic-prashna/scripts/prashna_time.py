#!/usr/bin/env python3
"""Second-precise time handling for the isolated Prashna stacks.

提问时刻（含秒、微秒）整个传给共享 engine：engine 只本地化一次，D1、各分盘、SAV、
Dasha 等全部出自同一个计算瞬间。本模块不再自己按秒补算一部分字段——那种做法让同一张
盘混用整分与秒级两个瞬间（2026-10-21 起六分盘表约 5% 的盘因此被隐藏）。
本模块只负责解析输入、秒级显示与 JD 换算。
"""
from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import copy

import pytz

import engine
from format_prashna_standard import SIGNS, _shadvarga_signs


DATETIME_FORMATS = (
    "%Y-%m-%d %H:%M:%S.%f",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
)

# 带 UTC 偏移的写法＝确定的瞬间（起盘产物元信息「脚本时刻」），重复的一小时靠偏移分清第几次。
INSTANT_FORMATS = tuple(fmt + "%z" for fmt in DATETIME_FORMATS)


def parse_local_datetime(value: str, timezone: str) -> datetime:
    """Parse a wall-clock time without discarding seconds or microseconds."""
    zone = ZoneInfo(timezone)
    if value.strip().lower() == "now":
        return datetime.now(zone)

    for fmt in INSTANT_FORMATS:
        try:
            known = datetime.strptime(value, fmt)
        except ValueError:
            continue
        local = known.astimezone(zone)
        if local.replace(tzinfo=None) != known.replace(tzinfo=None):
            raise ValueError(f"--datetime 的 UTC 偏移与 {timezone} 在这一时刻的偏移不一致")
        return local

    for fmt in DATETIME_FORMATS:
        try:
            naive = datetime.strptime(value, fmt)
            # Validate ambiguous/nonexistent local times with the same strict
            # policy used by the shared engine.
            pytz.timezone(timezone).localize(naive, is_dst=None)
            return naive.replace(tzinfo=zone)
        except ValueError:
            continue
    raise ValueError(
        '--datetime must be "YYYY-MM-DD HH:MM[:SS[.ffffff]][+HH:MM]" or "now"'
    )


def instant_text(dt_local: datetime) -> str:
    """确定瞬间的文字写法（钟表时间带 UTC 偏移），后续脚本的 --datetime 照抄。"""
    return dt_local.isoformat(sep=" ")


def shift_seconds(dt_local: datetime, seconds: float) -> datetime:
    """按绝对时间前后移动：钟表时间加减跨夏令时切换会落到不存在的时刻，或丢掉“第几次”。"""
    return (dt_local.astimezone(pytz.utc) + timedelta(seconds=seconds)).astimezone(dt_local.tzinfo)


def _seconds(dt_local: datetime) -> float:
    return dt_local.second + dt_local.microsecond / 1_000_000


def _fold(dt_local: datetime):
    """带时区的已知瞬间传 fold（夏令时回拨时消歧）；无时区的手填时刻不传，歧义照旧报错。"""
    return dt_local.fold if dt_local.tzinfo is not None else None


def local_datetime_to_jd(dt_local: datetime, timezone: str) -> float:
    """Convert a local aware/naive datetime to Julian day with full precision."""
    instant = engine.local_instant(
        dt_local.year, dt_local.month, dt_local.day, dt_local.hour, dt_local.minute,
        timezone, _seconds(dt_local), fold=_fold(dt_local),
    )
    return engine.instant_to_jd(instant)


def format_wall_time(dt_local: datetime) -> str:
    """Render seconds and retain supplied fractional precision."""
    base = dt_local.strftime("%H:%M:%S")
    if not dt_local.microsecond:
        return base
    fraction = f"{dt_local.microsecond:06d}".rstrip("0")
    return f"{base}.{fraction}"


def datetime_slug(dt_local: datetime) -> str:
    """Stable directory timestamp; one-second resolution prevents collisions."""
    return dt_local.strftime("%Y%m%d_%H%M%S")


def _format_degree(longitude: float) -> str:
    degree = longitude % 30.0
    whole = int(degree)
    minute_float = (degree - whole) * 60.0
    minute = int(minute_float)
    second = (minute_float - minute) * 60.0
    return f"{whole}°{minute:02d}'{second:04.1f}\""


# —— Arudha：同一上升星座内的又一个问题（Prasna Marga VIII.29、II.7–11；judgment-rubric.md §14.1）——
# PM II.7–9 方位圈：Mesha、Vrishabha 东；Mithuna 东南；Karkataka、Simha 南；Kanya 西南；Thula、Vrischika 西；Dhanus 西北；
# Makara、Kumbha 北；Meena 东北。八方位各 45°：双体座各占一整个方位，其余各占半个（Raman 注）。文字点选＝16 格、每格 22.5°，
# 从东起按星座顺序排，提问人只报格号，不看对应星座。
ARUDHA_SLOTS = ("Aries", "Taurus", "Gemini", "Gemini", "Cancer", "Leo", "Virgo", "Virgo",
                "Libra", "Scorpio", "Sagittarius", "Sagittarius", "Capricorn", "Aquarius", "Pisces", "Pisces")


def apply_arudha(chart: dict, sign: str) -> dict:
    """本题第 1 宫取 Arudha（PM VIII.29 十二宫之事从 Lagna 或 Arudha 读；VIII.35 前文所说 Lagna 皆可作 Arudha）。
    度数取提问时刻的上升度数（Arudha Sphuta：Arudha 星座加上升度数，PM "Arudha Position"）。只换参照：各星落宫、宫主、
    照射所及之宫、上升的分盘位置按 Arudha Sphuta 重算；行星经度、尊贵度、燃烧、月相不变。提问时刻的上升另存 udaya_lagna。"""
    c = copy.deepcopy(chart)
    si = SIGNS.index(sign)
    up = c["lagna"]
    lon = si * 30.0 + up["degree"]
    c["udaya_lagna"] = {k: up[k] for k in ("sign", "sign_idx", "degree", "longitude", "deg_str")}
    c["lagna"] = {**up, "longitude": lon, "sign": sign, "sign_idx": si, "nakshatra": engine.get_nakshatra(lon), "house": 1}
    for p in c["planets"].values():
        p["house"] = engine.get_house(p["sign_idx"], si)
    lords = engine.calc_house_lords(si)
    for info in lords.values():
        if info["lord"] in c["planets"]:
            info["lord_house"] = c["planets"][info["lord"]]["house"]
    c["house_lords"] = lords
    c["graha_drishti"] = engine.calc_graha_drishti(c["planets"])
    vargas = _shadvarga_signs(sign, up["degree"])
    divisional = c.setdefault("divisional_charts", {})
    for key, n in (("D3", 3), ("D9", 9), ("D12", 12), ("D30", 30)):
        divisional.setdefault(key, {})["Lagna"] = {
            "sign": vargas[key], "sign_idx": SIGNS.index(vargas[key]), "degree": round((lon * n) % 30, 4)}
    c["arudha"] = {"sign": sign, "udaya": up["sign"]}
    return c


def calculate_prashna_chart(
    dt_local: datetime,
    latitude: float,
    longitude: float,
    timezone: str,
    arudha: str | None = None,
) -> dict:
    """Return the shared chart computed at the exact (second-precise) question instant.
    arudha：起盘产物元信息写了 Arudha 时照抄，本题第 1 宫换成它（apply_arudha）。"""
    chart = engine.calculate_full_chart(
        dt_local.year,
        dt_local.month,
        dt_local.day,
        dt_local.hour,
        dt_local.minute,
        latitude,
        longitude,
        timezone,
        second=_seconds(dt_local),
        fold=_fold(dt_local),
    )
    # 只改显示：Prashna 宫表按秒显示度数；经度本身就是 engine 的同一瞬间结果。
    chart["lagna"]["deg_str"] = _format_degree(chart["lagna"]["longitude"])
    for record in chart["planets"].values():
        record["deg_str"] = _format_degree(record["longitude"])
    chart["prashna_input_precision"] = {
        "datetime": dt_local.isoformat(),
        "seconds_preserved": True,
    }
    return apply_arudha(chart, arudha) if arudha else chart
