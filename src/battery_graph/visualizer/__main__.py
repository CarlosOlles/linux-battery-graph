import argparse
import sys

from battery_graph.config import ConfigError, load_config
from battery_graph.visualizer.loader import DataLoader
from battery_graph.visualizer.renderer import GraphRenderer


def main() -> None:
    try:
        config = load_config()
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Display battery level history as a graph")
    parser.add_argument(
        "--hours",
        type=int,
        default=config.default_hours,
        help="Number of hours of history to display (default: %(default)s)",
    )
    args = parser.parse_args()

    loader = DataLoader(config.storage_path)
    records = loader.load(args.hours)

    if not records:
        print(f"No battery data found for the last {args.hours} hours.", file=sys.stderr)
        sys.exit(1)

    renderer = GraphRenderer(config)
    renderer.render(records)


if __name__ == "__main__":
    main()
