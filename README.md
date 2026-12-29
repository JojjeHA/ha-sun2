# <img src="https://brands.home-assistant.io/sun2/icon.png" alt="Sun2 Sensor" width="50" height="50"/> Sun2 Sensor

Sun2 calculates local sunrise, sunset, daylight duration and solar position.

This fork is maintained by [JojjeHA](https://github.com/JojjeHA/ha-sun2).
It builds on [Sun2 by pnbruckner](https://github.com/pnbruckner/ha-sun2) and the work of its contributors.
Please [report issues with this fork here](https://github.com/JojjeHA/ha-sun2/issues).

> Both projects use the `sun2` domain. Install only one at a time.
> Back up your Home Assistant configuration before switching.

Follow the installation instructions below.
Then add one or more locations with desired sensors either via YAML, the UI or both.

## Beta 4.0.0b8

Sun2 now looks up device names for logging within the relevant config entry.
This prevents a device registry deprecation warning on recent Home Assistant
versions while retaining support for older versions.

### Improvements from 4.0.0b7

Adds an optional built-in Daylight binary sensor for every location. It is
disabled by default and can be enabled in the entity registry. It is on from
sunrise until sunset and off otherwise, including during polar night. During
midnight sun it remains on. It uses the configured observer horizons and
exposes the next scheduled change when available. Existing duration sensors
and user-configured elevation binary sensors are unchanged.

### Improvements from 4.0.0b6

All eight daylight and night duration sensors handle continuous light, darkness
and days with missing twilight events.

- Daylight and the three twilight daylight sensors cover the local date
  from midnight to midnight.
- Night and the three twilight night sensors keep their evening-to-next-morning
  convention. When a normal sunset/dusk and following sunrise/dawn are
  unavailable or span a boundary, they measure darkness from local noon to
  the following local noon.
- Ordinary event pairs use the original Astral duration. Edge cases estimate
  intervals using solar elevation, observer horizons and refraction.
- A full interval is normally 24 hours. Clock changes affect elapsed hours.
- Timestamp sensors retain the original behavior of showing today's event
  or a future event within one year when today's event is absent. The
  future-event search now handles location changes and skipped dates.

An absent event remains absent in its date-specific attributes. The duration
sensors can still calculate the length of the interval. This beta does not
replace Astral's individual event calculations.

## Installation

Version `4.0.0b8` is a pre-release of this fork.
For this version, use the [tagged release](https://github.com/JojjeHA/ha-sun2/releases/tag/4.0.0b8).
For development testing, follow the manual installation instructions below
using the [master branch](https://github.com/JojjeHA/ha-sun2/tree/master/custom_components/sun2).
The default branch may include changes made after the release.

<details>
<summary>With HACS</summary>

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/)

You can use HACS to manage the installation and provide update notifications.

1. Add this repository as a custom repository with the **Integration** category.
   It should then appear as a new integration. Click on it. If necessary, search for "sun2".

   ```text
   https://github.com/JojjeHA/ha-sun2
   ```
   Or use this button:
   
   [![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=JojjeHA&repository=ha-sun2&category=integration)


2. Select version `4.0.0b8` when downloading or redownloading the integration
   after the pre-release is published. If the beta is not offered, use the manual
   installation instructions with the matching release source.
3. Restart Home Assistant.

</details>

<details>
<summary>Manual</summary>

Download the complete repository source archive for the desired version.
Place the complete `custom_components/sun2` directory from that archive
in `<config>/custom_components/sun2`,
where `<config>` is your Home Assistant configuration directory.

Copy the entire integration directory, including translations and newly added
modules. Do not mix files from different versions. Restart Home Assistant after
installation.

</details>

After it has been downloaded you will need to restart Home Assistant.

### Versions

The inherited minimum Home Assistant version is 2024.12.0
(see `hacs.json`). The automated test suite for this beta targets Home Assistant
2026.12.0 with Python 3.14. Earlier versions have not been retested for this fork.

### Beta testing

- Make a full Home Assistant backup before installing or switching from upstream
  Sun2. Both versions use the same domain and directory. Retain the backup and
  avoid removing existing config entries or history unnecessarily.
- Add Sun2 from **Settings > Devices & services > Add integration**. To enable
  the daylight duration sensor, open the Sun2 device and enable **Daylight**
  under its disabled entities.
- For high-latitude testing, add a separate location such as Kiruna with its
  correct coordinates and time zone. Enable the duration and twilight sensors
  that you want to compare.
- Verify setup, entity names, state and attributes, changes at local midnight,
  restart/reload, and automation behavior if using phase or elevation sensors.
- Review Home Assistant logs for errors or excessive updates. When reporting
  a problem, include the integration version, Home Assistant version, affected
  sensor, location/time zone (approximate coordinates are sufficient), observer
  horizon settings, relevant date and sanitized logs.

### Known limitations

- Individual event times still come from Astral. A missing event can yield
  null date-specific attributes and a future main timestamp, or an unknown state
  when nothing is found in the next 365 days. Very short or unusual solar
  events are subject to Astral's accuracy.
- Duration sensors use the configured local time zone. Twilight day lengths
  are cumulative within the local calendar day. Night lengths refer to the
  interval spanning the following morning, so day and night for the same date
  need not add to exactly 24 hours.
- The automated suite exercises duration and timestamp calculations, including
  polar conditions and clock changes. The integration still needs beta feedback
  from actual Home Assistant installations, especially for entity migration,
  scheduling and phase/binary sensor performance.

See [CHANGELOG.md](CHANGELOG.md) for the changes in this fork.

## Services

### `sun2.reload`

Reloads Sun2 from the YAML-configuration. Also adds `SUN2` to the Developers Tools -> YAML page.

### `sun2.get_location`

Responds with the current location configuration options (latitude, etc.) of the specified location.
Takes just one parameter, `location`, which is the name of the location, and is also the name of the corresponding integration entry.

### `sun2.update_location`

Updates one or more parts of the location configuration options of the specified location.
Takes one required parameter, `location`. (Same as `sun2.get_location` service.)
Can also take location parameters (`latitude`, `longitude` & `time_zone`), which if any are specified, they must all be specified.
Can also take observer elevation parameters (`observer_elevation`).
These parameters are the same as specified below in the YAML configuration section.

## Configuration

One or more "locations" can be added for this integration.
Each location is defined by a set of parameters (latitude, etc.)
Sensors will be created for each location that provide sun related data for that location.
A location can be added either via the UI or YAML.

To add a location via the UI, you can use this My Button:

[![add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start?domain=sun2)

Alternatively, go to Settings -> Devices & services and click the **`+ ADD INTEGRATION`** button.
Find or search for "sun2", click on it, then follow the prompts.

The remainder of this section defines the list of YAML configuration options for each location.

Key | Optional | Description
-|-|-
`unique_id` | no | Unique identifier for location. This allows any of the remaining options to be changed without looking like a new location.
`location` | yes* | Name of location
`latitude` | yes* | The location's latitude (in degrees)
`longitude` | yes* | The location's longitude (in degrees)
`time_zone` | yes* | The location's time zone. (See the "TZ database name" column at http://en.wikipedia.org/wiki/List_of_tz_database_time_zones.)
`observer_elevation` | yes | What affects sunrise & sunset as defined [here](#observer-elevation)
`binary_sensors` | yes | Binary sensor configurations as defined [here](#binary-sensor-configurations)
`sensors` | yes | Sensor configurations as defined [here](#sensor-configurations)

\* These must all be used together. If not used, the default is Home Assistant's location, time zone & name configuration.

### Observer Elevation

The easterly sun events (sunrise, dawn, etc.) and westerly sun events (sunset, dusk, etc.)
can be viewed at either the horizon, or at the top of some obstruction, such as a mountain.
(For more details, see [Effect of Elevation](https://sffjunkie.github.io/astral/#effect-of-elevation).)
This configuration option describes which apply at the specified location.

There are two basic choices. The first is that the sun events are seen at the horizon in both directions.
In this case, a simple number may be given which defines the observer's elevation above _ground_ level (not sea level) in meters.
If this option is not specified, then the elevation from the system's general configuration will be used.

> NOTE: [Settings -> System -> General -> Elevation](https://www.home-assistant.io/integrations/homeassistant/) is defined as "Altitude above **sea** level in meters. Impacts sunrise data."
> 
> This is, and always has been, defined incorrectly.
> It should be defined as altitude above _ground_ level, not sea level.
> Therefore, if the optional `observer_elevation` is not specified, and your system's general elevation contains your home's altitude above _sea_ level,
> then this integration will get the _wrong_ elevation value, resulting in incorrect sensor values.
> This situation should be avoided.
> Therefore, if it occurs, a WARNING will be generated to bring it to your attention.

The second choice is specifying an obstruction in one or both directions (`sunrise_obstruction` and/or `sunset_obstruction`).
For each used, the horizontal distance to the obstruction (`distance`),
and the height of the top of the obstruction, relative to the observer (`relative_height`), must be specified.
Note that the relative height can be negative (e.g., the observer is on an even taller mountain.)
If only one is used, then the observer's elevation above ground level (`above_ground`) must also be specified (for the other direction.)

Here are some examples:

```yaml
observer_elevation: 5

observer_elevation:
  sunrise_obstruction: {distance: 10000, relative_height: 2000}
  sunset_obstruction: {distance: 5000, relative_height: -100}

observer_elevation:
  above_ground: 0
  sunrise_obstruction: {distance: 10000, relative_height: 2000}
```

> Note that this replaces the `elevation` option used in previous versions.

### Binary Sensor Configurations

A list of one or more of the following.

#### `elevation`

`'on'` when sun rises to or above threshold, `'off'` when sets to or below threshold.

Key | Optional | Description
-|-|-
`unique_id` | no | Unique identifier for entity. Must be unique within set of binary sensors for location. This allows any of the remaining options to be changed without looking like a new entity.
`elevation` | no | Elevation threshold (in degrees) or `horizon`
`name` | yes | Entity friendly name

For example, this:

```yaml
- unique_id: bs1
  elevation: horizon
```

Would be equivalent to:

```yaml
- unique_id: bs1
  elevation: -0.267
  name: Above horizon
```

### Sensor Configurations

A list of one or more of the following.

#### Time at Elevation Sensor

Key | Optional | Description
-|-|-
`unique_id` | no | Unique identifier for entity. Must be unique within set of sensors for location. This allows any of the remaining options to be changed without looking like a new entity.
`time_at_elevation` | no | Elevation (in degrees)
`direction` | yes | `rising` (default) or `setting`
`icon` | yes | Default is `mdi:weather-sunny`
`name` | yes | Entity friendly name

For example, this:

```yaml
- unique_id: s1
  time_at_elevation: -0.267
```

Would be equivalent to:

```yaml
- unique_id: s1
  time_at_elevation: -0.267
  direction: rising
  icon: mdi:weather-sunny
  name: Rising at minus 0.267°
```

#### Elevation at Time Sensor [^1]

Key | Optional | Description
-|-|-
`unique_id` | no | Unique identifier for entity. Must be unique within set of sensors for location. This allows any of the remaining options to be changed without looking like a new entity.
`elevation_at_time` | no | Time string or `input_datetime` entity ID
`name` | yes | Entity friendly name

When using an `input_datetime` entity it must have the time component. The date component is optional.
If the date is not present, the result will be the sun's elevation at the given time on the current date.
If the date is present, it will be used and the result will be the sun's elevation at the given time on the given date.
Also in this case, the `sensor` entity will not have `yesterday`, `today` and `tomorrow` attributes.

## Additional Sensors

Besides the sensors described above, the following will also be created automatically. Simply enable or disable these entities as desired.

### Point in Time Sensors [^1] [^2]

Some of these will be enabled by default. The rest will be disabled by default.

Type | Enabled | Description
-|-|-
Solar Midnight | yes | The time when the sun is at its lowest point closest to 00:00:00 of the specified date; i.e. it may be a time that is on the previous day.
Astronomical Dawn | no | The time in the morning when the sun is 18 degrees below the horizon
Nautical Dawn | no | The time in the morning when the sun is 12 degrees below the horizon
Dawn | yes | The time in the morning when the sun is 6 degrees below the horizon
Rising | yes | AKA Sunrise. The time in the morning when the sun is 0.267 degrees below the horizon.
Solar Noon | yes | The time when the sun is at its highest point
Setting | yes | AKA Sunset. The time in the evening when the sun is 0.267 degrees below the horizon.
Dusk | yes | The time in the evening when the sun is a 6 degrees below the horizon
Nautical Dusk | no | The time in the evening when the sun is a 12 degrees below the horizon
Astronomical Dusk | no | The time in the evening when the sun is a 18 degrees below the horizon

### Length of Time Sensors (in hours) [^1]

These are all disabled by default.

Type | Description
-|-
Daylight | Total time the sun is up on the local calendar date
Civil Daylight | Total time above the civil twilight threshold on the local calendar date
Nautical Daylight | Total time above the nautical twilight threshold on the local calendar date
Astronomical Daylight | Total time above the astronomical twilight threshold on the local calendar date
Night | Darkness from local noon to the following noon (normally sunset to sunrise)
Civil Night | Time below the civil twilight threshold from local noon to the following noon
Nautical Night | Time below the nautical twilight threshold from local noon to the following noon
Astronomical Night | Time below the astronomical twilight threshold from local noon to the following noon

### Other Sensors

These are also all disabled by default.

Type | Description
-|-
Azimuth | The sun's azimuth (degrees)
Rising Azimuth [^1] | The sun's azimuth at sunrise (degrees)
Setting Azimuth [^1] | The sun's azimuth at sunset (degrees)
Elevation | The sun's elevation (degrees)
Minimum Elevation [^1] | The sun's elevation at solar midnight (degrees)
maximum Elevation [^1] | The sun's elevation at solar noon (degrees)
deCONZ Daylight | Emulation of [deCONZ Daylight Sensor](https://www.home-assistant.io/integrations/deconz/#deconz-daylight-sensor)
Phase | See [Sun Phase Sensor](#sun-phase-sensor)

##### Sun Phase Sensor

###### Possible states

State | Description
-|-
Night | Sun is below -18°
Astronomical Twilight | Sun is between -18° and -12°
Nautical Twilight | Sun is between -12° and -6°
Civil Twilight | Sun is between -6° and -0.267°
Day | Sun is above -0.267°

###### Attributes

Attribute | Description
-|-
`rising` | `True` if sun is rising
`blue_hour` | `True` if sun is between -6° and -4°
`golden_hour` | `True` if sun is between -4° and 6°

## Example Full Configuration

```yaml
sun2:
  - unique_id: home
    binary_sensors:
      - unique_id: bs1
        elevation: horizon
      - unique_id: bs2
        elevation: 3
      - unique_id: bs3
        elevation: -6
        name: Above Civil Dawn
    sensors:
      - unique_id: s1
        time_at_elevation: 10
      - unique_id: s2
        time_at_elevation: -10
        direction: setting
        icon: mdi:weather-sunset-down
        name: Setting past 10 deg below horizon
      - unique_id: s3
        elevation_at_time: '12:00'
        name: Elv @ noon
      - unique_id: s4
        elevation_at_time: input_datetime.test
        name: Elv @ test var

  - unique_id: london
    location: London
    latitude: 51.50739529645933
    longitude: -0.12767666584664272
    time_zone: Europe/London
    elevation: 0
    binary_sensors:
      - unique_id: bs1
        elevation: horizon
      - unique_id: bs2
        elevation: 3
      - unique_id: bs3
        elevation: -6
        name: Above Civil Dawn
    sensors:
      - unique_id: s1
        time_at_elevation: 10
      - unique_id: s2
        time_at_elevation: -10
        direction: setting
        icon: mdi:weather-sunset-down
        name: Setting past 10 deg below horizon
      - unique_id: s3
        elevation_at_time: '12:00'
        name: Elv @ noon
      - unique_id: s4
        elevation_at_time: input_datetime.test
        name: Elv @ test var
```

All "simple" sensor options (e.g., `dawn`, `daylight`, etc.) will be created automatically.
Some will be enabled by default, but most will not.
Simply go to the Settings -> Devices & services page, click on Sun2, then entities, and enable/disable the entities as desired.

[^1]: These sensors usually have `yesterday`, `today` & `tomorrow` attributes that indicate what the state of the sensor was, is or will be, on these days, and usually are "raw" values (i.e., represented in Python types such as a `datetime` instead of a string, and are typically not rounded.)

[^2]: The `yesterday`, `today` & `tomorrow` attributes will be `None`/`null` if the event does not occur on the corresponding day. If the event does not occur today, the main state will show the next time the event does happen, if it does within the next year. If it doesn't happen today or anytime within the next year, the main state will be `unknown`.
