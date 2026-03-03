import re
from dataclasses import dataclass
from datetime import datetime

CSV_COLUMNS: tuple[str, ...] = ("timestamp", "status", "capacity")

TIMESTAMP_FORMAT: str = "%Y-%m-%d %H:%M:%S"

VALID_STATUSES: frozenset[str] = frozenset({"Charging", "Discharging", "Full", "Unknown"})

FILE_DATE_FORMAT: str = "%Y-%m-%d"

FILE_PATTERN: re.Pattern = re.compile(r"^\d{4}-\d{2}-\d{2}\.csv$")


@dataclass
class BatteryRecord:
    timestamp: datetime
    status: str
    capacity: int
