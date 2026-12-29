"""Exercise the next-event search used for absent polar dawn and dusk."""

import asyncio
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import homeassistant  # noqa: F401 - initialise HA before importing Sun2
import pytest
from astral import LocationInfo
from astral.location import Location

from custom_components.sun2.helpers import (
    AstralData,
    LocData,
    ObsElvs,
    Sun2EntityParams,
)
from custom_components.sun2.sensor import Sun2PointInTimeSensor

DAY = timedelta(days=1)


class PointSensor(Sun2PointInTimeSensor):
    _log_name = "Test next event"


def data(lat, lon, zone):
    tz = ZoneInfo(zone)
    loc = Location(LocationInfo("Test", "", zone, lat, lon))
    return AstralData(LocData(loc, tz), ObsElvs(0, 0))


def update(sensor, day):
    asyncio.run(
        sensor._update(
            datetime.combine(day, time(12), sensor._tzi).astimezone(UTC), False
        )
    )
    sensor._first_update = False


@pytest.mark.parametrize(
    "key",
    [
        "dawn",
        "dusk",
        "nautical_dawn",
        "nautical_dusk",
        "astronomical_dawn",
        "astronomical_dusk",
    ],
)
def test_anchorage_issue_145(key):
    sensor = PointSensor(
        Sun2EntityParams(False, {}, data(61.218, -149.9, "America/Anchorage")),
        key,
        None,
    )
    day = date(2026, 6, 18)
    update(sensor, day)
    assert sensor.native_value is not None
    assert all(v is None for v in sensor.extra_state_attributes.values())
    expected = next(
        value
        for offset in range(2, 366)
        if (value := sensor._astral_event(day + offset * DAY)) is not None
    )
    assert sensor.native_value == expected
    for offset in range(1, 90):
        d = day + offset * DAY
        update(sensor, d)
        assert sensor.extra_state_attributes["today"] == sensor._astral_event(d)
        assert sensor.extra_state_attributes["tomorrow"] == sensor._astral_event(
            d + DAY
        )
        assert sensor.extra_state_attributes["yesterday"] == sensor._astral_event(
            d - DAY
        )
        assert sensor.native_value is not None


def test_location_change_invalidates_future_search():
    sensor = PointSensor(
        Sun2EntityParams(False, {}, data(61.218, -149.9, "America/Anchorage")),
        "dawn",
        None,
    )
    day = date(2026, 6, 18)
    update(sensor, day)
    assert sensor.extra_state_attributes["today"] is None
    sensor._update_astral_data(data(57.92, 12.06, "Europe/Stockholm"))
    update(sensor, day)
    assert sensor.native_value == sensor._astral_event(day)
    assert sensor.extra_state_attributes["today"] is not None
    assert sensor._future_date is None


def test_skip_past_cached_future_date():
    sensor = PointSensor(
        Sun2EntityParams(False, {}, data(61.218, -149.9, "America/Anchorage")),
        "dawn",
        None,
    )
    day = date(2026, 6, 18)
    update(sensor, day)
    jump = sensor._future_date + 5 * DAY
    update(sensor, jump)
    assert sensor.native_value == sensor._astral_event(jump)


def test_search_finds_event_after_initial_empty_year(monkeypatch):
    sensor = PointSensor(
        Sun2EntityParams(False, {}, data(57.92, 12.06, "Europe/Stockholm")),
        "dawn",
        None,
    )
    day = date(2026, 1, 1)
    target = day + 366 * DAY
    instant = datetime.combine(target, time(8), sensor._tzi)
    monkeypatch.setattr(
        sensor, "_astral_event", lambda d: instant if d == target else None
    )
    update(sensor, day)
    assert sensor.native_value is None
    update(sensor, day + DAY)
    assert sensor.native_value == instant
    update(sensor, target - DAY)
    assert sensor.extra_state_attributes["tomorrow"] == instant
    update(sensor, target)
    assert sensor.extra_state_attributes["today"] == instant


def test_repeated_date_does_not_shift_attributes():
    sensor = PointSensor(
        Sun2EntityParams(False, {}, data(57.92, 12.06, "Europe/Stockholm")),
        "dawn",
        None,
    )
    day = date(2026, 12, 21)
    update(sensor, day)
    first = sensor.extra_state_attributes.copy()
    update(sensor, day)
    assert sensor.extra_state_attributes == first
    update(sensor, day - 4 * DAY)
    assert sensor.native_value == sensor._astral_event(day - 4 * DAY)
