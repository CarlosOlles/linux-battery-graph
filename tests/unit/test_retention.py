import datetime
import stat
from pathlib import Path

import pytest

from battery_graph.collector.retention import RetentionManager


def make_manager(storage_path, retention_days, reference_date):
    return RetentionManager(
        storage_path=storage_path,
        retention_days=retention_days,
        reference_date=reference_date,
    )


def touch_csv(directory: Path, filename: str) -> Path:
    f = directory / filename
    f.write_text("timestamp,status,capacity\n")
    return f


class TestRetentionCleanup:
    def test_file_older_than_retention_is_deleted(self, tmp_path):
        reference = datetime.date(2024, 1, 20)
        # cutoff = 2024-01-13; file at 2024-01-12 is before cutoff → deleted
        old_file = touch_csv(tmp_path, "2024-01-12.csv")
        manager = make_manager(tmp_path, retention_days=7, reference_date=reference)
        manager.run_cleanup()
        assert not old_file.exists()

    def test_file_within_retention_window_is_kept(self, tmp_path):
        reference = datetime.date(2024, 1, 20)
        # cutoff = 2024-01-13; file at 2024-01-15 is after cutoff → kept
        recent_file = touch_csv(tmp_path, "2024-01-15.csv")
        manager = make_manager(tmp_path, retention_days=7, reference_date=reference)
        manager.run_cleanup()
        assert recent_file.exists()

    def test_file_on_exact_cutoff_boundary_is_kept(self, tmp_path):
        reference = datetime.date(2024, 1, 20)
        # cutoff = 2024-01-13; file at 2024-01-13 is NOT before cutoff (equal) → kept
        boundary_file = touch_csv(tmp_path, "2024-01-13.csv")
        manager = make_manager(tmp_path, retention_days=7, reference_date=reference)
        manager.run_cleanup()
        assert boundary_file.exists()

    def test_non_csv_file_is_not_deleted(self, tmp_path):
        reference = datetime.date(2024, 1, 20)
        non_csv = tmp_path / "2024-01-01.txt"
        non_csv.write_text("some data")
        manager = make_manager(tmp_path, retention_days=7, reference_date=reference)
        manager.run_cleanup()
        assert non_csv.exists()

    def test_file_with_non_matching_name_is_not_deleted(self, tmp_path):
        reference = datetime.date(2024, 1, 20)
        weird_file = tmp_path / "notes.csv"
        weird_file.write_text("some notes")
        manager = make_manager(tmp_path, retention_days=7, reference_date=reference)
        manager.run_cleanup()
        assert weird_file.exists()

    def test_returns_count_of_deleted_files(self, tmp_path):
        reference = datetime.date(2024, 1, 20)
        touch_csv(tmp_path, "2024-01-10.csv")
        touch_csv(tmp_path, "2024-01-11.csv")
        touch_csv(tmp_path, "2024-01-15.csv")  # kept
        manager = make_manager(tmp_path, retention_days=7, reference_date=reference)
        deleted = manager.run_cleanup()
        assert deleted == 2

    def test_deletion_error_does_not_raise(self, tmp_path):
        """If a file cannot be deleted (e.g. permissions), cleanup should log and continue."""
        reference = datetime.date(2024, 1, 20)
        old_file = touch_csv(tmp_path, "2024-01-10.csv")

        # Make the file read-only so unlink may fail on some systems;
        # on Linux we also need to make the directory non-writable.
        old_file.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        tmp_path.chmod(stat.S_IRUSR | stat.S_IXUSR)  # remove write from dir

        try:
            manager = make_manager(tmp_path, retention_days=7, reference_date=reference)
            # Must not raise even if deletion fails
            manager.run_cleanup()
        finally:
            # Restore permissions so pytest can clean up tmp_path
            tmp_path.chmod(stat.S_IRWXU)
            old_file.chmod(stat.S_IRWXU)

    def test_reference_date_is_used_not_today(self, tmp_path):
        """Passing reference_date controls cutoff without needing to mock datetime.today."""
        # Use a far-future reference date so a "current" file is deleted
        reference = datetime.date(2099, 12, 31)
        today_ish = touch_csv(tmp_path, "2024-01-15.csv")
        manager = make_manager(tmp_path, retention_days=7, reference_date=reference)
        manager.run_cleanup()
        assert not today_ish.exists()
