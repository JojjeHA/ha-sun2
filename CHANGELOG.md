# Changelog

Changes in the JojjeHA fork of [Sun2](https://github.com/pnbruckner/ha-sun2).
The fork starts from upstream 4.0.0b5, including its major sensor reorganization.

## 4.0.0b8 (pre-release)

### Fixed

- Use the config entry ID when looking up device names for logging.
  This resolves the device registry deprecation warning ahead of Home
  Assistant 2027.8. Older versions retain the previous lookup method.

## 4.0.0b7 (pre-release)

### Added

- Built-in Daylight binary sensor per location (disabled by default), with
  sunrise/sunset scheduling, polar day/night support and a next-change attribute.
- Regression tests for state transitions, startup, location changes, observer
  horizons, polar conditions and preservation of configured binary sensors.

## 4.0.0b6 (pre-release)

### Fixed

- Daylight duration during polar day, polar night and days with only one or
  multiple horizon crossings. Ordinary sunrise-to-sunset durations retain
  their Astral values.
- Extended local-day duration calculations to civil, nautical and astronomical
  daylight. The four night sensors handle missing dusk/dawn or sunset/sunrise
  and measure darkness over the noon-to-noon interval in boundary cases.
- Accounted for the actual elapsed hours across local daylight-saving
  transitions in duration calculations.
- Display durations of 24 hours or more using an hours:minutes:seconds format.
- Corrected date-specific sensor attributes after repeated, skipped or reversed
  date updates.
- Corrected cached future-event handling after location changes, skipped dates
  and an initially empty one-year search. Added regression coverage for the
  conditions reported in upstream [issue #145](https://github.com/pnbruckner/ha-sun2/issues/145).

### Maintenance and validation

- Updated fork ownership, documentation, issue links and integration category.
- Retained the `sun2` domain and upstream sensor definitions.
- Added automated pytest and Ruff checks, alongside Hassfest and HACS validation.
- Upgraded the validation checkout action to v6 (Node.js 24).
- Applied Ruff formatting throughout the Python integration and made formatting
  checks mandatory.
- Validated the 128-test suite against Home Assistant 2026.12.0.

### Notes for beta testers

- This is a pre-release intended for real-world testing. Back up Home Assistant
  before switching from the original integration. Do not install both versions
  in the same instance.
- Individual astronomical event times are still determined by Astral and may be
  absent at some locations and times of year. The duration changes do not
  guarantee a timestamp for every event.
- Full Home Assistant runtime behavior, backwards compatibility with the
  inherited minimum version and migration of existing installations still
  need validation.
