"""Transport-independent request routing for the battery graph page.

Maps a request path and query string to the content the page needs (the HTML
page, its JavaScript, the vendored chart libraries and the JSON data). It
imports neither ``http.server`` nor Qt: the desktop window serves these
responses through its custom URL scheme handler, and the routing stays
testable without a GUI.
"""

import importlib.resources
import json
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import parse_qs

from battery_graph.config import Config
from battery_graph.schema import BatteryRecord


@dataclass(frozen=True)
class Response:
    """A routed response: HTTP-style status code, content type and body bytes.

    ``content_type`` is empty when the response has no body (404).
    """

    status: int
    content_type: str
    body: bytes


class RecordLoader(Protocol):
    def load(self, hours: int) -> list[BatteryRecord]: ...


_STATIC_ROUTES: dict[str, tuple[str, str]] = {
    "/": ("index.html", "text/html"),
    "/chart-logic.js": ("chart-logic.js", "text/javascript"),
    # Pinned third-party libraries bundled with the package (see web/vendor/README.md).
    "/vendor/chart.umd.min.js": ("vendor/chart.umd.min.js", "text/javascript"),
    "/vendor/chartjs-adapter-date-fns.bundle.min.js": (
        "vendor/chartjs-adapter-date-fns.bundle.min.js",
        "text/javascript",
    ),
}

NOT_FOUND = Response(404, "", b"")


def route(path: str, query: str, config: Config, loader: RecordLoader) -> Response:
    """Return the response for ``path`` with the raw (undecoded) ``query`` string."""
    if path in _STATIC_ROUTES:
        name, content_type = _STATIC_ROUTES[path]
        return Response(200, content_type, _read_web_asset(name))
    if path == "/data":
        return _data(parse_qs(query), config, loader)
    return NOT_FOUND


def _read_web_asset(name: str) -> bytes:
    resource = importlib.resources.files("battery_graph.web")
    for part in name.split("/"):
        resource = resource.joinpath(part)
    return resource.read_bytes()


def _requested_hours(query: dict[str, list[str]], default_hours: int) -> int:
    try:
        return int(query["hours"][0])
    except (KeyError, ValueError, IndexError):
        return default_hours


def _data(query: dict[str, list[str]], config: Config, loader: RecordLoader) -> Response:
    records = loader.load(_requested_hours(query, config.default_hours))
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
    return Response(200, "application/json", json.dumps(payload).encode())
