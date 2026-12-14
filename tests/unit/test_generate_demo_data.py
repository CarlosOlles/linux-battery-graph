import importlib.util
from datetime import datetime
from pathlib import Path

import pytest

from battery_graph.schema import VALID_STATUSES

_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "generate_demo_data.py"
_spec = importlib.util.spec_from_file_location("generate_demo_data", _SCRIPT)
demo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo)


class TestBuildRows:
    def test_profile_ending_in_gap_writes_no_gap_status(self):
        profile = [("Discharging", 50, 40, 10), ("Gap", 40, 40, 5)]
        rows = demo.build_rows(datetime(2026, 1, 1, 12, 0), profile)
        assert {status for _, status, _ in rows} <= VALID_STATUSES

    def test_default_profile_spans_ten_hours(self):
        end = datetime(2026, 1, 1, 20, 0)
        rows = demo.build_rows(end)
        assert rows[0][0] == datetime(2026, 1, 1, 10, 0)
        assert rows[-1][0] == end


class TestMain:
    def test_refuses_to_overwrite_an_existing_log(self, tmp_path):
        today = tmp_path / (datetime.now().strftime("%Y-%m-%d") + ".csv")
        today.write_text("real data\n")
        with pytest.raises(SystemExit):
            demo.main(["--out", str(tmp_path)])
        assert today.read_text() == "real data\n"

    def test_overwrites_an_existing_log_with_force(self, tmp_path):
        today = tmp_path / (datetime.now().strftime("%Y-%m-%d") + ".csv")
        today.write_text("real data\n")
        demo.main(["--out", str(tmp_path), "--force"])
        assert today.read_text().startswith("timestamp,status,capacity")

    def test_writes_into_an_empty_folder(self, tmp_path):
        demo.main(["--out", str(tmp_path)])
        assert list(tmp_path.glob("*.csv"))
