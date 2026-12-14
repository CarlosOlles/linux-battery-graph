import importlib.resources
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from battery_graph.config import Config
from battery_graph.visualizer.loader import DataLoader


class BatteryRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path == "/":
            self._serve_static("index.html", "text/html")
        elif path == "/chart-logic.js":
            self._serve_static("chart-logic.js", "text/javascript")
        elif path == "/data":
            self._serve_data(query)
        elif path == "/shutdown":
            self._serve_shutdown()
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self) -> None:
        # navigator.sendBeacon (fired by the page on pagehide) always sends POST.
        if urlparse(self.path).path == "/shutdown":
            self._serve_shutdown()
        else:
            self.send_response(405)
            self.send_header("Allow", "GET")
            self.send_header("Content-Length", "0")
            self.end_headers()

    def _serve_static(self, name: str, content_type: str) -> None:
        content = importlib.resources.files("battery_graph.web").joinpath(name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _serve_data(self, query: dict) -> None:
        config: Config = self.server.config
        if "hours" in query:
            try:
                hours = int(query["hours"][0])
            except (ValueError, IndexError):
                hours = config.default_hours
        else:
            hours = config.default_hours

        records = self.server.data_loader.load(hours)
        payload = {
            "records": [
                {
                    "timestamp": record.timestamp.isoformat(),
                    "status": record.status,
                    "capacity": record.capacity,
                }
                for record in records
            ],
            "threshold": config.low_battery_threshold,
        }
        body = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _serve_shutdown(self) -> None:
        self.send_response(200)
        self.end_headers()
        self.server.stop_event.set()

    def log_message(self, format: str, *args: object) -> None:
        pass


class BatteryHTTPServer(ThreadingHTTPServer):
    pass


def start_server(config: Config, stop_event: threading.Event) -> tuple[BatteryHTTPServer, int]:
    server = BatteryHTTPServer(("localhost", 0), BatteryRequestHandler)
    server.data_loader = DataLoader(config.storage_path)
    server.config = config
    server.stop_event = stop_event

    ready_event = threading.Event()

    def _run() -> None:
        ready_event.set()
        server.serve_forever()

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    ready_event.wait()

    port: int = server.server_address[1]
    return server, port
