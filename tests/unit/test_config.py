import configparser
from pathlib import Path

import pytest

import battery_graph.config as config_module
from battery_graph.config import ConfigError, load_config


@pytest.fixture()
def no_config_file(tmp_path, monkeypatch):
    """Point _CONFIG_PATH at a non-existent file in tmp_path."""
    fake_path = tmp_path / "nonexistent.ini"
    monkeypatch.setattr(config_module, "_CONFIG_PATH", fake_path)
    return fake_path


def write_config(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


class TestDefaultConfig:
    def test_defaults_storage_path(self, no_config_file):
        cfg = load_config()
        assert cfg.storage_path == Path("~/battery_logs/").expanduser()

    def test_defaults_sampling_interval(self, no_config_file):
        cfg = load_config()
        assert cfg.sampling_interval == 60

    def test_defaults_retention_days(self, no_config_file):
        cfg = load_config()
        assert cfg.retention_days == 7

    def test_defaults_default_hours(self, no_config_file):
        cfg = load_config()
        assert cfg.default_hours == 24

    def test_defaults_low_battery_threshold(self, no_config_file):
        cfg = load_config()
        assert cfg.low_battery_threshold == 30

    def test_defaults_color_charging(self, no_config_file):
        cfg = load_config()
        assert cfg.color_charging == "green"

    def test_defaults_color_discharging(self, no_config_file):
        cfg = load_config()
        assert cfg.color_discharging == "yellow"

    def test_defaults_color_low_battery(self, no_config_file):
        cfg = load_config()
        assert cfg.color_low_battery == "red"

    def test_defaults_fallback_color(self, no_config_file):
        cfg = load_config()
        assert cfg.fallback_color == "gray"


class TestConfigOverrides:
    def test_storage_path_override(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, f"[battery_graph]\nstorage_path = {tmp_path}/data\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        cfg = load_config()
        assert cfg.storage_path == tmp_path / "data"

    def test_sampling_interval_override(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nsampling_interval = 120\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        cfg = load_config()
        assert cfg.sampling_interval == 120

    def test_retention_days_override(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nretention_days = 30\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        cfg = load_config()
        assert cfg.retention_days == 30

    def test_low_battery_threshold_override(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nlow_battery_threshold = 20\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        cfg = load_config()
        assert cfg.low_battery_threshold == 20


class TestRetentionDaysValidation:
    def test_negative_retention_days_raises(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nretention_days = -1\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        with pytest.raises(ConfigError):
            load_config()

    def test_zero_retention_days_raises(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nretention_days = 0\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        with pytest.raises(ConfigError):
            load_config()

    def test_non_integer_retention_days_raises(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nretention_days = abc\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        with pytest.raises(ConfigError):
            load_config()


class TestLowBatteryThresholdValidation:
    def test_threshold_above_100_raises(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nlow_battery_threshold = 101\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        with pytest.raises(ConfigError):
            load_config()

    def test_negative_threshold_raises(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nlow_battery_threshold = -1\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        with pytest.raises(ConfigError):
            load_config()

    def test_threshold_of_zero_is_valid(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nlow_battery_threshold = 0\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        cfg = load_config()
        assert cfg.low_battery_threshold == 0

    def test_threshold_of_100_is_valid(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nlow_battery_threshold = 100\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        cfg = load_config()
        assert cfg.low_battery_threshold == 100


class TestSamplingIntervalValidation:
    def test_non_integer_sampling_interval_raises(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nsampling_interval = abc\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        with pytest.raises(ConfigError):
            load_config()

    def test_zero_sampling_interval_raises(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nsampling_interval = 0\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        with pytest.raises(ConfigError):
            load_config()

    def test_negative_sampling_interval_raises(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nsampling_interval = -1\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        with pytest.raises(ConfigError):
            load_config()


class TestDefaultHoursValidation:
    def test_non_integer_default_hours_raises(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\ndefault_hours = not_a_number\n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        with pytest.raises(ConfigError):
            load_config()


class TestStoragePathValidation:
    def test_empty_storage_path_raises(self, tmp_path, monkeypatch):
        cfg_file = tmp_path / "config.ini"
        write_config(cfg_file, "[battery_graph]\nstorage_path =    \n")
        monkeypatch.setattr(config_module, "_CONFIG_PATH", cfg_file)
        with pytest.raises(ConfigError):
            load_config()
