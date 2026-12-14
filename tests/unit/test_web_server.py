"""
Tests for BatteryHTTPServer and start_server().
"""

import json
import threading
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from battery_graph.config import Config
from battery_graph.visualizer.web_server import start_server


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def config(tmp_path: Path) -> Config:
    """Minimal Config with an empty storage directory."""
    return Config(
        storage_path=tmp_path,
        default_hours=24,
        low_battery_threshold=30,
    )


@pytest.fixture()
def server_and_port(config: Config):
    """Start a real server bound to an ephemeral port; shut it down after the test."""
    stop_event = threading.Event()
    server, port = start_server(config, stop_event)
    yield server, port, stop_event
    server.shutdown()


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def get(port: int, path: str):
    """Make a GET request and return (status, headers, body_bytes)."""
    url = f"http://localhost:{port}{path}"
    req = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, exc.read()


def post(port: int, path: str):
    """Make a body-less POST request (as navigator.sendBeacon does) and return (status, headers, body_bytes)."""
    url = f"http://localhost:{port}{path}"
    req = urllib.request.Request(url, data=b"", method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, exc.read()


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestStartServer:
    def test_start_server_returns_port(self, config: Config) -> None:
        stop_event = threading.Event()
        server, port = start_server(config, stop_event)
        try:
            assert isinstance(port, int)
            assert port > 0
        finally:
            server.shutdown()


class TestIndexRoute:
    def test_index_route_returns_html(self, server_and_port) -> None:
        server, port, _ = server_and_port
        status, headers, body = get(port, "/")
        assert status == 200
        assert "text/html" in headers.get("Content-Type", "")


class TestChartLogicRoute:
    def test_chart_logic_route_returns_javascript(self, server_and_port) -> None:
        server, port, _ = server_and_port
        status, headers, body = get(port, "/chart-logic.js")
        assert status == 200
        assert "text/javascript" in headers.get("Content-Type", "")
        assert b"function segmentColor" in body


class TestDataRoute:
    def test_data_route_returns_json(self, server_and_port) -> None:
        server, port, _ = server_and_port
        status, headers, body = get(port, "/data")
        assert status == 200
        assert "application/json" in headers.get("Content-Type", "")
        payload = json.loads(body)
        assert "records" in payload
        assert isinstance(payload["records"], list)
        assert "threshold" in payload
        assert isinstance(payload["threshold"], int)

    def test_data_route_default_hours(self, config: Config) -> None:
        """When hours is omitted, DataLoader.load is called with config.default_hours."""
        config.default_hours = 12
        stop_event = threading.Event()
        server, port = start_server(config, stop_event)
        try:
            with patch.object(server.data_loader, "load", return_value=[]) as mock_load:
                get(port, "/data")
            mock_load.assert_called_once_with(12)
        finally:
            server.shutdown()

    def test_data_route_custom_hours(self, config: Config) -> None:
        """GET /data?hours=48 calls DataLoader.load(48)."""
        stop_event = threading.Event()
        server, port = start_server(config, stop_event)
        try:
            with patch.object(server.data_loader, "load", return_value=[]) as mock_load:
                get(port, "/data?hours=48")
            mock_load.assert_called_once_with(48)
        finally:
            server.shutdown()


class TestShutdownRoute:
    def test_shutdown_sets_stop_event(self, config: Config) -> None:
        """GET /shutdown sets the stop_event."""
        stop_event = threading.Event()
        server, port = start_server(config, stop_event)
        try:
            assert not stop_event.is_set()
            get(port, "/shutdown")
            assert stop_event.is_set()
        finally:
            server.shutdown()

    def test_post_shutdown_returns_200_and_sets_stop_event(self, server_and_port) -> None:
        """POST /shutdown (sent by navigator.sendBeacon on pagehide) stops the server."""
        _, port, stop_event = server_and_port
        status, _, _ = post(port, "/shutdown")
        assert status == 200
        assert stop_event.is_set()

    def test_post_to_other_path_is_rejected_without_stopping(self, server_and_port) -> None:
        """POST to any path other than /shutdown returns an error and leaves the server running."""
        _, port, stop_event = server_and_port
        status, _, _ = post(port, "/data")
        assert status in (404, 405)
        assert not stop_event.is_set()


class TestUnknownRoute:
    def test_unknown_route_returns_404(self, server_and_port) -> None:
        server, port, _ = server_and_port
        status, _, _ = get(port, "/unknown")
        assert status == 404
