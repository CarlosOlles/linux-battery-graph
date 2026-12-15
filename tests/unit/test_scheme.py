"""
Tests for battery_graph.desktop.scheme: the battery:// Qt WebEngine scheme.

They run headless (QT_QPA_PLATFORM=offscreen) and are skipped when
PyQtWebEngine is not installed. On Windows, Qt WebEngine 5.15 crashes on the
offscreen platform, so there the native platform is used instead; the page
under test has no view, so no window opens either way.
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest

pytest.importorskip(
    "PyQt5.QtWebEngineWidgets",
    reason="PyQtWebEngine is not installed; the battery:// scheme tests need it",
)

from PyQt5.QtCore import QByteArray, QEventLoop, QObject, QTimer, QUrl  # noqa: E402
from PyQt5.QtWebEngineCore import QWebEngineUrlRequestJob, QWebEngineUrlScheme  # noqa: E402
from PyQt5.QtWebEngineWidgets import QWebEnginePage, QWebEngineProfile  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

from battery_graph.config import Config  # noqa: E402
from battery_graph.desktop import scheme  # noqa: E402
from battery_graph.schema import BatteryRecord  # noqa: E402

_TIMEOUT_MS = 30_000


@pytest.fixture(scope="module")
def qapp():
    if sys.platform != "win32":
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    # Chromium's sandbox is unavailable in some CI containers and WSL.
    os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
    if QApplication.instance() is None:
        scheme.register_scheme()
        app = QApplication(["test_scheme"])
    else:
        app = QApplication.instance()
        if QWebEngineUrlScheme.schemeByName(scheme.SCHEME_NAME).name() != scheme.SCHEME_NAME:
            pytest.skip("a QApplication was created before the battery:// scheme was registered")
    yield app


@pytest.fixture()
def config(tmp_path: Path) -> Config:
    return Config(storage_path=tmp_path, default_hours=24, low_battery_threshold=30)


@pytest.fixture()
def loader() -> MagicMock:
    mock = MagicMock()
    mock.load.return_value = [
        BatteryRecord(timestamp=datetime(2026, 1, 1, 12, 0, 0), status="Discharging", capacity=80)
    ]
    return mock


# ---------------------------------------------------------------------------
# Handler mapping, with a stand-in request job (no page, no network stack)
# ---------------------------------------------------------------------------


class FakeJob(QObject):
    """The subset of QWebEngineUrlRequestJob the handler uses."""

    def __init__(self, url: str, method: bytes = b"GET") -> None:
        super().__init__()
        self._url = QUrl(url)
        self._method = method
        self.replied: tuple[bytes, bytes] | None = None
        self.failed: int | None = None

    def requestUrl(self) -> QUrl:  # noqa: N802
        return self._url

    def requestMethod(self) -> QByteArray:  # noqa: N802
        return QByteArray(self._method)

    def reply(self, content_type: bytes, device) -> None:
        self.replied = (bytes(content_type), bytes(device.readAll()))

    def fail(self, error) -> None:
        self.failed = error


def _handle(config: Config, loader: MagicMock, url: str, method: bytes = b"GET") -> FakeJob:
    job = FakeJob(url, method)
    scheme.BatterySchemeHandler(config, loader).requestStarted(job)
    return job


class TestHandlerMapping:
    def test_root_replies_with_index_html(self, qapp, config, loader) -> None:
        job = _handle(config, loader, "battery://app/")
        assert job.failed is None
        content_type, body = job.replied
        assert content_type == b"text/html"
        assert b"<html" in body.lower()

    def test_chart_logic_replies_with_javascript(self, qapp, config, loader) -> None:
        job = _handle(config, loader, "battery://app/chart-logic.js")
        assert job.replied[0] == b"text/javascript"

    def test_data_passes_the_query_to_the_router(self, qapp, config, loader) -> None:
        job = _handle(config, loader, "battery://app/data?hours=1")
        content_type, body = job.replied
        assert content_type == b"application/json"
        payload = json.loads(body)
        assert payload["threshold"] == 30
        assert payload["records"][0]["capacity"] == 80
        loader.load.assert_called_once_with(1)

    @pytest.mark.parametrize(
        "url",
        [
            "battery://app/nope",
            "battery://app/index.html",
            "battery://app/__init__.py",
            "battery://app/../config.py",
            "battery://app/%2e%2e/config.py",
            "battery://app/..%2f..%2fschema.py",
            "battery://other/",
        ],
    )
    def test_unknown_paths_fail_with_not_found(self, qapp, config, loader, url) -> None:
        job = _handle(config, loader, url)
        assert job.replied is None
        assert job.failed == QWebEngineUrlRequestJob.UrlNotFound

    def test_non_get_requests_are_denied(self, qapp, config, loader) -> None:
        job = _handle(config, loader, "battery://app/data", method=b"POST")
        assert job.failed == QWebEngineUrlRequestJob.RequestDenied
        loader.load.assert_not_called()

    def test_router_errors_fail_the_request(self, qapp, config, loader) -> None:
        loader.load.side_effect = OSError("disk gone")
        job = _handle(config, loader, "battery://app/data?hours=1")
        assert job.failed == QWebEngineUrlRequestJob.RequestFailed


class TestFetchShim:
    def test_install_handler_adds_the_fetch_shim_once(self, qapp, config, loader) -> None:
        profile = QWebEngineProfile()
        scheme.install_handler(profile, config, loader)
        scheme._install_fetch_shim(profile)
        assert len(profile.scripts().findScripts(scheme.FETCH_SHIM_NAME)) == 1
        profile.deleteLater()


class TestRegistration:
    def test_scheme_is_registered_secure_and_cors_enabled(self, qapp) -> None:
        registered = QWebEngineUrlScheme.schemeByName(scheme.SCHEME_NAME)
        assert registered.name() == scheme.SCHEME_NAME
        flags = int(registered.flags())
        assert flags & int(QWebEngineUrlScheme.SecureScheme)
        assert flags & int(QWebEngineUrlScheme.CorsEnabled)

    def test_registering_twice_is_harmless(self, qapp) -> None:
        scheme.register_scheme()


# ---------------------------------------------------------------------------
# End to end through a real (offscreen) QWebEnginePage
# ---------------------------------------------------------------------------


def _wait(signal, timeout_ms: int = _TIMEOUT_MS) -> list:
    """Run the event loop until ``signal`` fires; return its arguments."""
    loop = QEventLoop()
    received: list = []

    def on_signal(*args) -> None:
        received.extend(args)
        loop.quit()

    signal.connect(on_signal)
    QTimer.singleShot(timeout_ms, loop.quit)
    loop.exec_()
    signal.disconnect(on_signal)
    if not received:
        pytest.fail(f"timed out after {timeout_ms} ms")
    return received


def _call(method, *args) -> object:
    """Call a QWebEnginePage method that answers through a callback."""
    loop = QEventLoop()
    result: list = []

    def callback(value) -> None:
        result.append(value)
        loop.quit()

    method(*args, callback)
    QTimer.singleShot(_TIMEOUT_MS, loop.quit)
    loop.exec_()
    if not result:
        pytest.fail("timed out waiting for the page")
    return result[0]


@pytest.fixture()
def page(qapp, config, loader):
    profile = QWebEngineProfile()  # off the record: no files on disk
    scheme.install_handler(profile, config, loader)
    # Pass the parent too: QWebEnginePage(profile) alone picks the
    # QWebEnginePage(parent: QObject) overload and uses the default profile.
    web_page = QWebEnginePage(profile, None)
    yield web_page
    web_page.deleteLater()
    profile.deleteLater()


def _load(page: QWebEnginePage, url: str) -> bool:
    page.load(QUrl(url))
    (ok,) = _wait(page.loadFinished)
    return ok


class TestThroughWebEngine:
    def test_root_loads_the_graph_page(self, page) -> None:
        assert _load(page, "battery://app/")
        html = _call(page.toHtml)
        assert "<canvas" in html

    def test_data_url_returns_json(self, page, loader) -> None:
        assert _load(page, "battery://app/data?hours=1")
        payload = json.loads(_call(page.toPlainText))
        assert payload["threshold"] == 30
        assert payload["records"][0]["status"] == "Discharging"
        loader.load.assert_any_call(1)

    def test_page_can_fetch_data_from_its_own_origin(self, page) -> None:
        assert _load(page, "battery://app/")
        page.runJavaScript(
            "fetch('/data?hours=1')"
            ".then(r => r.json())"
            ".then(j => { document.title = 'fetched:' + j.records.length; },"
            "      e => { document.title = 'error:' + e; });"
        )
        title = page.title()
        while not title.startswith(("fetched:", "error:")):
            (title,) = _wait(page.titleChanged)
        assert title == "fetched:1"

    def test_page_fetch_of_an_unknown_path_is_not_ok(self, page) -> None:
        assert _load(page, "battery://app/")
        page.runJavaScript(
            "fetch('/nope').then(r => { document.title = 'status:' + r.status; },"
            "                    e => { document.title = 'error:' + e.name; });"
        )
        title = page.title()
        while not title.startswith(("status:", "error:")):
            (title,) = _wait(page.titleChanged)
        assert title == "error:TypeError"

    def test_unknown_path_fails_to_load(self, page) -> None:
        assert not _load(page, "battery://app/does-not-exist")
