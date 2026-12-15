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
        "--no-web",
        action="store_true",
        help="Use the matplotlib renderer instead of the desktop window (for headless/CI environments)",
    )
    args = parser.parse_args()

    if args.no_web:
        # Original matplotlib path
        loader = DataLoader(config.storage_path)
        records = loader.load(config.default_hours)
        if not records:
            print(f"No battery data found for the last {config.default_hours} hours.", file=sys.stderr)
            sys.exit(1)
        renderer = GraphRenderer(config)
        renderer.render(records)
        return

    # Desktop window (Qt WebEngine). Imported here so --no-web never loads Qt.
    from battery_graph.desktop.window import run

    sys.exit(run(config))


if __name__ == "__main__":
    main()
