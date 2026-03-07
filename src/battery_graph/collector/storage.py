import csv
from datetime import date, datetime
from pathlib import Path

from battery_graph.schema import CSV_COLUMNS, FILE_DATE_FORMAT


class CsvStorage:
    def __init__(self, storage_path: Path):
        self._storage_path = storage_path

    def ensure_directory(self) -> None:
        self._storage_path.mkdir(parents=True, exist_ok=True)

    def _file_for_date(self, d: date) -> Path:
        return self._storage_path / (d.strftime(FILE_DATE_FORMAT) + ".csv")

    def append_record(self, timestamp: datetime, status: str, capacity: int) -> None:
        target_file = self._file_for_date(timestamp.date())
        write_header = not target_file.exists()
        with target_file.open("a", newline="") as f:
            writer = csv.writer(f)
            if write_header:
                writer.writerow(CSV_COLUMNS)
            writer.writerow([timestamp.strftime("%Y-%m-%d %H:%M:%S"), status, capacity])
            f.flush()
