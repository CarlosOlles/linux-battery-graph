"""Serve the graph page through the custom ``battery://`` Qt WebEngine scheme.

The page, its JavaScript and its JSON data are answered in-process by
``battery_graph.visualizer.routes``. Nothing listens on a port, so no other
process or website can reach the data, and because the page and ``/data`` share
the ``battery://app`` origin, ``fetch('/data?hours=…')`` works unchanged.

Qt WebEngine 5.15 refuses ``fetch()`` on custom schemes whatever the scheme
flags (Qt 6.6 added ``FetchApiAllowed`` for that), while ``XMLHttpRequest`` is
allowed once the scheme is CORS-enabled. ``install_handler`` therefore also adds
a small script to the profile that routes ``fetch()`` calls for ``battery:``
URLs through ``XMLHttpRequest``; other URLs keep the browser's own ``fetch``.

Usage::

    register_scheme()                      # before QApplication is created
    app = QApplication(sys.argv)
    handler = install_handler(QWebEngineProfile.defaultProfile(), config, loader)
    view.load(APP_URL)
"""

from PyQt5.QtCore import QBuffer, QByteArray, QIODevice, QUrl
from PyQt5.QtWebEngineCore import (
    QWebEngineUrlRequestJob,
    QWebEngineUrlScheme,
    QWebEngineUrlSchemeHandler,
)
from PyQt5.QtWebEngineWidgets import QWebEngineProfile, QWebEngineScript

from battery_graph.config import Config
from battery_graph.visualizer.routes import RecordLoader, route

SCHEME_NAME = b"battery"
APP_HOST = "app"
APP_URL = QUrl("battery://app/")

_ALLOWED_METHODS = (b"GET", b"HEAD")

FETCH_SHIM_NAME = "battery-fetch-shim"

# Runs before the page's own scripts in every battery:// document.
FETCH_SHIM_JS = r"""
(function () {
  if (location.protocol !== 'battery:' || window.__batteryFetchShim) return;
  window.__batteryFetchShim = true;
  const nativeFetch = window.fetch.bind(window);
  window.fetch = function (input, init) {
    const isRequest = typeof Request !== 'undefined' && input instanceof Request;
    const url = new URL(isRequest ? input.url : String(input), location.href);
    if (url.protocol !== 'battery:') return nativeFetch(input, init);
    const method = (init && init.method) || (isRequest ? input.method : 'GET');
    return new Promise(function (resolve, reject) {
      const xhr = new XMLHttpRequest();
      xhr.open(method, url.href);
      xhr.responseType = 'arraybuffer';
      xhr.onload = function () {
        resolve(new Response(xhr.response, {
          status: xhr.status || 200,
          statusText: xhr.statusText,
          headers: { 'Content-Type': xhr.getResponseHeader('Content-Type') || '' },
        }));
      };
      xhr.onerror = function () { reject(new TypeError('Failed to fetch')); };
      xhr.send();
    });
  };
})();
"""


def register_scheme() -> None:
    """Register ``battery://`` with Qt WebEngine.

    Must be called before the ``QApplication`` is created (Qt reads registered
    schemes when WebEngine starts). Calling it again is a no-op.
    """
    if QWebEngineUrlScheme.schemeByName(SCHEME_NAME).name() == SCHEME_NAME:
        return
    scheme = QWebEngineUrlScheme(SCHEME_NAME)
    scheme.setSyntax(QWebEngineUrlScheme.Syntax.Host)
    # Secure: treated like https (a secure context). CorsEnabled: fetch() and
    # XHR are allowed for this scheme, which a custom scheme otherwise denies.
    scheme.setFlags(QWebEngineUrlScheme.SecureScheme | QWebEngineUrlScheme.CorsEnabled)
    QWebEngineUrlScheme.registerScheme(scheme)


class BatterySchemeHandler(QWebEngineUrlSchemeHandler):
    """Answer every ``battery://app/…`` request with ``routes.route``."""

    def __init__(self, config: Config, loader: RecordLoader, parent=None) -> None:
        super().__init__(parent)
        self._config = config
        self._loader = loader

    def requestStarted(self, job: QWebEngineUrlRequestJob) -> None:  # noqa: N802 (Qt API)
        if bytes(job.requestMethod()) not in _ALLOWED_METHODS:
            job.fail(QWebEngineUrlRequestJob.RequestDenied)
            return
        url = job.requestUrl()
        if url.host() != APP_HOST:
            job.fail(QWebEngineUrlRequestJob.UrlNotFound)
            return
        # routes.route only ever reads its fixed list of files from the
        # package's web folder, so the path cannot reach anything else.
        path = url.path() or "/"
        query = url.query(QUrl.ComponentFormattingOption.FullyEncoded)
        try:
            response = route(path, query, self._config, self._loader)
        except Exception:
            job.fail(QWebEngineUrlRequestJob.RequestFailed)
            return
        if response.status == 404:
            job.fail(QWebEngineUrlRequestJob.UrlNotFound)
            return
        if response.status != 200:
            job.fail(QWebEngineUrlRequestJob.RequestFailed)
            return
        # Qt 5 reply() always answers 200; the buffer is owned by the job so
        # it lives until WebEngine has read it.
        buffer = QBuffer(job)
        buffer.setData(QByteArray(response.body))
        buffer.open(QIODevice.ReadOnly)
        job.reply(response.content_type.encode(), buffer)


def install_handler(
    profile: QWebEngineProfile, config: Config, loader: RecordLoader
) -> BatterySchemeHandler:
    """Install a handler for ``battery://`` on ``profile`` and return it.

    Also adds the ``fetch()`` shim script to the profile (see the module
    docstring). The handler is parented to ``profile`` and lives as long as it.

    Note for callers: create pages with ``QWebEnginePage(profile, parent)``;
    ``QWebEnginePage(profile)`` alone resolves to the ``QWebEnginePage(parent)``
    overload in PyQt5 and silently uses the default profile instead.
    """
    handler = BatterySchemeHandler(config, loader, parent=profile)
    profile.installUrlSchemeHandler(SCHEME_NAME, handler)
    _install_fetch_shim(profile)
    return handler


def _install_fetch_shim(profile: QWebEngineProfile) -> None:
    scripts = profile.scripts()
    if scripts.findScripts(FETCH_SHIM_NAME):
        return
    script = QWebEngineScript()
    script.setName(FETCH_SHIM_NAME)
    script.setSourceCode(FETCH_SHIM_JS)
    script.setInjectionPoint(QWebEngineScript.DocumentCreation)
    script.setWorldId(QWebEngineScript.MainWorld)
    script.setRunsOnSubFrames(False)
    scripts.insert(script)
