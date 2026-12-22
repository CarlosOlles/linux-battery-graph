"""The battery graph's own desktop window.

A ``QMainWindow`` whose central widget is a ``QWebEngineView`` showing
``battery://app/`` (see ``battery_graph.desktop.scheme``). Nothing listens on
a port and no browser is opened. Closing the window ends the event loop with
exit code 0; so does Ctrl-C (SIGINT) in the terminal that started it.
"""

from __future__ import annotations  # "X | None" hints on Python 3.9

import signal
import sys
from collections.abc import Sequence

from PyQt5 import sip
from PyQt5.QtCore import QTimer
from PyQt5.QtWebEngineWidgets import QWebEnginePage, QWebEngineProfile, QWebEngineView
from PyQt5.QtWidgets import QApplication, QMainWindow

from battery_graph.config import Config
from battery_graph.desktop.scheme import APP_URL, install_handler, register_scheme
from battery_graph.visualizer.loader import DataLoader
from battery_graph.visualizer.routes import RecordLoader

WINDOW_TITLE = "Battery graph"
DEFAULT_SIZE = (1100, 760)
# The page lays itself out down to this width (seven time-window buttons in
# one row, two summary columns); narrower than that, its text overlaps.
MINIMUM_SIZE = (480, 420)

# How often the event loop hands control back to Python, so a pending
# Ctrl-C handler runs promptly (Qt's C++ loop otherwise blocks it).
_SIGNAL_POLL_MS = 200


class GraphWindow(QMainWindow):
    """Main window: one web view showing the graph page from ``profile``."""

    def __init__(self, profile: QWebEngineProfile, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(WINDOW_TITLE)
        self.resize(*DEFAULT_SIZE)
        self.setMinimumSize(*MINIMUM_SIZE)

        self.view = QWebEngineView(self)
        # Pass the parent too: QWebEnginePage(profile) alone resolves to the
        # QWebEnginePage(parent) overload in PyQt5 and uses the default profile.
        self.view.setPage(QWebEnginePage(profile, self.view))
        self.setCentralWidget(self.view)

    def load_graph(self) -> None:
        self.view.load(APP_URL)


def _quit_on_sigint(app: QApplication) -> QTimer:
    """Make Ctrl-C quit ``app`` cleanly (exit code 0) instead of being ignored.

    Returns the polling timer; keep a reference to it while the loop runs.
    """
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    timer = QTimer(app)
    timer.timeout.connect(lambda: None)  # wake the interpreter
    timer.start(_SIGNAL_POLL_MS)
    return timer


def run(config: Config, argv: Sequence[str] | None = None, loader: RecordLoader | None = None) -> int:
    """Open the graph window and run until it is closed; return the exit code."""
    register_scheme()  # before the QApplication exists
    app = QApplication(list(argv) if argv is not None else sys.argv[:1])
    app.setApplicationName("battery-graph")
    app.setApplicationDisplayName(WINDOW_TITLE)

    # Off the record: no cache or cookies written to disk. Parented to the app
    # so it outlives the window's page.
    profile = QWebEngineProfile(app)
    install_handler(profile, config, loader or DataLoader(config.storage_path))

    window = GraphWindow(profile)
    window.load_graph()
    window.show()

    sigint_timer = _quit_on_sigint(app)
    try:
        code = app.exec_()
    finally:
        sigint_timer.stop()
        signal.signal(signal.SIGINT, signal.default_int_handler)
        # Delete the page before its profile, or Qt warns about releasing a
        # profile that still has a page.
        sip.delete(window)
    return code
