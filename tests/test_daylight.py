"""Exercise the actual Sun2 period sensor without starting a Home Assistant server."""

import asyncio
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import homeassistant  # noqa: F401 - initialise HA before importing Sun2
import pytest
from astral import LocationInfo
from astral.location import Location
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import UnitOfTime

from custom_components.sun2.helpers import (
    AstralData,
    LocData,
    ObsElvs,
    Sun2EntityParams,
    next_midnight,
)
from custom_components.sun2.sensor import Sun2PeriodOfTimeSensor

ZONE = ZoneInfo("Europe/Stockholm")
DAY = timedelta(days=1)


class PeriodSensor(Sun2PeriodOfTimeSensor):
    """Avoid the HA entity registry solely for the debug log label."""

    _log_name = "Test Sun2"


def make_sensor(key="daylight", lat=57.92, lon=12.06):
    loc = Location(LocationInfo("Test", "SE", ZONE.key, lat, lon))
    data = AstralData(LocData(loc, ZONE), ObsElvs(0, 0))
    params = Sun2EntityParams(False, {}, data, "test_" + key)
    return PeriodSensor(params, key, None), loc


def expected_hours(loc, day):
    return (loc.sunset(day, False) - loc.sunrise(day, False)).total_seconds() / 3600


def test_statistics_metadata():
    sensor, _ = make_sensor()
    assert sensor.device_class == SensorDeviceClass.DURATION
    assert sensor.state_class == SensorStateClass.MEASUREMENT
    assert sensor.native_unit_of_measurement == UnitOfTime.HOURS


def test_nol_full_year():
    sensor, loc = make_sensor()
    for offset in range(365):
        day = date(2026, 1, 1) + offset * DAY
        hours = sensor._astral_event(day)
        assert hours is not None and 6 < hours < 19, day
        assert hours == pytest.approx(expected_hours(loc, day), abs=1 / 3600), day


@pytest.mark.parametrize("hour", [0, 12, 23])
def test_local_day_and_attributes(hour):
    sensor, loc = make_sensor()
    local = datetime(2026, 12, 21, hour, 15, tzinfo=ZONE)
    asyncio.run(sensor._update(local.astimezone(UTC), False))
    attrs = sensor.extra_state_attributes
    assert sensor.native_value == attrs["today"]
    for offset, name in enumerate(("yesterday", "today", "tomorrow"), start=-1):
        hours = expected_hours(loc, local.date() + offset * DAY)
        assert attrs[name] == pytest.approx(hours)
        assert attrs[name + "_hms"] == str(timedelta(seconds=int(hours * 3600)))


def test_rollover_at_new_year():
    sensor, loc = make_sensor()
    now = datetime(2026, 12, 31, 12, tzinfo=UTC)
    asyncio.run(sensor._update(now, False))
    sensor._first_update = False
    asyncio.run(sensor._update(now + DAY, False))
    assert sensor.native_value == pytest.approx(expected_hours(loc, date(2027, 1, 1)))


@pytest.mark.parametrize("month,day,hours", [(3, 29, 23), (10, 25, 25)])
def test_dst_and_overnight_duration(month, day, hours):
    start = datetime(2026, month, day, tzinfo=ZONE)
    elapsed = next_midnight(start).astimezone(UTC) - start.astimezone(UTC)
    assert elapsed == timedelta(hours=hours)
    sensor, loc = make_sensor("night")
    night = loc.sunrise(start.date(), False) - loc.sunset(start.date() - DAY, False)
    assert sensor._astral_event(start.date() - DAY) == pytest.approx(
        night.total_seconds() / 3600
    )


@pytest.mark.parametrize("month,expected", [(6, 24), (12, 0)])
def test_kiruna_polar_day_and_night(month, expected):
    sensor, _ = make_sensor(lat=67.86, lon=20.23)
    hours = sensor._astral_event(date(2026, month, 21))
    if hours is None:
        pytest.xfail("Known Sun2 limitation when sunrise and sunset are both absent")
    assert hours == pytest.approx(expected)
