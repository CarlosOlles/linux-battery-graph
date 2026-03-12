"""
Tests for DataLoader.

DataLoader.load(hours) computes start_datetime = datetime.now() - timedelta(hours=hours).
To exercise time-window filtering without mocking datetime, we write files with
timestamps set relative to "now" at test execution time.
"""

from datetime import datetime, timedelta
from pathlib import Path

import pytest

from battery_graph.visualizer.loader import DataLoader


def write_csv(directory: Path, date_str: str, rows: list[tuple]) -> Path:
    """Write a CSV file with header + given data rows (timestamp_str, status, capacity)."""
    filepath = directory / f"{date_str}.csv"
    lines = ["timestamp,status,capacity"]
    for ts_str, status, capacity in rows:
        lines.append(f"{ts_str},{status},{capacity}")
    filepath.write_text("\n".join(lines) + "\n")
    return filepath


class TestDataLoaderLoad:
    def test_records_within_window_are_returned(self, tmp_path):
        now = datetime.now()
        ts = now - timedelta(minutes=10)
        ts_str = ts.strftime("%Y-%m-%d %H:%M:%S")
        date_str = ts.date().strftime("%Y-%m-%d")
        write_csv(tmp_path, date_str, [(ts_str, "Charging", 80)])

        loader = DataLoader(tmp_path)
        records = loader.load(hours=1)
        assert len(records) == 1
        assert records[0].capacity == 80

    def test_records_outside_window_are_excluded(self, tmp_path):
        now = datetime.now()
        ts = now - timedelta(hours=3)
        ts_str = ts.strftime("%Y-%m-%d %H:%M:%S")
        date_str = ts.date().strftime("%Y-%m-%d")
        write_csv(tmp_path, date_str, [(ts_str, "Discharging", 60)])

        loader = DataLoader(tmp_path)
        records = loader.load(hours=1)
        # Record is 3 hours ago, window is 1 hour → excluded
        assert records == []

    def test_records_spanning_two_files_are_merged_and_sorted(self, tmp_path):
        now = datetime.now()
        # Two records: one ~50 min ago (today), one ~80 min ago (may be today or yesterday)
        ts_recent = now - timedelta(minutes=50)
        ts_older = now - timedelta(minutes=80)

        for ts in [ts_recent, ts_older]:
            ts_str = ts.strftime("%Y-%m-%d %H:%M:%S")
            date_str = ts.date().strftime("%Y-%m-%d")
            # append to the appropriate daily file
            filepath = tmp_path / f"{date_str}.csv"
            if not filepath.exists():
                filepath.write_text("timestamp,status,capacity\n")
            with filepath.open("a") as f:
                f.write(f"{ts_str},Charging,70\n")

        loader = DataLoader(tmp_path)
        records = loader.load(hours=2)
        assert len(records) == 2
        # Sorted ascending by timestamp
        assert records[0].timestamp <= records[1].timestamp

    def test_empty_directory_returns_empty_list(self, tmp_path):
        loader = DataLoader(tmp_path)
        assert loader.load(hours=24) == []

    def test_non_existent_directory_returns_empty_list(self, tmp_path):
        missing = tmp_path / "does_not_exist"
        loader = DataLoader(missing)
        assert loader.load(hours=24) == []

    def test_malformed_timestamp_row_is_skipped(self, tmp_path):
        now = datetime.now()
        ts_good = now - timedelta(minutes=5)
        ts_good_str = ts_good.strftime("%Y-%m-%d %H:%M:%S")
        date_str = ts_good.date().strftime("%Y-%m-%d")

        filepath = tmp_path / f"{date_str}.csv"
        filepath.write_text(
            "timestamp,status,capacity\n"
            "not-a-timestamp,Charging,80\n"
            f"{ts_good_str},Discharging,50\n"
        )

        loader = DataLoader(tmp_path)
        records = loader.load(hours=1)
        assert len(records) == 1
        assert records[0].capacity == 50

    def test_status_is_preserved(self, tmp_path):
        now = datetime.now()
        ts = now - timedelta(minutes=5)
        ts_str = ts.strftime("%Y-%m-%d %H:%M:%S")
        date_str = ts.date().strftime("%Y-%m-%d")
        write_csv(tmp_path, date_str, [(ts_str, "Full", 99)])

        loader = DataLoader(tmp_path)
        records = loader.load(hours=1)
        assert records[0].status == "Full"

    def test_header_only_csv_returns_empty_list(self, tmp_path):
        date_str = "2024-01-15"
        filepath = tmp_path / f"{date_str}.csv"
        filepath.write_text("timestamp,status,capacity\n")

        loader = DataLoader(tmp_path)
        records = loader.load(hours=24)
        assert records == []

    def test_row_with_non_integer_capacity_is_skipped(self, tmp_path):
        now = datetime.now()
        ts_good = now - timedelta(minutes=5)
        ts_good_str = ts_good.strftime("%Y-%m-%d %H:%M:%S")
        date_str = ts_good.date().strftime("%Y-%m-%d")

        filepath = tmp_path / f"{date_str}.csv"
        filepath.write_text(
            "timestamp,status,capacity\n"
            f"{ts_good_str},Charging,80\n"
            f"{ts_good_str},Discharging,bad\n"
        )

        loader = DataLoader(tmp_path)
        records = loader.load(hours=1)
        assert len(records) == 1
        assert records[0].capacity == 80

    def test_record_at_exact_start_boundary_is_included(self, tmp_path):
        # The loader uses `if timestamp < start_datetime: continue`, so a record
        # whose timestamp exactly equals start_datetime must be included (not filtered).
        # Freeze datetime.now() inside the loader so the boundary is deterministic —
        # without this the test is racy (the loader's now() call is microseconds later).
        from unittest.mock import patch, MagicMock
        frozen_now = datetime(2024, 6, 15, 12, 0, 0)
        boundary_ts = frozen_now - timedelta(hours=1)  # 2024-06-15 11:00:00
        ts_str = boundary_ts.strftime("%Y-%m-%d %H:%M:%S")
        date_str = boundary_ts.date().strftime("%Y-%m-%d")

        write_csv(tmp_path, date_str, [(ts_str, "Charging", 55)])

        mock_dt = MagicMock(wraps=datetime)
        mock_dt.now.return_value = frozen_now
        mock_dt.strptime = datetime.strptime

        loader = DataLoader(tmp_path)
        with patch("battery_graph.visualizer.loader.datetime", mock_dt):
            records = loader.load(hours=1)

        assert len(records) == 1
        assert records[0].capacity == 55
