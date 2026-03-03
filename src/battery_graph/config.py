import configparser
from dataclasses import dataclass, field
from pathlib import Path

_CONFIG_PATH = Path("~/.config/battery_graph/config.ini")


class ConfigError(Exception):
    pass


@dataclass
class Config:
    storage_path: Path
    sampling_interval: int = 60
    retention_days: int = 7
    default_hours: int = 24
    color_charging: str = "green"
    color_discharging: str = "yellow"
    color_low_battery: str = "red"
    low_battery_threshold: int = 30
    fallback_color: str = "gray"


def load_config() -> Config:
    parser = configparser.ConfigParser()
    parser.read(_CONFIG_PATH.expanduser())

    section = "battery_graph"

    def get(key: str, default: str) -> str:
        if parser.has_option(section, key):
            return parser.get(section, key)
        return default

    # --- storage_path ---
    raw_storage_path = get("storage_path", "~/battery_logs/")
    if not raw_storage_path.strip():
        raise ConfigError("Config error: 'storage_path' must not be empty.")
    storage_path = Path(raw_storage_path).expanduser()

    # --- sampling_interval ---
    raw_interval = get("sampling_interval", "60")
    try:
        sampling_interval = int(raw_interval)
    except ValueError:
        raise ConfigError(
            f"Config error: 'sampling_interval' must be an integer, got '{raw_interval}'."
        )
    if sampling_interval <= 0:
        raise ConfigError(
            f"Config error: 'sampling_interval' must be a positive integer, got {sampling_interval}."
        )

    # --- retention_days ---
    raw_retention = get("retention_days", "7")
    try:
        retention_days = int(raw_retention)
    except ValueError:
        raise ConfigError(
            f"Config error: 'retention_days' must be an integer, got '{raw_retention}'."
        )
    if retention_days <= 0:
        raise ConfigError(
            f"Config error: 'retention_days' must be a positive integer, got {retention_days}."
        )

    # --- default_hours ---
    raw_hours = get("default_hours", "24")
    try:
        default_hours = int(raw_hours)
    except ValueError:
        raise ConfigError(
            f"Config error: 'default_hours' must be an integer, got '{raw_hours}'."
        )

    # --- low_battery_threshold ---
    raw_threshold = get("low_battery_threshold", "30")
    try:
        low_battery_threshold = int(raw_threshold)
    except ValueError:
        raise ConfigError(
            f"Config error: 'low_battery_threshold' must be an integer, got '{raw_threshold}'."
        )
    if not (0 <= low_battery_threshold <= 100):
        raise ConfigError(
            f"Config error: 'low_battery_threshold' must be between 0 and 100, got {low_battery_threshold}."
        )

    # --- color values ---
    color_charging = get("color_charging", "green")
    if not color_charging.strip():
        raise ConfigError("Config error: 'color_charging' must not be empty.")

    color_discharging = get("color_discharging", "yellow")
    if not color_discharging.strip():
        raise ConfigError("Config error: 'color_discharging' must not be empty.")

    color_low_battery = get("color_low_battery", "red")
    if not color_low_battery.strip():
        raise ConfigError("Config error: 'color_low_battery' must not be empty.")

    fallback_color = get("fallback_color", "gray")
    if not fallback_color.strip():
        raise ConfigError("Config error: 'fallback_color' must not be empty.")

    return Config(
        storage_path=storage_path,
        sampling_interval=sampling_interval,
        retention_days=retention_days,
        default_hours=default_hours,
        color_charging=color_charging,
        color_discharging=color_discharging,
        color_low_battery=color_low_battery,
        low_battery_threshold=low_battery_threshold,
        fallback_color=fallback_color,
    )
