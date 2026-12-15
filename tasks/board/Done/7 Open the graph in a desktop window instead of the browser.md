## Task 7: Open the graph in a desktop window instead of the browser

**Description:** Make `battery-graph` open its own window: a `QMainWindow` with a `QWebEngineView` that loads `battery://app/` (Task 6). Closing the window ends the process with exit code 0, and Ctrl-C in the terminal still closes it. The page no longer needs the shutdown beacon, so remove the `pagehide` listener, and change the error texts that talk about a server ("Can't reach the battery server", "Server not responding", "reload this page") to describe a failed data load. `battery-graph --no-web` keeps opening the legacy matplotlib graph. The HTTP server code stays in the repository until Task 8, but `battery-graph` no longer starts it.

**Acceptance criteria:**
- [x] `battery-graph` opens one window titled "Battery graph" (reasonable default size, the page's own minimum width respected) showing the graph; no browser opens and no port is listened on (`ss -ltnp` shows nothing for the process).
- [x] Closing the window, or pressing Ctrl-C in the terminal, exits with code 0; the 60-second refresh and the time-window buttons work as before.
- [x] `index.html` has no `sendBeacon` or `/shutdown` call and no message that mentions a server; JS tests are updated where they asserted the old texts.

**Verification:**
- [x] Tests pass: `make test` and `make test-js`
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

---

## Handoff (round 1)

**Summary:** `battery-graph` now opens its own window (`battery_graph.desktop.window.run`): a `QMainWindow` titled "Battery graph" (1100x760 by default, minimum 480x420) whose `QWebEngineView` loads `battery://app/` from an off-the-record `QWebEngineProfile` with the Task 6 scheme handler backed by `DataLoader`. No HTTP server is started and no browser is opened. Closing the window returns 0 from `app.exec_()`; Ctrl-C is handled with `signal.signal(SIGINT, app.quit)` plus a 200 ms `QTimer` so Python gets control during Qt's loop, also exit 0. The window is deleted before its profile at exit (no "profile released while page alive" warning). `--no-web` still opens the matplotlib graph; Qt is only imported on the window path. `index.html`: the `pagehide`/`sendBeacon('/shutdown')` block is removed, and the error texts now read "Couldn’t load the latest readings" (status line) and "Couldn’t load battery data" / "The battery log could not be read. It will be tried again in a minute." (empty state).

**Files changed:**
- `src/battery_graph/desktop/window.py` (new)
- `src/battery_graph/visualizer/__main__.py` (window instead of the server + webbrowser; `--no-web` help text)
- `src/battery_graph/web/index.html` (beacon removed, error texts)
- `tests/unit/test_window.py` (new, 6 tests)
- `tests/js/index-page.test.js` (new, 3 static checks: no sendBeacon, /shutdown, pagehide, "server" or "reload this page"; new text present)

**Tests (Windows 11, run):**
- `MPLBACKEND=Agg .venv/Scripts/python.exe -m pytest`: 173 passed (167 before + 6 new).
- `node --test tests/js/*.test.js`: 23/23 passed. No existing JS test asserted the old texts.
- Real run: demo data from `scripts/generate_demo_data.py` in a temp home (`USERPROFILE` pointed at it), `.venv/Scripts/battery-graph.exe`: one window titled "Battery graph" drew the 24H graph (23%, low-battery segment, gap); `Get-NetTCPConnection -State Listen` showed no listening socket for the process; closing it with WM_CLOSE (same as the title-bar X) exited 0 with empty stderr.
- Ctrl-C is covered by `test_run_exits_zero_on_ctrl_c` (subprocess running `run()`, SIGINT raised after 4 s, exit 0) and by an in-process test; an interactive Ctrl-C in a real console was not done.
- **Not run:** the Linux manual check (X11/Wayland, `ss -ltnp`, the two-minute refresh, switching through all seven windows and hovering). `pip install -e ".[dev]"` was not rerun because pyproject.toml is unchanged.

**Skills used:** test-driven-development, incremental-implementation (followed in spirit, no separate invocation).

**Decisions:**
- Off-the-record profile (no cache or cookies on disk; the page stores nothing).
- Minimum size 480x420: the page has no CSS min-width, and below roughly this width its 7-button row and two summary columns overlap. If the owner prefers another value, change `MINIMUM_SIZE`.
- Tests mark in-process windows `WA_DontShowOnScreen` (the native platform is used on Windows); the `run()` subprocess test briefly shows a real window on Windows.
- `web_server.py` and its tests are left untouched for Task 8. `routes.py` still answers nothing for `/shutdown`, as before.

**Documentation:** module docstring in `window.py`. README is not owned (Task 11 rewrites it for the desktop executable); it still describes the browser flow until then.

**Remaining issues:** Linux manual verification is pending. The `GraphRenderer` deprecation text still says "web-based renderer" (renderer.py is not owned).

---

## Review (round 1): APPROVED

**Reviewer verdict:** APPROVED, no blocking issues.

**Tests (run by reviewer, Windows 11):**
- `MPLBACKEND=Agg .venv/Scripts/python.exe -m pytest`: 173 passed, 0 failed.
- `node --test tests/js/*.test.js`: 23/23 passed.
- `battery-graph --help` via `main()`: exit 0, `--no-web` help text updated; Qt is imported only on the window path.

**Checked:**
- Exit path: `run()` returns `app.exec_()` (0 when the last window closes, `quitOnLastWindowClosed` default); `main()` passes it to `sys.exit`. The `finally` block stops the poll timer, restores `default_int_handler` and deletes the window before the app-parented profile, so the page never outlives its profile.
- SIGINT: `signal.signal(SIGINT, lambda: app.quit())` plus a 200 ms no-op `QTimer` so the Python handler runs during Qt's loop; covered in-process (`test_sigint_quits_the_application`) and end to end in a subprocess (`test_run_exits_zero_on_ctrl_c`, exit 0, no traceback).
- `QWebEnginePage(profile, self.view)`: uses the profile+parent overload; `test_page_uses_the_given_profile` asserts `view.page().profile() is profile`, and the page is owned by the view, so no leak.
- `index.html`: no `sendBeacon`, `/shutdown`, `pagehide`, "server" or "reload this page" (grep and the new static JS tests); new texts describe a failed data load. The 60 s `setInterval(loadData, …)` and the window buttons are unchanged.
- Owned paths only; `web_server.py` and its tests left for Task 8 as the card says.
- Acceptance criteria 1-2 ticked on Windows evidence (worker's real run with no listening socket, plus the tests); `ss -ltnp` on Linux was not run.

**Non-blocking notes:**
- `visualizer/__main__.py` has one blank line before `if __name__ == "__main__":` (PEP 8 wants two); no linter is configured.
- A Ctrl-C pressed before `_quit_on_sigint` is installed (during WebEngine start-up) still raises `KeyboardInterrupt` with a traceback; this window is short.
- Pending outside this task: the Linux manual check (X11/Wayland, two-minute refresh, tooltip), the README browser wording (Task 11), and the `GraphRenderer` deprecation text that still says "web-based renderer" (renderer.py, not owned).
