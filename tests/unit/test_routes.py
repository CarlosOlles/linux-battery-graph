"""
Tests for battery_graph.visualizer.routes, called directly with no server running.
"""

import ast
import importlib.resources
import json
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from battery_graph.config import Config
from battery_graph.schema import BatteryRecord
from battery_graph.visualizer import routes
from battery_graph.visualizer.routes import NOT_FOUND, Response, route


@pytest.fixture()
def config(tmp_path: Path) -> Config:
    return Config(storage_path=tmp_path, default_hours=24, low_battery_threshold=30)


@pytest.fixture()
def loader() -> MagicMock:
    mock = MagicMock()
    mock.load.return_value = []
    return mock


def _web_asset(name: str) -> bytes:
    return importlib.resources.files("battery_graph.web").joinpath(name).read_bytes()


class TestModuleIsQtAndHttpFree:
    def test_routes_imports_neither_http_server_nor_qt(self) -> None:
        tree = ast.parse(Path(routes.__file__).read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)
        for name in imported:
            assert not name.startswith("http"), name
            assert not name.startswith(("PyQt", "PySide", "Qt")), name


class TestStaticRoutes:
    def test_index_returns_html(self, config: Config, loader: MagicMock) -> None:
        response = route("/", "", config, loader)
        assert response == Response(200, "text/html", _web_asset("index.html"))

    def test_chart_logic_returns_javascript(self, config: Config, loader: MagicMock) -> None:
        response = route("/chart-logic.js", "", config, loader)
        assert response.status == 200
        assert response.content_type == "text/javascript"
        assert response.body == _web_asset("chart-logic.js")
        assert b"function segmentColor" in response.body

    def test_static_routes_do_not_load_data(self, config: Config, loader: MagicMock) -> None:
        route("/", "", config, loader)
        route("/chart-logic.js", "", config, loader)
        route("/vendor/chart.umd.min.js", "", config, loader)
        loader.load.assert_not_called()


class TestVendorRoutes:
    @pytest.mark.parametrize(
        ("path", "banner"),
        [
            ("/vendor/chart.umd.min.js", b"Chart.js v4.6.3"),
            ("/vendor/chartjs-adapter-date-fns.bundle.min.js", b"chartjs-adapter-date-fns v3.0.0"),
        ],
    )
    def test_vendored_library_is_served_as_javascript(
        self, config: Config, loader: MagicMock, path: str, banner: bytes
    ) -> None:
        response = route(path, "", config, loader)
        assert response.status == 200
        assert response.content_type == "text/javascript"
        vendor = importlib.resources.files("battery_graph.web").joinpath("vendor")
        assert response.body == vendor.joinpath(path.rsplit("/", 1)[1]).read_bytes()
        assert banner in response.body[:200]

    @pytest.mark.parametrize(
        "path",
        [
            "/vendor/",
            "/vendor/README.md",
            "/vendor/LICENSE-chart.js.md",
            "/vendor/chart.umd.min.js.map",
            "/vendor/../index.html",
            "/vendor/../../visualizer/routes.py",
        ],
    )
    def test_other_vendor_paths_are_not_found(
        self, config: Config, loader: MagicMock, path: str
    ) -> None:
        assert route(path, "", config, loader) == NOT_FOUND

    def test_index_loads_libraries_from_vendor_not_a_cdn(self) -> None:
        html = _web_asset("index.html").decode("utf-8")
        assert "https://" not in html
        assert "http://" not in html
        assert '<script src="/vendor/chart.umd.min.js"></script>' in html
        assert '<script src="/vendor/chartjs-adapter-date-fns.bundle.min.js"></script>' in html
        assert html.index("/vendor/chart.umd.min.js") < html.index(
            "/vendor/chartjs-adapter-date-fns.bundle.min.js"
        )


class TestDataRoute:
    def test_returns_json_payload(self, config: Config, loader: MagicMock) -> None:
        loader.load.return_value = [
            BatteryRecord(timestamp=datetime(2026, 1, 2, 3, 4, 5), status="Discharging", capacity=55),
        ]
        response = route("/data", "", config, loader)
        assert response.status == 200
        assert response.content_type == "application/json"
        assert json.loads(response.body) == {
            "records": [
                {"timestamp": "2026-01-02T03:04:05", "status": "Discharging", "capacity": 55},
            ],
            "threshold": 30,
        }

    def test_empty_records(self, config: Config, loader: MagicMock) -> None:
        response = route("/data", "", config, loader)
        assert json.loads(response.body) == {"records": [], "threshold": 30}

    def test_default_hours_when_omitted(self, config: Config, loader: MagicMock) -> None:
        config.default_hours = 12
        route("/data", "", config, loader)
        loader.load.assert_called_once_with(12)

    def test_custom_hours(self, config: Config, loader: MagicMock) -> None:
        route("/data", "hours=48", config, loader)
        loader.load.assert_called_once_with(48)

    @pytest.mark.parametrize("query", ["hours=abc", "hours=", "hours=1.5", "other=3"])
    def test_invalid_or_missing_hours_falls_back_to_default(
        self, config: Config, loader: MagicMock, query: str
    ) -> None:
        route("/data", query, config, loader)
        loader.load.assert_called_once_with(config.default_hours)

    def test_first_hours_value_wins(self, config: Config, loader: MagicMock) -> None:
        route("/data", "hours=6&hours=48", config, loader)
        loader.load.assert_called_once_with(6)


class TestUnknownRoute:
    @pytest.mark.parametrize("path", ["/unknown", "/shutdown", "/index.html", ""])
    def test_returns_404(self, config: Config, loader: MagicMock, path: str) -> None:
        response = route(path, "", config, loader)
        assert response.status == 404
        assert response.body == b""
        loader.load.assert_not_called()
