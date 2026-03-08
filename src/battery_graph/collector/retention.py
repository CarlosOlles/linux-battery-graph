import datetime
import logging
from pathlib import Path

from battery_graph.schema import FILE_DATE_FORMAT, FILE_PATTERN

logger = logging.getLogger(__name__)


class RetentionManager:
    def __init__(
        self,
        storage_path: Path,
        retention_days: int,
        reference_date: datetime.date = None,
    ):
        self._storage_path = storage_path
        self._retention_days = retention_days
        self._reference_date = (
            reference_date if reference_date is not None else datetime.datetime.today().date()
        )

    def run_cleanup(self) -> int:
        cutoff = self._reference_date - datetime.timedelta(days=self._retention_days)
        deleted = 0

        for entry in self._storage_path.iterdir():
            if not FILE_PATTERN.match(entry.name):
                continue
            try:
                file_date = datetime.datetime.strptime(entry.stem, FILE_DATE_FORMAT).date()
            except ValueError:
                continue
            if file_date < cutoff:
                try:
                    entry.unlink()
                    deleted += 1
                except OSError as exc:
                    logger.warning("Failed to delete old log file '%s': %s", entry, exc)

        logger.info("Cleaned up %d old battery log files", deleted)
        return deleted
