# linux-battery-graph

A lightweight Linux tool that logs your laptop's battery level to CSV files and shows its history as an interactive graph in its own desktop window.

**Status:** personal project, version 1.0.0 (see the [changelog](CHANGELOG.md)). It works on Linux laptops that expose a single battery at `/sys/class/power_supply/BAT0/`. You install it from source; there is no standalone executable yet. The desktop window has been checked on Linux only in a container (Debian 12, X11 through Xvfb) with test data, not on a laptop or on Wayland (see [Pending work](#pending-work)).

![The battery graph window over 24 hours: latest reading, window summary and the level line coloured by state](docs/screenshots/window-24h.png)

## Screenshots

These screenshots show the inside of the `battery-graph` window, without the window frame, which your desktop draws. They were taken on Windows from invented test data, not real readings. The data covers two days and includes two nights with the laptop off, a 12-minute collector crash, a stretch with an `Unknown` status, two drops below 30% and a charge limit at 80%.

**48-hour window, hovering over a reading.** The tooltip shows the time, the level and the status. Dashed grey segments are gaps with no readings, and the dotted line marks the low-battery threshold.

![The 48-hour window with a tooltip on a discharging reading](docs/screenshots/window-48h-tooltip.png)

**7-day window.** The axis always covers the full window, so two days of data sit at the right-hand end.

![The 7-day window with two days of data at the right](docs/screenshots/window-7d.png)

**A narrow window.** The time windows fit on one row and the summary moves under the reading.

<img src="docs/screenshots/window-narrow.png" alt="The graph window resized narrow, 48-hour window" width="320">

## Features

- **Background collector** (`battery-collect`): every 60 seconds it reads the battery percentage and charging status from sysfs and appends a timestamped row to a daily CSV file.
- **Automatic cleanup:** each time the collector starts, it deletes log files older than the retention period (7 days by default).
- **Desktop graph window** (`battery-graph`): opens a window titled "Battery graph" that shows the graph page in an embedded Qt WebEngine view. It opens no browser and listens on no network port.
  - Time windows of 1 hour, 12 hours, 24 hours, 48 hours, 7 days, 15 days and 30 days.
  - Line segments coloured by state: citrine when charging, full or at 100%, light grey when discharging, red below the low-battery threshold (30% by default, overriding the other two), with a dashed line marking the threshold and a legend above the chart.
  - Gaps of more than 5 minutes between samples (for example, the laptop was off) are drawn as grey dashed segments, not as real readings.
  - The latest reading in large type with a cube that fills to the battery level, a summary of the window (lowest and highest reading, time below the threshold, time with no readings), and an automatic refresh every 60 seconds.
- **Works offline:** Chart.js and its date adapter are bundled with the package, so the window loads nothing from the internet.
- **Legacy matplotlib renderer** (`battery-graph --no-web`). It is deprecated and prints a `DeprecationWarning`.
- **Optional INI configuration** for storage path, intervals, retention and colours.

## Tech stack

- Python 3.9+, standard library only for the collector and the configuration
- PyQt5 and PyQtWebEngine (Qt 5.15) for the desktop window
- [Chart.js](https://www.chartjs.org/) 4.6.3 and [chartjs-adapter-date-fns](https://github.com/chartjs/chartjs-adapter-date-fns) 3.0.0, bundled in `src/battery_graph/web/vendor/` (MIT; see [its README](src/battery_graph/web/vendor/README.md) and [NOTICE](NOTICE))
- matplotlib for the legacy renderer
- pytest and pytest-cov for the Python tests, `node --test` for the JavaScript tests

## Installation

```bash
git clone --branch v1.0 https://github.com/CarlosOlles/linux-battery-graph.git
cd linux-battery-graph
python3 -m venv .venv
source .venv/bin/activate
make install          # or: pip install -e ".[dev]"
```

`make install` also installs the development tools (pytest, pytest-cov), PyQt5 and PyQtWebEngine for the graph window, and matplotlib for the legacy renderer.

A single-file AppImage that runs without Python is planned but not built yet; see [Pending work](#pending-work).

## Usage

### Collect data

```bash
battery-collect       # or: make collect
```

It runs until you press Ctrl-C and logs one line per sample:

```
2026-03-18 09:20:00,412 INFO Recorded: 87% Discharging
2026-03-18 09:21:00,415 INFO Recorded: 87% Discharging
```

### View the graph

```bash
battery-graph         # or: make graph
```

A window titled "Battery graph" opens. Choose the time window with the buttons at the top; the graph refreshes every 60 seconds. Closing the window ends the command with exit code 0, and so does **Ctrl-C** in the terminal that started it.

The window reads the same CSV files as the collector writes (`storage_path`, `~/battery_logs/` by default), directly from disk. No server is started and no network port is opened, so other programs and websites cannot read your battery history through the graph.

For the legacy matplotlib window, which shows the last `default_hours` hours (24 by default):

```bash
battery-graph --no-web
```

### Start the collector automatically (systemd user service)

```bash
mkdir -p ~/.config/systemd/user
cat > ~/.config/systemd/user/battery-collect.service << 'EOF'
[Unit]
Description=Battery data collector
After=default.target

[Service]
ExecStart=%h/linux-battery-graph/.venv/bin/battery-collect
Restart=on-failure

[Install]
WantedBy=default.target
EOF

systemctl --user enable --now battery-collect
```

Change `ExecStart` to the path of your clone (`%h` is your home directory). To check the service:

```bash
systemctl --user status battery-collect
journalctl --user -u battery-collect -f
```

## Commands

| Command | What it does |
| --- | --- |
| `make install` | `pip install -e ".[dev]"`: installs the package in editable mode with the test tools |
| `make collect` / `battery-collect` | Starts the collector |
| `make graph` / `battery-graph` | Opens the graph window |
| `battery-graph --no-web` | Opens the legacy matplotlib graph |
| `make test` / `pytest` | Runs the Python unit and integration tests (163 tests) |
| `make test-js` | Runs the graph page's JavaScript tests with `node --test` (Node 18+, no npm packages) |
| `node scripts/sonar-issues.cjs` | Lists the open SonarCloud issues, grouped by file (read-only; Node 18+) |

## Configuration

Every setting has a default, so no configuration file is needed. To change a setting, create `~/.config/battery_graph/config.ini`:

```ini
[battery_graph]
storage_path          = ~/battery_logs/
sampling_interval     = 60
retention_days        = 7
; time window, in hours, for battery-graph --no-web
default_hours         = 24
low_battery_threshold = 30
color_charging        = green
color_discharging     = yellow
color_low_battery     = red
fallback_color        = gray
```

Write comments on their own line, as above: a comment at the end of a value becomes part of the value and fails validation.

The colour settings apply to the matplotlib renderer only; the graph window uses its own palette. `low_battery_threshold` applies to both.

## Data format

The collector writes one file per day to `~/battery_logs/YYYY-MM-DD.csv`:

```
timestamp,status,capacity
2026-03-18 09:20:00,Discharging,87
2026-03-18 09:21:00,Charging,88
```

`status` is one of `Charging`, `Discharging`, `Full` or `Unknown`; `capacity` is the percentage.

## Known limitations

- Only the first battery (`BAT0`) is read.
- With the default retention of 7 days, the 15-day and 30-day windows show at most 7 days of data. Raise `retention_days` to keep more history.
- The graph window has been checked on Linux only under a virtual X11 display, not on a real desktop or on Wayland; see [Pending work](#pending-work).
- Qt WebEngine 5.15 does not allow `fetch()` on a custom URL scheme (Qt 6.6 added that). The window therefore injects a small script, only into its own page, that sends the page's `fetch()` calls for `battery:` URLs through `XMLHttpRequest`. It can go when the project moves to PyQt6.

## How the window works

`battery-graph` registers a custom URL scheme, `battery://app/`, with Qt WebEngine and loads the existing graph page (`web/index.html`) from it. A scheme handler answers each request in-process through `visualizer/routes.py`: the page, `chart-logic.js`, the bundled chart libraries and `/data?hours=N` (the readings as JSON). Because the page and its data share the `battery://app` origin, the page code is the same one the browser used, and its JavaScript tests still apply. `routes.py` imports no Qt, so the routing is tested without a GUI.

## Pending work

The move from a browser page to a Linux desktop executable is planned in [tasks/plan.md](tasks/plan.md). Tasks 4 to 8 are done. These remain on the [task board](tasks/board/TODO/) and are on hold until they can be tested on Linux, for example in a virtual machine:

- **Linux checks of the window:** open it on a real X11 desktop and on Wayland, and leave it open for a refresh. In a Debian 12 container with Xvfb it already draws the graph, opens no port, and exits with code 0 after closing it and after Ctrl-C.
- **Task 9, standalone bundle:** freeze `battery-graph` with PyInstaller (`make bundle`) into a folder that runs without Python.
- **Task 10, AppImage:** wrap that bundle in a single-file `battery-graph-<version>-x86_64.AppImage`, built in a pinned container (`make appimage`).
- **Task 11, README for the AppImage:** document downloading and running the AppImage and the oldest supported distribution. This README already describes the desktop window.

## Project structure

```
src/battery_graph/
  schema.py            # CSV columns, valid statuses and the BatteryRecord type
  config.py            # INI configuration loader and validation
  collector/
    reader.py          # Reads capacity and status from sysfs
    storage.py         # Appends rows to the daily CSV file
    retention.py       # Deletes old log files
    __main__.py        # battery-collect entry point
  visualizer/
    loader.py          # Loads the records inside a time window
    routes.py          # Qt-free routing: /, /chart-logic.js, /vendor/*, /data?hours=N
    renderer.py        # Legacy matplotlib renderer (--no-web)
    __main__.py        # battery-graph entry point
  desktop/
    scheme.py          # battery:// URL scheme for Qt WebEngine, backed by routes.py
    window.py          # The "Battery graph" window
  web/
    index.html         # Chart.js front end
    chart-logic.js     # Pure chart logic (colours, segments, smoothing, summary), tested from Node
    vendor/            # Bundled Chart.js and date-fns adapter, with their licences
tests/
  unit/                # One test module per source module
  integration/         # Collector → loader → renderer pipeline
  js/                  # node --test tests for web/chart-logic.js and web/index.html
docs/
  battery-monitoring-spec.md    # Original specification
  maintenance/                  # Maintenance reports
  screenshots/                  # README screenshots (invented test data)
scripts/
  sonar-issues.cjs     # Read-only SonarCloud issue lister
tasks/
  plan.md              # Backlog plan
  board/               # Tasks.md board, one folder per status
```

## Documentation

- [Original specification](docs/battery-monitoring-spec.md)
- [Public repository audit (2026-12-11)](docs/maintenance/2026-12-11-public-repository-audit.md)

## Built with AI agents and skills

The code was written with AI coding agents (OpenAI Codex, then Claude Code) under the author's direction, using agents and custom skills.

## License

Licensed under the [Apache License 2.0](LICENSE). You may use, modify and redistribute the code, provided you keep the copyright notice and the [NOTICE](NOTICE) file, which credits the author.
