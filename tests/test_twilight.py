"""Regression tests for the twilight and night duration sensors."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import homeassistant  # noqa: F401 - initialise HA before importing Sun2
import pytest
from astral import LocationInfo
from astral.location import Location
from astral.sun import elevation, refraction_at_zenith

from custom_components.sun2.daylight import daylight_hours
from custom_components.sun2.helpers import (
    AstralData,
    LocData,
    ObsElvs,
    Sun2EntityParams,
)
from custom_components.sun2.sensor import Sun2PeriodOfTimeSensor

ZONE = ZoneInfo("Europe/Stockholm")
DAY = timedelta(days=1)
PERIODS = (
    "daylight",
    "civil_daylight",
    "nautical_daylight",
    "astronomical_daylight",
    "night",
    "civil_night",
    "nautical_night",
    "astronomical_night",
)


class PeriodSensor(Sun2PeriodOfTimeSensor):
    _log_name = "Test Sun2 period"


def make_sensor(key, lat=57.92, lon=12.06):
    loc = Location(LocationInfo("Test", "SE", ZONE.key, lat, lon))
    params = Sun2EntityParams(False, {}, AstralData(LocData(loc, ZONE), ObsElvs(0, 0)))
    return PeriodSensor(params, key, None), loc


def horizon(key):
    depression = {"civil": 6, "nautical": 12, "astronomical": 18}.get(
        key.split("_")[0], 16 / 60
    )
    return -depression - refraction_at_zenith(90 + depression)


def boundary(day, night):
    return datetime.combine(day, time(12) if night else time(), ZONE).astimezone(UTC)


@pytest.mark.parametrize("key", PERIODS)
def test_nol_full_year_matches_astral_or_local_day(key):
    sensor, loc = make_sensor(key)
    night = key.endswith("night")
    for offset in range(365):
        day = date(2026, 1, 1) + offset * DAY
        loc.solar_depression = sensor._solar_depression
        start, end = boundary(day, night), boundary(day + DAY, night)
        actual = sensor._astral_event(day)
        assert (
            actual is not None and 0 <= actual <= (end - start).total_seconds() / 3600
        )
        try:
            a = loc.dusk(day, False) if night else loc.dawn(day, False)
            b = loc.dawn(day + DAY, False) if night else loc.dusk(day, False)
        except ValueError:
            continue
        limit = horizon(key)
        edges = [elevation(loc.observer, t, False) for t in (start, end)]
        ordinary = min(edges) > limit if night else max(edges) < limit
        if start <= a < b <= end and ordinary:
            # A normal interval has the original duration.
            assert sensor._astral_event(day) == pytest.approx(
                (b - a).total_seconds() / 3600, abs=1 / 3600
            ), (key, day)


@pytest.mark.parametrize("key", PERIODS)
@pytest.mark.parametrize("lat,lon", [(67.86, 20.23), (69.65, 18.96), (78.22, 15.65)])
def test_arctic_all_periods_all_year(key, lat, lon):
    sensor, _ = make_sensor(key, lat, lon)
    night = key.endswith("night")
    values = []
    for offset in range(365):
        day = date(2026, 1, 1) + offset * DAY
        elapsed = (
            boundary(day + DAY, night) - boundary(day, night)
        ).total_seconds() / 3600
        value = sensor._astral_event(day)
        assert value is not None and 0 <= value <= elapsed, (day, key)
        values.append(value)
    if night:
        assert min(values) == 0 and max(values) > 10
    else:
        assert max(values) == 24 and min(values) < 12
    assert max(abs(a - b) for a, b in zip(values, values[1:])) < 3


@pytest.mark.parametrize("key", PERIODS)
@pytest.mark.parametrize("month", [6, 12])
def test_longyearbyen_solstices(key, month):
    sensor, _ = make_sensor(key, 78.22, 15.65)
    day = date(2026, month, 21)
    # In winter civil light is absent, but nautical/astronomical twilight
    # can occur even though the sun never rises.
    if month == 12 and key.startswith(("nautical_", "astronomical_")):
        assert 0 < sensor._astral_event(day) < 24
    else:
        expected = 24 if (month == 6) != key.endswith("night") else 0
        assert sensor._astral_event(day) == expected


@pytest.mark.parametrize("key", PERIODS)
@pytest.mark.parametrize(
    "day", [date(2026, 5, 26), date(2026, 7, 18), date(2026, 6, 21), date(2026, 12, 21)]
)
def test_minute_sample_reference(key, day):
    sensor, loc = make_sensor(key, 67.86, 20.23)
    night = key.endswith("night")
    depression = {"civil": 6, "nautical": 12, "astronomical": 18}.get(
        key.split("_")[0], 16 / 60
    )
    limit = -depression - refraction_at_zenith(90 + depression)
    start = boundary(day, night)
    lit = sum(
        elevation(loc.observer, start + timedelta(seconds=30 + i * 60), False) >= limit
        for i in range(1440)
    )
    expected = (1440 - lit if night else lit) / 60
    assert sensor._astral_event(day) == pytest.approx(expected, abs=2 / 60)


@pytest.mark.parametrize("night", [False, True])
@pytest.mark.parametrize("level", [-30, 30])
@pytest.mark.parametrize(
    "day",
    [date(2026, 3, 28), date(2026, 3, 29), date(2026, 10, 24), date(2026, 10, 25)],
)
def test_polar_clock_changes(monkeypatch, night, level, day):
    from custom_components.sun2 import daylight

    monkeypatch.setattr(daylight, "elevation", lambda *a, **kw: level)
    _, loc = make_sensor("daylight")
    duration = daylight_hours(
        day, ZONE, loc.observer, 0, 0, None, None, night=night, depression="civil"
    )
    elapsed = (boundary(day + DAY, night) - boundary(day, night)).total_seconds() / 3600
    assert duration == (elapsed if (level > 0) != night else 0)
