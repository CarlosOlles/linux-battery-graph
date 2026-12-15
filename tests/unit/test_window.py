"""
Tests for battery_graph.desktop.window: the battery-graph desktop window.

They run headless (QT_QPA_PLATFORM=offscreen) and are skipped when
PyQtWebEngine is not installed. On Windows, Qt WebEngine 5.15 crashes on the
offscreen platform, so there the native platform is used instead; in-process
windows are marked WA_DontShowOnScreen so nothing appears on screen, while the
subprocess test of ``run()`` briefly shows the real window.
"""

import os
import subprocess
import sys
import textwrap
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest

pytest.importorskip(
    "PyQt5.QtWebEngineWidgets",
    reason="PyQtWebEngine is not installed; the desktop window tests need it",
)

from PyQt5.QtCore import QEventLoop, Qt, QTimer  # noqa: E402
from PyQt5.QtWebEngineCore import QWebEngineUrlScheme  # noqa: E402
from PyQt5.QtWebEngineWidgets import QWebEngineProfile  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

from battery_graph.config import Config  # noqa: E402
from battery_graph.desktop import scheme, window  # noqa: E402
from battery_graph.schema import BatteryRecord  # noqa: E402

_TIMEOUT_MS = 30_000


@pytest.fixture(scope="module")
def qapp():
    if sys.platform != "win32":
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
    if QApplication.instance() is None:
        scheme.register_scheme()
        app = QApplication(["test_window"])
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


@pytest.fixture()
def profile(qapp, config, loader):
    web_profile = QWebEngineProfile()  # off the record: no files on disk
    scheme.install_handler(web_profile, config, loader)
    yield web_profile
    web_profile.deleteLater()


@pytest.fixture()
def graph_window(profile):
    win = window.GraphWindow(profile)
    win.setAttribute(Qt.WA_DontShowOnScreen, True)
    yield win
    win.deleteLater()


def _wait(signal, timeout_ms: int = _TIMEOUT_MS) -> list:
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


class TestGraphWindow:
    def test_title_and_sizes(self, graph_window) -> None:
        assert graph_window.windowTitle() == "Battery graph"
        assert (graph_window.width(), graph_window.height()) == window.DEFAULT_SIZE
        minimum = graph_window.minimumSize()
        assert (minimum.width(), minimum.height()) == window.MINIMUM_SIZE

    def test_page_uses_the_given_profile(self, graph_window, profile) -> None:
        assert graph_window.view.page().profile() is profile
        assert graph_window.centralWidget() is graph_window.view

    def test_loads_the_graph_page_and_its_data(self, graph_window, loader) -> None:
        graph_window.load_graph()
        (ok,) = _wait(graph_window.view.loadFinished)
        assert ok
        assert graph_window.view.url() == scheme.APP_URL
        # The page asks for /data on load; the scheme handler answers it.
        page = graph_window.view.page()
        page.runJavaScript(
            "setTimeout(() => { document.title = 'canvas:' + "
            "(document.querySelector('canvas').style.display !== 'none'); }, 500);"
        )
        title = page.title()
        while not title.startswith("canvas:"):
            (title,) = _wait(page.titleChanged)
        assert title == "canvas:true"
        loader.load.assert_called()

    def test_closing_the_window_ends_the_event_loop_with_zero(self, qapp, graph_window) -> None:
        graph_window.show()
        QTimer.singleShot(200, graph_window.close)
        QTimer.singleShot(_TIMEOUT_MS, lambda: qapp.exit(99))  # safety net
        assert qapp.exec_() == 0


class TestSigint:
    def test_sigint_quits_the_application(self, qapp) -> None:
        import signal

        previous = signal.getsignal(signal.SIGINT)
        timer = window._quit_on_sigint(qapp)
        try:
            QTimer.singleShot(100, lambda: signal.raise_signal(signal.SIGINT))
            QTimer.singleShot(_TIMEOUT_MS, lambda: qapp.exit(99))
            assert qapp.exec_() == 0
        finally:
            timer.stop()
            timer.deleteLater()
            signal.signal(signal.SIGINT, previous)


_RUN_SCRIPT = textwrap.dedent(
    """
    import signal, sys, threading
    from pathlib import Path
    from battery_graph.config import Config
    from battery_graph.desktop.window import run

    # Ctrl-C from another thread a few seconds in, once the window is up.
    threading.Timer(4.0, lambda: signal.raise_signal(signal.SIGINT)).start()
    config = Config(storage_path=Path(sys.argv[1]), default_hours=24, low_battery_threshold=30)
    sys.exit(run(config, ["battery-graph"]))
    """
)


def test_run_exits_zero_on_ctrl_c(tmp_path: Path) -> None:
    """run() in its own process (it creates its own QApplication)."""
    env = dict(os.environ)
    if sys.platform != "win32":
        env["QT_QPA_PLATFORM"] = "offscreen"
    env.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
    result = subprocess.run(
        [sys.executable, "-c", _RUN_SCRIPT, str(tmp_path)],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "Traceback" not in result.stderr
