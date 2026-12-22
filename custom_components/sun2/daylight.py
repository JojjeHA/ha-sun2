"""Measure light and darkness across local calendar boundaries."""

from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from functools import cache
from math import isfinite

from astral import Depression, Observer
from astral.sun import (
    SUN_APPARENT_RADIUS,
    adjust_to_horizon,
    adjust_to_obscuring_feature,
    elevation,
    refraction_at_zenith,
)

Height = float | tuple[float, float]


def _threshold(height: Height, depression: float | str = SUN_APPARENT_RADIUS) -> float:
    """Use Astral's transit horizon, including refraction exactly once."""
    adjustment = (
        adjust_to_obscuring_feature(height)
        if isinstance(height, tuple)
        else adjust_to_horizon(height)
    )
    if isinstance(depression, str):
        depression = Depression[depression.upper()].value
    depression += adjustment
    limit = -depression - refraction_at_zenith(90 + depression)
    if not isfinite(limit):
        raise ValueError("Invalid solar horizon")
    return limit


def _extremum(angle: Callable[[int], float], lo: int, hi: int, peak: bool) -> int:
    """Find a turn in solar elevation to Astral's one-second resolution."""
    while hi - lo > 3:
        third = (hi - lo) // 3
        if (angle(lo + third) < angle(hi - third)) == peak:
            lo += third
        else:
            hi -= third
    return (max if peak else min)(range(lo, hi + 1), key=angle)


def daylight_hours(
    day: date,
    zone: tzinfo,
    observer: Observer,
    east: Height,
    west: Height,
    sunrise: datetime | None,
    sunset: datetime | None,
    *,
    depression: float | str = SUN_APPARENT_RADIUS,
    night: bool = False,
) -> float | None:
    """Sum light from midnight to midnight, or darkness from noon to noon."""
    boundary = time(12) if night else time()
    start = datetime.combine(day, boundary, zone).astimezone(UTC)
    finish = datetime.combine(day + timedelta(days=1), boundary, zone).astimezone(UTC)
    seconds = int((finish - start).total_seconds())
    if seconds <= 0:
        return None

    @cache
    def angle(t: int) -> float:
        value = elevation(observer, start + timedelta(seconds=t), with_refraction=False)
        if not isfinite(value):
            raise ValueError("Invalid solar elevation")
        return value

    rising, setting = _threshold(east, depression), _threshold(west, depression)
    # Preserve ordinary Astral event durations only if the local boundaries
    # are in the opposite phase. Otherwise an additional light or darkness
    # interval may cross one of the boundaries.
    if night and (
        sunrise is not None
        and sunset is not None
        and start <= sunset < sunrise < finish
        and min(angle(0), angle(seconds)) > max(rising, setting)
    ):
        return (sunrise - sunset).total_seconds() / 3600
    if not night and (
        sunrise is not None
        and sunset is not None
        and start <= sunrise < sunset < finish
        and max(angle(0), angle(seconds)) < min(rising, setting)
    ):
        return (sunset - sunrise).total_seconds() / 3600

    # Pad the scan so a short night or day near either boundary is detected.
    # Refine the extrema before looking for crossings on each monotone arc.
    step = 3 * 3600
    bounds = {0, seconds}
    for t in range(0, seconds + step, step):
        a, b, c = angle(t - step), angle(t), angle(t + step)
        if a <= b >= c or a >= b <= c:
            turn = _extremum(angle, t - step, t + step, b >= max(a, c))
            if 0 < turn < seconds:
                bounds.add(turn)

    total = 0
    points = sorted(bounds)
    for left, right in zip(points, points[1:]):
        limit = rising if angle(left) < angle(right) else setting
        lit = angle(left) >= limit
        if lit == (angle(right) >= limit):
            if lit:
                total += right - left
            continue
        lo, hi = left, right
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if (angle(mid) >= limit) == lit:
                lo = mid
            else:
                hi = mid
        total += hi - left if lit else right - hi
    return (seconds - total if night else total) / 3600
