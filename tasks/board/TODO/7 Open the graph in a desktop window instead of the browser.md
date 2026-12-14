## Task 7: Open the graph in a desktop window instead of the browser

**Description:** Make `battery-graph` open its own window: a `QMainWindow` with a `QWebEngineView` that loads `battery://app/` (Task 6). Closing the window ends the process with exit code 0, and Ctrl-C in the terminal still closes it. The page no longer needs the shutdown beacon, so remove the `pagehide` listener, and change the error texts that talk about a server ("Can't reach the battery server", "Server not responding", "reload this page") to describe a failed data load. `battery-graph --no-web` keeps opening the legacy matplotlib graph. The HTTP server code stays in the repository until Task 8, but `battery-graph` no longer starts it.

**Acceptance criteria:**
- [ ] `battery-graph` opens one window titled "Battery graph" (reasonable default size, the page's own minimum width respected) showing the graph; no browser opens and no port is listened on (`ss -ltnp` shows nothing for the process).
- [ ] Closing the window, or pressing Ctrl-C in the terminal, exits with code 0; the 60-second refresh and the time-window buttons work as before.
- [ ] `index.html` has no `sendBeacon` or `/shutdown` call and no message that mentions a server; JS tests are updated where they asserted the old texts.

**Verification:**
- [ ] Tests pass: `make test` and `make test-js`
- [ ] Build succeeds: `pip install -e ".[dev]"`
- [ ] Manual check (Linux, X11 and Wayland if available): run `battery-graph`, switch through all seven windows, hover for the tooltip, leave it open for two minutes to see a refresh, then close the window and check the exit code (`echo $?`).

**Dependencies:** Tasks 5 and 6 (both change files this task uses; Task 5 also makes the window work offline).

**Parent:** None

**Children:** None

**Files likely touched:**
- `src/battery_graph/desktop/window.py` (new)
- `src/battery_graph/visualizer/__main__.py`
- `src/battery_graph/web/index.html`
- `tests/unit/test_window.py` (new, offscreen smoke test: the window builds and loads the page)
- `tests/js/chart-logic.test.js` (only if it covers the changed texts)

**Estimated scope:** Medium: 3-5 files
