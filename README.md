# battery-graph

A lightweight Linux tool that continuously logs laptop battery status to CSV files and renders an interactive graph of battery level over time.

## How it works

The project consists of two independent programs:

**Collector** (`battery-collect`) — runs as a background process. Every 60 seconds it reads battery percentage and charging status from `/sys/class/power_supply/BAT0/`, appends a timestamped row to a daily CSV file in `~/battery_logs/`, and removes log files older than 7 days at startup.

**Visualizer** (`battery-graph`) — run on demand. Reads the CSV log files for a given time window, starts a lightweight local HTTP server, and opens an interactive graph in the default browser. The web page uses Chart.js with a dark theme, smooth animations, gradient fill, and color-coded segments:
- **Green** — Charging
- **Yellow** — Discharging
- **Red** — Below 30% battery (overrides charging status)

Data gaps (e.g. the machine was off) appear as breaks in the line rather than interpolated values. The page auto-refreshes every 60 seconds so a long-running tab stays current.

Use `--no-web` for headless or CI environments — this falls back to the original matplotlib renderer.

## Requirements

- Linux with a battery at `/sys/class/power_supply/BAT0/`
- Python 3.9+
- A virtual environment (recommended)

> **Note:** `make install` installs `PyQt5` automatically as the matplotlib GUI backend. No separate system packages are required.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
make install
```

Or without Make:

```bash
pip install -e ".[dev]"
```

## Usage

### Start the collector

Runs continuously until stopped with Ctrl-C:

```bash
battery-collect
# or
make collect
```

The collector prints a timestamped log line each time it records a sample, so you can watch progress directly in the terminal:

```
2024-01-15 14:32:01 INFO Recorded: 87% Discharging
2024-01-15 14:33:01 INFO Recorded: 88% Charging
2024-01-15 14:34:01 INFO Recorded: 89% Charging
```

### Auto-start at boot (systemd user service)

Create a systemd user service so the collector starts automatically when you log in:

```bash
mkdir -p ~/.config/systemd/user
cat > ~/.config/systemd/user/battery-collect.service << 'EOF'
[Unit]
Description=Battery data collector
After=default.target

[Service]
ExecStart=%h/Projects/battery_graph/.venv/bin/battery-collect
Restart=on-failure

[Install]
WantedBy=default.target
EOF
```

> **Note:** Adjust `ExecStart` if your project lives in a different directory.

Enable and start it:

```bash
systemctl --user enable battery-collect
systemctl --user start battery-collect
```

Check status and view live logs:

```bash
systemctl --user status battery-collect
journalctl --user -u battery-collect -f
```

### View the graph

Start the web-based graph (default). Opens `http://localhost:<port>` in your browser automatically:

```bash
battery-graph
# or
make graph
```

The time window (1H / 12H / 24H / 7D / 15D / 30D) can be selected directly in the browser.

Press **Ctrl-C** to stop the server. Closing the browser tab also shuts it down.

Use the original matplotlib renderer (headless / CI environments):

```bash
battery-graph --no-web
```

### Run tests

```bash
make test
# or
pytest
```

## Configuration

All settings have sensible defaults and work without a config file. To override, create `~/.config/battery_graph/config.ini`:

```ini
[battery_graph]
storage_path       = ~/battery_logs/
sampling_interval  = 60
retention_days     = 7
default_hours      = 24      # default time window for battery-graph (overridden by --hours)

color_charging     = green
color_discharging  = yellow
color_low_battery  = red
low_battery_threshold = 30
```

## Project structure

```
src/battery_graph/
  schema.py            # Shared data contract (BatteryRecord, CSV constants)
  config.py            # Configuration loader
  collector/
    reader.py          # Reads /sys/class/power_supply/BAT0/
    storage.py         # Writes daily CSV files
    retention.py       # Deletes old log files
    __main__.py        # battery-collect entry point
  visualizer/
    loader.py          # Reads CSV files for a time window
    renderer.py        # Matplotlib graph with color coding (--no-web fallback)
    web_server.py      # Local HTTP server (ThreadingHTTPServer, /data API)
    __main__.py        # battery-graph entry point
  web/
    index.html         # Chart.js frontend (dark theme, animations, tooltips)
tests/
  unit/                # Unit tests for each module
  integration/         # End-to-end pipeline test
```

## CSV format

Log files are stored at `~/battery_logs/YYYY-MM-DD.csv`:

```
timestamp,status,capacity
2024-01-15 14:32:01,Discharging,87
2024-01-15 14:33:01,Charging,88
```
