from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import matplotlib.pyplot as plt
import pytest

from battery_graph.config import Config
from battery_graph.schema import BatteryRecord
from battery_graph.visualizer.renderer import GraphRenderer, color_for_record


@pytest.fixture()
def cfg():
    return Config(
        storage_path=Path("/tmp/battery_test"),
        sampling_interval=60,
        retention_days=7,
        default_hours=24,
        color_charging="green",
        color_discharging="yellow",
        color_low_battery="red",
        low_battery_threshold=30,
        fallback_color="gray",
    )


def make_record(capacity: int, status: str) -> BatteryRecord:
    return BatteryRecord(
        timestamp=datetime(2024, 1, 15, 12, 0, 0),
        status=status,
        capacity=capacity,
    )


class TestColorForRecord:
    def test_below_threshold_returns_low_battery_color(self, cfg):
        record = make_record(capacity=20, status="Discharging")
        assert color_for_record(record, cfg) == cfg.color_low_battery

    def test_below_threshold_regardless_of_status_charging(self, cfg):
        record = make_record(capacity=10, status="Charging")
        assert color_for_record(record, cfg) == cfg.color_low_battery

    def test_charging_above_threshold_returns_charging_color(self, cfg):
        record = make_record(capacity=80, status="Charging")
        assert color_for_record(record, cfg) == cfg.color_charging

    def test_discharging_above_threshold_returns_discharging_color(self, cfg):
        record = make_record(capacity=60, status="Discharging")
        assert color_for_record(record, cfg) == cfg.color_discharging

    def test_full_status_above_threshold_returns_charging_color(self, cfg):
        # Full maps to color_charging per production code
        record = make_record(capacity=100, status="Full")
        assert color_for_record(record, cfg) == cfg.color_charging

    def test_unknown_status_above_threshold_returns_fallback_color(self, cfg):
        record = make_record(capacity=50, status="Unknown")
        assert color_for_record(record, cfg) == cfg.fallback_color

    def test_exactly_at_threshold_is_not_low_battery(self, cfg):
        # capacity == threshold: condition is `< threshold`, so equal is NOT low battery
        record = make_record(capacity=cfg.low_battery_threshold, status="Discharging")
        assert color_for_record(record, cfg) == cfg.color_discharging

    def test_discharging_above_threshold_returns_literal_yellow(self, cfg):
        record = make_record(capacity=60, status="Discharging")
        assert color_for_record(record, cfg) == "yellow"

    def test_charging_above_threshold_returns_literal_green(self, cfg):
        record = make_record(capacity=80, status="Charging")
        assert color_for_record(record, cfg) == "green"

    def test_below_threshold_returns_literal_red(self, cfg):
        record = make_record(capacity=10, status="Discharging")
        assert color_for_record(record, cfg) == "red"


class TestGraphRendererRender:
    def test_empty_records_does_not_call_show(self, cfg):
        renderer = GraphRenderer(config=cfg)
        with patch("matplotlib.pyplot.show") as mock_show:
            renderer.render([])
            mock_show.assert_not_called()

    def test_empty_records_writes_to_stderr(self, cfg, capsys):
        renderer = GraphRenderer(config=cfg)
        with patch("matplotlib.pyplot.show"):
            renderer.render([])
        captured = capsys.readouterr()
        assert captured.err != ""

    def test_valid_records_calls_show_once(self, cfg):
        renderer = GraphRenderer(config=cfg)
        records = [
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 0, 0), status="Charging", capacity=70),
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 1, 0), status="Charging", capacity=71),
        ]
        with patch("matplotlib.pyplot.show") as mock_show:
            renderer.render(records)
            mock_show.assert_called_once()

    def test_single_record_calls_show_once(self, cfg):
        renderer = GraphRenderer(config=cfg)
        records = [
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 0, 0), status="Discharging", capacity=55),
        ]
        with patch("matplotlib.pyplot.show") as mock_show:
            renderer.render(records)
            mock_show.assert_called_once()

    def test_mixed_status_records_calls_show_once(self, cfg):
        renderer = GraphRenderer(config=cfg)
        records = [
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 0, 0), status="Charging", capacity=80),
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 1, 0), status="Discharging", capacity=50),
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 2, 0), status="Unknown", capacity=15),
        ]
        with patch("matplotlib.pyplot.show") as mock_show:
            renderer.render(records)
            mock_show.assert_called_once()

    def test_same_color_no_gap_produces_one_line(self, cfg):
        # All same color, no time gaps → single segment → one line
        renderer = GraphRenderer(config=cfg)
        records = [
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 0, 0), status="Charging", capacity=70),
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 1, 0), status="Charging", capacity=71),
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 2, 0), status="Charging", capacity=72),
        ]
        plt.close("all")
        renderer.render(records)
        ax = plt.gcf().axes[0]
        assert len(ax.lines) == 1

    def test_color_change_between_records_produces_two_lines(self, cfg):
        # Charging above threshold → green, then Discharging above threshold → yellow
        renderer = GraphRenderer(config=cfg)
        records = [
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 0, 0), status="Charging", capacity=80),
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 1, 0), status="Discharging", capacity=60),
        ]
        plt.close("all")
        renderer.render(records)
        ax = plt.gcf().axes[0]
        assert len(ax.lines) == 2

    def test_time_gap_above_threshold_produces_two_lines(self, cfg):
        # Two Discharging records with gap > 300 seconds → two segments
        renderer = GraphRenderer(config=cfg)
        records = [
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 0, 0), status="Discharging", capacity=60),
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 6, 0), status="Discharging", capacity=58),
        ]
        plt.close("all")
        renderer.render(records)
        ax = plt.gcf().axes[0]
        assert len(ax.lines) == 2

    def test_time_gap_below_threshold_produces_one_line(self, cfg):
        # Two Discharging records with gap < 300 seconds → one segment
        renderer = GraphRenderer(config=cfg)
        records = [
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 0, 0), status="Discharging", capacity=60),
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 4, 0), status="Discharging", capacity=58),
        ]
        plt.close("all")
        renderer.render(records)
        ax = plt.gcf().axes[0]
        assert len(ax.lines) == 1


class TestGraphRendererAxesProperties:
    def test_ylim_is_0_to_100(self, cfg):
        renderer = GraphRenderer(config=cfg)
        records = [
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 0, 0), status="Charging", capacity=70),
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 1, 0), status="Charging", capacity=71),
        ]
        plt.close("all")
        renderer.render(records)
        ax = plt.gcf().axes[0]
        assert ax.get_ylim() == (0.0, 100.0)

    def test_ylabel_is_battery_percent(self, cfg):
        renderer = GraphRenderer(config=cfg)
        records = [
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 0, 0), status="Charging", capacity=70),
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 1, 0), status="Charging", capacity=71),
        ]
        plt.close("all")
        renderer.render(records)
        ax = plt.gcf().axes[0]
        assert ax.get_ylabel() == "Battery (%)"

    def test_title_is_battery_level_over_time(self, cfg):
        renderer = GraphRenderer(config=cfg)
        records = [
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 0, 0), status="Charging", capacity=70),
            BatteryRecord(timestamp=datetime(2024, 1, 15, 10, 1, 0), status="Charging", capacity=71),
        ]
        plt.close("all")
        renderer.render(records)
        ax = plt.gcf().axes[0]
        assert ax.get_title() == "Battery Level Over Time"
