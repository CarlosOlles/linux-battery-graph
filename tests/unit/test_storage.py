import csv
from datetime import datetime
from pathlib import Path

import pytest

from battery_graph.collector.storage import CsvStorage
from battery_graph.schema import CSV_COLUMNS


class TestEnsureDirectory:
    def test_creates_directory_if_not_exists(self, tmp_path):
        storage_dir = tmp_path / "new_dir" / "nested"
        storage = CsvStorage(storage_dir)
        assert not storage_dir.exists()
        storage.ensure_directory()
        assert storage_dir.exists()

    def test_does_not_raise_if_directory_already_exists(self, tmp_path):
        storage_dir = tmp_path / "existing"
        storage_dir.mkdir()
        storage = CsvStorage(storage_dir)
        # Should not raise
        storage.ensure_directory()
        assert storage_dir.exists()


class TestAppendRecord:
    def test_new_file_gets_header_row(self, tmp_path):
        storage = CsvStorage(tmp_path)
        ts = datetime(2024, 1, 15, 10, 30, 0)
        storage.append_record(timestamp=ts, status="Charging", capacity=75)

        csv_file = tmp_path / "2024-01-15.csv"
        assert csv_file.exists()

        rows = list(csv.reader(csv_file.open()))
        assert rows[0] == list(CSV_COLUMNS)

    def test_new_file_data_row_after_header(self, tmp_path):
        storage = CsvStorage(tmp_path)
        ts = datetime(2024, 1, 15, 10, 30, 0)
        storage.append_record(timestamp=ts, status="Charging", capacity=75)

        csv_file = tmp_path / "2024-01-15.csv"
        rows = list(csv.reader(csv_file.open()))
        assert rows[1] == ["2024-01-15 10:30:00", "Charging", "75"]

    def test_appending_to_existing_file_does_not_duplicate_header(self, tmp_path):
        storage = CsvStorage(tmp_path)
        ts1 = datetime(2024, 1, 15, 10, 0, 0)
        ts2 = datetime(2024, 1, 15, 11, 0, 0)
        storage.append_record(timestamp=ts1, status="Charging", capacity=80)
        storage.append_record(timestamp=ts2, status="Discharging", capacity=70)

        csv_file = tmp_path / "2024-01-15.csv"
        rows = list(csv.reader(csv_file.open()))
        # Only one header row at index 0
        assert rows[0] == list(CSV_COLUMNS)
        assert rows[1] == ["2024-01-15 10:00:00", "Charging", "80"]
        assert rows[2] == ["2024-01-15 11:00:00", "Discharging", "70"]
        assert len(rows) == 3

    def test_day_rollover_writes_to_new_file(self, tmp_path):
        storage = CsvStorage(tmp_path)
        ts_day1 = datetime(2024, 1, 15, 23, 59, 0)
        ts_day2 = datetime(2024, 1, 16, 0, 1, 0)
        storage.append_record(timestamp=ts_day1, status="Charging", capacity=90)
        storage.append_record(timestamp=ts_day2, status="Discharging", capacity=85)

        file_day1 = tmp_path / "2024-01-15.csv"
        file_day2 = tmp_path / "2024-01-16.csv"
        assert file_day1.exists()
        assert file_day2.exists()

    def test_day_rollover_each_file_has_header(self, tmp_path):
        storage = CsvStorage(tmp_path)
        ts_day1 = datetime(2024, 1, 15, 23, 0, 0)
        ts_day2 = datetime(2024, 1, 16, 1, 0, 0)
        storage.append_record(timestamp=ts_day1, status="Charging", capacity=90)
        storage.append_record(timestamp=ts_day2, status="Discharging", capacity=85)

        for filename in ["2024-01-15.csv", "2024-01-16.csv"]:
            rows = list(csv.reader((tmp_path / filename).open()))
            assert rows[0] == list(CSV_COLUMNS)
