import argparse
import sys
import threading
import webbrowser

from battery_graph.config import ConfigError, load_config
from battery_graph.visualizer.loader import DataLoader
from battery_graph.visualizer.renderer import GraphRenderer
from battery_graph.visualizer.web_server import start_server


def main() -> None:
    try:
        config = load_config()
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Display battery level history as a graph")
    parser.parse_args()

    # Web mode
    stop_event = threading.Event()
    server, port = start_server(config, stop_event)
    url = f"http://localhost:{port}/"
    print(f"Serving at http://localhost:{port}")
    webbrowser.open(url)
    print("Press Ctrl-C to stop the server")
    try:
        stop_event.wait()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
    sys.exit(0)


if __name__ == "__main__":
    main()
