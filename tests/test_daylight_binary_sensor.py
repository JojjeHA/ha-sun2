"""Test the built-in daylight binary sensor and its event scheduling."""

import asyncio
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import homeassistant  # noqa: F401 - initialise HA before importing Sun2
import pytest
from astral import LocationInfo
from astral.location import Location
from homeassistant.const import (
    CONF_BINARY_SENSORS,
    CONF_ELEVATION,
    CONF_NAME,
    CONF_UNIQUE_ID,
)
from homeassistant.core import CoreState

from custom_components.sun2.binary_sensor import (
    Sun2BinarySensorEntrySetup,
    Sun2DaylightBinarySensor,
    Sun2ElevationBinarySensor,
)
from custom_components.sun2.helpers import (
    AstralData,
    LocData,
    ObsElvs,
    Sun2EntityParams,
    nearest_second,
)

DAY = timedelta(days=1)
SECOND = timedelta(seconds=1)


def params(lat=57.92, lon=12.06, zone="Europe/Stockholm", east=0, west=0):
    """Build the same location and observer data used by real config entries."""
    loc = Location(LocationInfo("Test", "", zone, lat, lon))
    return Sun2EntityParams(
        False, {}, AstralData(LocData(loc, ZoneInfo(zone)), ObsElvs(east, west))
    )


def make_sensor(monkeypatch, **kwargs):
    """Capture scheduled changes without starting an HA server."""
    sensor = Sun2DaylightBinarySensor(params(**kwargs))
    monkeypatch.setattr(sensor, "_log_name", "Test daylight", raising=False)
    sensor.hass = SimpleNamespace(state=CoreState.running)

    def schedule(when, update_attr=True):
        if update_attr:
            sensor.extra_state_attributes["next_change"] = when

    monkeypatch.setattr(sensor, "_schedule_update", schedule)
    return sensor


def update(sensor, instant):
    """Exercise the actual startup and scheduled-update path."""
    if sensor._first_update:
        sensor._update_setup(instant)
    asyncio.run(sensor._update(instant, False))
    sensor._first_update = False
    return sensor.extra_state_attributes["next_change"]


def events(sensor, day):
    """Calculate the rounded Astral times used by Rising and Setting."""
    return (
        nearest_second(sensor._loc.sunrise(day, False, sensor._east_obs_elv)),
        nearest_second(sensor._loc.sunset(day, False, sensor._west_obs_elv)),
    )


@pytest.mark.parametrize(
    "kwargs",
    [
        {},
        {"east": 579, "west": 579},
        {
            "east": ObsElvs._obs_elv_2_astral([40, 800]),
            "west": ObsElvs._obs_elv_2_astral([15, 700]),
        },
        {"lat": -33.87, "lon": 151.21, "zone": "Australia/Sydney"},
        {"lat": 61.218, "lon": -149.9, "zone": "America/Anchorage"},
    ],
)
@pytest.mark.parametrize("day", [date(2026, 12, 23), date(2026, 6, 21)])
def test_exact_transitions(monkeypatch, kwargs, day):
    sensor = make_sensor(monkeypatch, **kwargs)
    rising, setting = events(sensor, day)
    tomorrow_rising, _ = events(sensor, day + DAY)

    assert update(sensor, rising - SECOND) == rising
    assert sensor.is_on is False
    assert update(sensor, rising) == setting
    assert sensor.is_on is True
    assert update(sensor, setting) == tomorrow_rising
    assert sensor.is_on is False


@pytest.mark.parametrize("during", [False, True])
@pytest.mark.parametrize("boundary", ["rising", "setting"])
def test_restart_near_boundary(monkeypatch, during, boundary):
    sensor = make_sensor(monkeypatch)
    rising, setting = events(sensor, date(2026, 12, 23))
    event = rising if boundary == "rising" else setting
    instant = event if during else event - SECOND
    assert update(sensor, instant) > instant
    assert sensor.is_on is (during if boundary == "rising" else not during)


@pytest.mark.parametrize(("month", "expected"), [(12, False), (6, True)])
@pytest.mark.parametrize("hour", [0, 6, 12, 18, 23])
def test_kiruna_polar_conditions(monkeypatch, caplog, month, expected, hour):
    sensor = make_sensor(monkeypatch, lat=67.8558, lon=20.2253, east=579, west=579)
    now = datetime(2026, month, 22, hour, tzinfo=UTC)
    next_change = update(sensor, now)
    assert sensor.is_on is expected
    assert next_change > now + DAY
    assert "Sun elevation will not reach" not in caplog.text
    update(sensor, next_change)
    assert sensor.is_on is not expected


def test_location_change_recalculates(monkeypatch):
    sensor = make_sensor(monkeypatch)
    now = datetime(2026, 12, 22, 11, tzinfo=UTC)
    update(sensor, now)
    assert sensor.is_on is True
    sensor._update_astral_data(params(lat=67.8558, lon=20.2253).astral_data)
    update(sensor, now)
    assert sensor.is_on is False
    sensor._update_astral_data(params().astral_data)
    update(sensor, now)
    assert sensor.is_on is True


@pytest.mark.parametrize("imported", [False, True])
def test_default_disabled_and_configured_entities_preserved(imported):
    setup = object.__new__(Sun2BinarySensorEntrySetup)
    setup._entry = SimpleNamespace(
        entry_id="test-entry",
        options={
            CONF_BINARY_SENSORS: [
                {CONF_UNIQUE_ID: "daylight", CONF_ELEVATION: "horizon"},
                {CONF_UNIQUE_ID: "other", CONF_ELEVATION: -6, CONF_NAME: "Twilight"},
            ]
        },
    )
    setup._uid_prefix = "test-entry-"
    setup._imported = imported
    setup._sun2_entity_params = params()
    builtin, horizon, twilight = list(setup._get_entities())
    assert isinstance(builtin, Sun2DaylightBinarySensor)
    assert builtin.unique_id == "test-entry:daylight"
    assert builtin.translation_key == "daylight"
    assert builtin.entity_registry_enabled_default is False
    assert type(horizon) is Sun2ElevationBinarySensor
    assert horizon.unique_id == ("test-entry-daylight" if imported else "daylight")
    assert horizon.translation_key == "elevation_hor"
    assert horizon.entity_registry_enabled_default is True
    assert twilight.unique_id == ("test-entry-other" if imported else "other")
    assert twilight.name == "Twilight"
    assert len({entity.unique_id for entity in (builtin, horizon, twilight)}) == 3


def test_default_entity_without_extra_configuration():
    setup = object.__new__(Sun2BinarySensorEntrySetup)
    setup._entry = SimpleNamespace(entry_id="kiruna-entry", options={})
    setup._uid_prefix = "kiruna-entry-"
    setup._imported = False
    setup._sun2_entity_params = params()
    (builtin,) = setup._get_entities()
    assert builtin.unique_id == "kiruna-entry:daylight"
    assert not builtin.entity_registry_enabled_default
