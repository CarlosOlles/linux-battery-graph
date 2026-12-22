# Changelog

This project follows [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-22

First release.

### Added

- `battery-collect`: logs the battery percentage and charging status to daily CSV files every 60 seconds, and deletes logs older than the retention period when it starts.
- `battery-graph`: shows the battery history in its own desktop window, with time windows from 1 hour to 30 days, colours by battery state, gaps without readings, a summary, and a refresh every 60 seconds. It works offline and opens no network port.
- Optional configuration in `~/.config/battery_graph/config.ini`.

### Fixed

- `battery-graph` no longer fails at startup on Python 3.9 with a `TypeError`.

### Deprecated

- `battery-graph --no-web`, the matplotlib graph. Use the desktop window instead.

### Known limitations

- Only the first battery (`BAT0`) is read.
- The window has been checked on Linux only in a container with a virtual X11 display, not on a laptop or on Wayland.
- There is no standalone executable yet; install from source.

[1.0.0]: https://github.com/CarlosOlles/linux-battery-graph/releases/tag/v1.0
