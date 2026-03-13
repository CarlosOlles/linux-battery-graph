"""
Integration tests for the full battery_graph pipeline.

These tests exercise CsvStorage → DataLoader → GraphRenderer and
CsvStorage → RetentionManager end-to-end using tmp_path only.
No real battery hardware or ~/battery_logs/ is touched.
"""

import datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from battery_graph.collector.retention import RetentionManager
from battery_graph.collector.storage import CsvStorage
from battery_graph.config import Config
from battery_graph.visualizer.loader import DataLoader
from battery_graph.visualizer.renderer import GraphRenderer


@pytest.fixture()
def cfg(tmp_path):
    return Config(
        storage_path=tmp_path,
        sampling_interval=60,
        retention_days=7,
        default_hours=24,
        color_charging="green",
        color_discharging="yellow",
        color_low_battery="red",
        low_battery_threshold=30,
        fallback_color="gray",
    )


class TestStorageThenLoad:
    def test_load_returns_records_matching_what_was_written(self, tmp_path, cfg):
        storage = CsvStorage(tmp_path)
        storage.ensure_directory()

        now = datetime.datetime.now()
        ts1 = now - datetime.timedelta(minutes=30)
        ts2 = now - datetime.timedelta(minutes=20)
        ts3 = now - datetime.timedelta(minutes=10)

        storage.append_record(timestamp=ts1, status="Charging", capacity=70)
        storage.append_record(timestamp=ts2, status="Discharging", capacity=65)
        storage.append_record(timestamp=ts3, status="Full", capacity=99)

        loader = DataLoader(tmp_path)
        records = loader.load(hours=1)

        assert len(records) == 3
        capacities = [r.capacity for r in records]
        assert 70 in capacities
        assert 65 in capacities
        assert 99 in capacities

    def test_records_are_sorted_by_timestamp(self, tmp_path, cfg):
        storage = CsvStorage(tmp_path)
        storage.ensure_directory()

        now = datetime.datetime.now()
        # Write in reverse order
        ts_first = now - datetime.timedelta(minutes=40)
        ts_second = now - datetime.timedelta(minutes=20)

        storage.append_record(timestamp=ts_second, status="Charging", capacity=80)
        storage.append_record(timestamp=ts_first, status="Discharging", capacity=60)

        loader = DataLoader(tmp_path)
        records = loader.load(hours=1)

        assert len(records) == 2
        assert records[0].timestamp <= records[1].timestamp

    def test_end_to_end_write_load_render(self, tmp_path, cfg):
        storage = CsvStorage(tmp_path)
        storage.ensure_directory()

        now = datetime.datetime.now()
        ts = now - datetime.timedelta(minutes=15)
        storage.append_record(timestamp=ts, status="Charging", capacity=75)

        loader = DataLoader(tmp_path)
        records = loader.load(hours=1)
        assert len(records) >= 1

        renderer = GraphRenderer(config=cfg)
        with patch("matplotlib.pyplot.show") as mock_show:
            renderer.render(records)
            mock_show.assert_called_once()


class TestRetentionIntegration:
    def test_old_file_deleted_current_file_untouched(self, tmp_path):
        reference = datetime.date(2024, 1, 20)
        retention_days = 7

        # Old file: 10 days before reference → should be deleted
        old_file = tmp_path / "2024-01-10.csv"
        old_file.write_text("timestamp,status,capacity\n2024-01-10 12:00:00,Charging,80\n")

        # Current file: 2 days before reference → should be kept
        current_file = tmp_path / "2024-01-18.csv"
        current_file.write_text("timestamp,status,capacity\n2024-01-18 12:00:00,Discharging,60\n")

        manager = RetentionManager(
            storage_path=tmp_path,
            retention_days=retention_days,
            reference_date=reference,
        )
        deleted = manager.run_cleanup()

        assert deleted == 1
        assert not old_file.exists()
        assert current_file.exists()

    def test_cleanup_does_not_affect_loader_for_kept_files(self, tmp_path):
        reference = datetime.date(2024, 1, 20)

        # Write a file that will survive retention
        now = datetime.datetime.now()
        ts = now - datetime.timedelta(minutes=10)
        storage = CsvStorage(tmp_path)
        storage.ensure_directory()
        storage.append_record(timestamp=ts, status="Charging", capacity=88)

        # Write an old dated file that will be cleaned up
        old_file = tmp_path / "2020-01-01.csv"
        old_file.write_text("timestamp,status,capacity\n2020-01-01 00:00:00,Charging,50\n")

        manager = RetentionManager(
            storage_path=tmp_path,
            retention_days=7,
            reference_date=reference,
        )
        manager.run_cleanup()

        assert not old_file.exists()

        # The recent data written via CsvStorage is still loadable
        loader = DataLoader(tmp_path)
        records = loader.load(hours=1)
        assert any(r.capacity == 88 for r in records)

    def test_empty_directory_retention_returns_zero(self, tmp_path):
        manager = RetentionManager(
            storage_path=tmp_path,
            retention_days=7,
            reference_date=datetime.date(2024, 1, 20),
        )
        deleted = manager.run_cleanup()
        assert deleted == 0
