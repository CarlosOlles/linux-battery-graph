import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from battery_graph.config import Config
from battery_graph.visualizer.loader import DataLoader
from battery_graph.visualizer.routes import Response, route


class BatteryRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/shutdown":
            # Only the browser tab needs this route, so it is not part of routes.py.
            self._serve_shutdown()
            return
        self._send(route(parsed.path, parsed.query, self.server.config, self.server.data_loader))

    def do_POST(self) -> None:
        # navigator.sendBeacon (fired by the page on pagehide) always sends POST.
        if urlparse(self.path).path == "/shutdown":
            self._serve_shutdown()
        else:
            self.send_response(405)
            self.send_header("Allow", "GET")
            self.send_header("Content-Length", "0")
            self.end_headers()

    def _send(self, response: Response) -> None:
        self.send_response(response.status)
        if response.content_type:
            self.send_header("Content-Type", response.content_type)
        self.send_header("Content-Length", str(len(response.body)))
        if response.content_type == "application/json":
            self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(response.body)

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
