import pytest

from battery_graph.collector.reader import BatteryReadError, BatteryReader


@pytest.fixture()
def sysfs_dir(tmp_path):
    """Return a tmp_path directory acting as a mock sysfs battery directory."""
    return tmp_path


def make_reader(sysfs_dir):
    return BatteryReader(sysfs_path=sysfs_dir)


class TestReadCapacity:
    def test_normal_capacity_returns_int(self, sysfs_dir):
        (sysfs_dir / "capacity").write_text("75\n")
        reader = make_reader(sysfs_dir)
        assert reader.read_capacity() == 75

    def test_capacity_without_trailing_newline(self, sysfs_dir):
        (sysfs_dir / "capacity").write_text("42")
        reader = make_reader(sysfs_dir)
        assert reader.read_capacity() == 42

    def test_zero_capacity_returns_integer_zero(self, sysfs_dir):
        (sysfs_dir / "capacity").write_text("0\n")
        reader = make_reader(sysfs_dir)
        assert reader.read_capacity() == 0

    def test_missing_capacity_file_raises(self, sysfs_dir):
        reader = make_reader(sysfs_dir)
        with pytest.raises(BatteryReadError):
            reader.read_capacity()

    def test_non_integer_capacity_raises(self, sysfs_dir):
        (sysfs_dir / "capacity").write_text("not_a_number\n")
        reader = make_reader(sysfs_dir)
        with pytest.raises(BatteryReadError):
            reader.read_capacity()


class TestReadStatus:
    def test_charging_status_returned(self, sysfs_dir):
        (sysfs_dir / "status").write_text("Charging\n")
        reader = make_reader(sysfs_dir)
        assert reader.read_status() == "Charging"

    def test_discharging_status_returned(self, sysfs_dir):
        (sysfs_dir / "status").write_text("Discharging\n")
        reader = make_reader(sysfs_dir)
        assert reader.read_status() == "Discharging"

    def test_full_status_returned(self, sysfs_dir):
        (sysfs_dir / "status").write_text("Full\n")
        reader = make_reader(sysfs_dir)
        assert reader.read_status() == "Full"

    def test_status_is_title_cased(self, sysfs_dir):
        (sysfs_dir / "status").write_text("charging\n")
        reader = make_reader(sysfs_dir)
        assert reader.read_status() == "Charging"

    def test_unknown_sysfs_status_normalized_to_unknown(self, sysfs_dir):
        (sysfs_dir / "status").write_text("SomeWeirdState\n")
        reader = make_reader(sysfs_dir)
        assert reader.read_status() == "Unknown"

    def test_missing_status_file_raises(self, sysfs_dir):
        reader = make_reader(sysfs_dir)
        with pytest.raises(BatteryReadError):
            reader.read_status()

    def test_unknown_status_does_not_raise(self, sysfs_dir):
        """Unknown sysfs status must not raise — it must return 'Unknown'."""
        (sysfs_dir / "status").write_text("Calibrating\n")
        reader = make_reader(sysfs_dir)
        result = reader.read_status()
        assert result == "Unknown"
