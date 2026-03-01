# battery-graph

A lightweight Linux tool that continuously logs laptop battery status to CSV files and renders a graph of battery level over time.

## How it works

The project consists of two independent programs:

**Collector** (`battery-collect`) — runs as a background process. Every 60 seconds it reads battery percentage and charging status from `/sys/class/power_supply/BAT0/`, appends a timestamped row to a daily CSV file in `~/battery_logs/`, and removes log files older than 7 days at startup.

**Visualizer** (`battery-graph`) — run on demand. Reads the CSV log files for a given time window and renders a color-coded graph using matplotlib:
- **Green** — Charging
- **Yellow** — Discharging
- **Red** — Below 30% battery (overrides charging status)

## Requirements

- Linux with a battery at `/sys/class/power_supply/BAT0/`
- Python 3.9+
- A virtual environment (recommended)

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

### Start the collector

Runs continuously until stopped with Ctrl-C:

```bash
battery-collect
```

### View the graph

```bash
battery-graph
```

### Run tests

```bash
pytest
```

## Configuration

All settings have sensible defaults and work without a config file. To override, create `~/.config/battery_graph/config.ini`:

```ini
[battery_graph]
storage_path       = ~/battery_logs/
sampling_interval  = 60
retention_days     = 7
default_hours      = 24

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
    renderer.py        # Matplotlib graph with color coding
    __main__.py        # battery-graph entry point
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
