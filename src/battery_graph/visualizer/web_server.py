import importlib.resources
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from battery_graph.config import Config


class BatteryRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            self._serve_index()
        else:
            self.send_response(404)
            self.end_headers()

    def _serve_index(self) -> None:
        content = importlib.resources.files("battery_graph.web").joinpath("index.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args: object) -> None:
        pass


class BatteryHTTPServer(ThreadingHTTPServer):
    pass


def start_server(config: Config, stop_event: threading.Event) -> tuple[BatteryHTTPServer, int]:
    server = BatteryHTTPServer(("localhost", 0), BatteryRequestHandler)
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
