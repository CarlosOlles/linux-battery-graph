import csv
import logging
from datetime import datetime, timedelta
from pathlib import Path

from battery_graph.schema import BatteryRecord, CSV_COLUMNS, TIMESTAMP_FORMAT, FILE_DATE_FORMAT

logger = logging.getLogger(__name__)


class DataLoader:
    def __init__(self, storage_path: Path) -> None:
        self._storage_path = storage_path

    def load(self, hours: int) -> list[BatteryRecord]:
        start_datetime = datetime.now() - timedelta(hours=hours)
        start_date = start_datetime.date()
        end_date = datetime.today().date()

        records: list[BatteryRecord] = []

        current_date = start_date
        while current_date <= end_date:
            filename = current_date.strftime(FILE_DATE_FORMAT) + ".csv"
            filepath = self._storage_path / filename

            if filepath.exists():
                records.extend(self._read_file(filepath, start_datetime))

            current_date += timedelta(days=1)

        records.sort(key=lambda r: r.timestamp)
        return records

    def _read_file(self, filepath: Path, start_datetime: datetime) -> list[BatteryRecord]:
        results: list[BatteryRecord] = []

        try:
            with filepath.open(newline="") as f:
                reader = csv.DictReader(f, fieldnames=CSV_COLUMNS)
                for row in reader:
                    # Skip header row
                    if row["timestamp"] == "timestamp":
                        continue

                    try:
                        timestamp = datetime.strptime(row["timestamp"], TIMESTAMP_FORMAT)
                    except (ValueError, KeyError) as exc:
                        logger.debug("Skipping malformed row in %s: %s — %s", filepath, row, exc)
                        continue

                    if timestamp < start_datetime:
                        continue

                    try:
                        capacity = int(row["capacity"])
                    except (ValueError, KeyError) as exc:
                        logger.debug("Skipping row with bad capacity in %s: %s — %s", filepath, row, exc)
                        continue

                    status = row.get("status", "Unknown")
                    results.append(BatteryRecord(timestamp=timestamp, status=status, capacity=capacity))

        except OSError as exc:
            logger.debug("Could not read file %s: %s", filepath, exc)

        return results
