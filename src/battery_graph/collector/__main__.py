import logging
import time
from datetime import datetime

from battery_graph.config import load_config
from battery_graph.collector.reader import BatteryReadError, BatteryReader
from battery_graph.collector.retention import RetentionManager
from battery_graph.collector.storage import CsvStorage

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    config = load_config()

    storage = CsvStorage(config.storage_path)
    storage.ensure_directory()

    retention = RetentionManager(config.storage_path, config.retention_days)
    retention.run_cleanup()

    reader = BatteryReader()

    try:
        while True:
            now = datetime.now()
            try:
                capacity = reader.read_capacity()
                status = reader.read_status()
            except BatteryReadError as exc:
                logger.warning("Could not read battery data: %s", exc)
                time.sleep(config.sampling_interval)
                continue

            storage.append_record(now, status, capacity)
            logger.info("Recorded: %d%% %s", capacity, status)
            time.sleep(config.sampling_interval)
    except KeyboardInterrupt:
        logger.info("Battery collector stopped by user.")


if __name__ == "__main__":
    main()
