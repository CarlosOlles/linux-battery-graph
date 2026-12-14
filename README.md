# linux-battery-graph

A lightweight Linux tool that logs your laptop's battery level to CSV files and shows its history as an interactive graph in the browser.

**Status:** personal project, version 0.1.0. It works on Linux laptops that expose a single battery at `/sys/class/power_supply/BAT0/`. There is no packaged release; you install it from source.

![The battery graph over 24 hours: latest reading, window summary and the level line coloured by state](docs/screenshots/graph-24h.png)

## Screenshots

These screenshots use invented test data, not real readings. The data covers two days and includes two nights with the laptop off, a 12-minute collector crash, a stretch with an `Unknown` status, two drops below 30% and a charge limit at 80%.

**48-hour window, hovering over a reading.** The tooltip shows the time, the level and the status. Dashed grey segments are gaps with no readings, and the dotted line marks the low-battery threshold.

![The 48-hour window with a tooltip on a charging reading](docs/screenshots/graph-48h-tooltip.png)

**7-day window.** The axis always covers the full window, so two days of data sit at the right-hand end.

![The 7-day window with two days of data at the right](docs/screenshots/graph-7d.png)

**On a phone.** The time windows fit on one row and the summary moves under the reading.

<img src="docs/screenshots/graph-mobile.png" alt="The graph page on a phone, 48-hour window" width="320">

## Features

- **Background collector** (`battery-collect`): every 60 seconds it reads the battery percentage and charging status from sysfs and appends a timestamped row to a daily CSV file.
- **Automatic cleanup:** each time the collector starts, it deletes log files older than the retention period (7 days by default).
- **Interactive web graph** (`battery-graph`): starts a local HTTP server on a random free port and opens the graph in your default browser.
  - Time windows of 1 hour, 12 hours, 24 hours, 48 hours, 7 days, 15 days and 30 days.
  - Line segments coloured by state: citrine when charging, full or at 100%, light grey when discharging, red below the low-battery threshold (30% by default, overriding the other two), with a dashed line marking the threshold and a legend above the chart.
  - Gaps of more than 5 minutes between samples (for example, the laptop was off) are drawn as grey dashed segments, not as real readings.
  - The latest reading in large type with a cube that fills to the battery level, a summary of the window (lowest and highest reading, time below the threshold, time with no readings), and an automatic refresh every 60 seconds.
- **Legacy matplotlib renderer** (`battery-graph --no-web`) for machines without a browser. It is deprecated and prints a `DeprecationWarning`.
- **Optional INI configuration** for storage path, intervals, retention and colours.

## Tech stack

- Python 3.9+, standard library only for the collector, the HTTP server and the configuration
- [Chart.js](https://www.chartjs.org/) with the date-fns adapter, loaded from the jsDelivr CDN by the web page
- matplotlib and PyQt5 for the legacy renderer
- pytest and pytest-cov for the tests

## Installation

```bash
git clone https://github.com/CarlosOlles/linux-battery-graph.git
cd linux-battery-graph
python3 -m venv .venv
source .venv/bin/activate
make install          # or: pip install -e ".[dev]"
```

`make install` also installs the development tools (pytest, pytest-cov) and PyQt5, which matplotlib uses as its GUI backend.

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

The command prints the local URL (`http://localhost:<port>/`) and opens it in your browser. Choose the time window with the buttons on the page. Press **Ctrl-C** in the terminal to stop the server.

The page loads Chart.js from a CDN, so the browser needs internet access.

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
| `make graph` / `battery-graph` | Starts the local server and opens the web graph |
| `battery-graph --no-web` | Opens the legacy matplotlib graph |
| `make test` / `pytest` | Runs the Python unit and integration tests (119 tests) |
| `make test-js` | Runs the web graph's JavaScript tests with `node --test` (Node 18+, no npm packages) |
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

The colour settings apply to the matplotlib renderer only; the web graph uses its own palette. `low_battery_threshold` applies to both.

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
- Closing the browser tab does not stop the server: the page sends its shutdown request as a POST, and the server only answers GET. Stop it with Ctrl-C.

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
    web_server.py      # Local HTTP server: /, /chart-logic.js, /data?hours=N, /shutdown
    renderer.py        # Legacy matplotlib renderer (--no-web)
    __main__.py        # battery-graph entry point
  web/
    index.html         # Chart.js front end
    chart-logic.js     # Pure chart logic (colours, segments, smoothing, summary), tested from Node
tests/
  unit/                # One test module per source module
  integration/         # Collector → loader → renderer pipeline
  js/                  # node --test tests for web/chart-logic.js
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

The code was written with AI coding agents (OpenAI Codex, then Claude Code) under the author's direction.

No agent-skill use could be confirmed: the agent session logs from development are not available, and the repository contains no document produced from a skill's template. For that reason no skills are listed here.

## License

Licensed under the [Apache License 2.0](LICENSE). You may use, modify and redistribute the code, provided you keep the copyright notice and the [NOTICE](NOTICE) file, which credits the author.
