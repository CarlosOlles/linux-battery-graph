from datetime import datetime

from battery_graph.schema import FILE_PATTERN, VALID_STATUSES, BatteryRecord


class TestFilePattern:
    def test_matches_valid_filename(self):
        assert FILE_PATTERN.match("2024-01-15.csv")

    def test_matches_another_valid_date(self):
        assert FILE_PATTERN.match("2000-12-31.csv")

    def test_rejects_non_date_name(self):
        assert FILE_PATTERN.match("notadate.csv") is None

    def test_rejects_single_digit_month(self):
        assert FILE_PATTERN.match("2024-1-5.csv") is None

    def test_rejects_wrong_extension(self):
        assert FILE_PATTERN.match("2024-01-15.txt") is None

    def test_rejects_no_extension(self):
        assert FILE_PATTERN.match("2024-01-15") is None

    def test_rejects_extra_prefix(self):
        assert FILE_PATTERN.match("foo2024-01-15.csv") is None

    def test_rejects_extra_suffix(self):
        assert FILE_PATTERN.match("2024-01-15.csv.bak") is None


class TestValidStatuses:
    def test_contains_charging(self):
        assert "Charging" in VALID_STATUSES

    def test_contains_discharging(self):
        assert "Discharging" in VALID_STATUSES

    def test_contains_full(self):
        assert "Full" in VALID_STATUSES

    def test_contains_unknown(self):
        assert "Unknown" in VALID_STATUSES

    def test_exact_members(self):
        assert VALID_STATUSES == frozenset({"Charging", "Discharging", "Full", "Unknown"})

    def test_is_frozenset(self):
        assert isinstance(VALID_STATUSES, frozenset)


class TestBatteryRecord:
    def test_instantiation(self):
        ts = datetime(2024, 1, 15, 10, 30, 0)
        record = BatteryRecord(timestamp=ts, status="Charging", capacity=75)
        assert record.timestamp == ts
        assert record.status == "Charging"
        assert record.capacity == 75

    def test_fields_are_accessible(self):
        ts = datetime(2024, 6, 1, 8, 0, 0)
        record = BatteryRecord(timestamp=ts, status="Discharging", capacity=50)
        assert record.timestamp is ts
        assert record.status == "Discharging"
        assert record.capacity == 50
