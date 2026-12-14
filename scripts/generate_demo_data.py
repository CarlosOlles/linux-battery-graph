"""Generate 10 hours of invented battery data for a demo screenshot.

Writes CSV files in the collector's format (one per day) to the storage
folder, ending at the current minute so the "12 hours" window shows it all.

Usage:
    py scripts/generate_demo_data.py [--out DIR]

DIR defaults to ~/battery_logs, the folder battery-graph reads by default.
Existing files for the affected days are overwritten.
"""

import argparse
import csv
from datetime import datetime, timedelta
from pathlib import Path

# (status, start %, end %, minutes). "Gap" = laptop off: no samples written.
PROFILE = [
    ("Charging", 10, 80, 85),       # plugged in at 10%
    ("Discharging", 80, 50, 100),   # unplugged
    ("Charging", 50, 100, 95),      # plugged in again
    ("Full", 100, 100, 60),         # stays at 100%
    ("Discharging", 100, 45, 175),  # unplugged
    ("Gap", 45, 45, 20),            # laptop suspended / off
    ("Discharging", 45, 23, 65),    # back on, drops into the red zone
]
TOTAL_MINUTES = sum(p[3] for p in PROFILE)  # 600 = 10 h


def build_rows(end: datetime) -> list[tuple[datetime, str, int]]:
    t = end - timedelta(minutes=TOTAL_MINUTES)
    rows = []
    for status, start, stop, minutes in PROFILE:
        if status != "Gap":
            for i in range(minutes):
                level = start + (stop - start) * i / minutes
                rows.append((t + timedelta(minutes=i), status, round(level)))
        t += timedelta(minutes=minutes)
    rows.append((t, PROFILE[-1][0], PROFILE[-1][2]))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=Path("~/battery_logs"))
    out = parser.parse_args().out.expanduser()
    out.mkdir(parents=True, exist_ok=True)

    end = datetime.now().replace(second=0, microsecond=0)
    by_day: dict[str, list] = {}
    for ts, status, cap in build_rows(end):
        by_day.setdefault(ts.strftime("%Y-%m-%d"), []).append((ts, status, cap))

    for day, rows in by_day.items():
        path = out / f"{day}.csv"
        with path.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(("timestamp", "status", "capacity"))
            for ts, status, cap in rows:
                w.writerow((ts.strftime("%Y-%m-%d %H:%M:%S"), status, cap))
        print(f"Wrote {len(rows)} rows to {path}")


if __name__ == "__main__":
    main()
