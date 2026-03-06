from pathlib import Path

from battery_graph.schema import VALID_STATUSES


class BatteryReadError(Exception):
    pass


class BatteryReader:
    def __init__(self, sysfs_path: Path = Path("/sys/class/power_supply/BAT0")):
        self._sysfs_path = sysfs_path

    def read_capacity(self) -> int:
        capacity_file = self._sysfs_path / "capacity"
        try:
            return int(capacity_file.read_text().strip())
        except (FileNotFoundError, PermissionError, ValueError, OSError) as exc:
            raise BatteryReadError(
                f"Failed to read battery capacity from '{capacity_file}': {exc}"
            ) from exc

    def read_status(self) -> str:
        status_file = self._sysfs_path / "status"
        try:
            raw = status_file.read_text().strip().title()
        except (FileNotFoundError, PermissionError, OSError) as exc:
            raise BatteryReadError(
                f"Failed to read battery status from '{status_file}': {exc}"
            ) from exc
        if raw not in VALID_STATUSES:
            return "Unknown"
        return raw
