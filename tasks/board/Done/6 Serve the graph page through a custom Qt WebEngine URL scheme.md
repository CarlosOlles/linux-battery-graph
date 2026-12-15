## Task 6: Serve the graph page through a custom Qt WebEngine URL scheme

**Description:** The desktop window will show the existing page in a `QWebEngineView`. Instead of an HTTP server on a localhost port, register a custom URL scheme (for example `battery://app/`) with `QWebEngineUrlScheme` and answer its requests with a `QWebEngineUrlSchemeHandler` that calls `routes.py` from Task 4. Because the page and its data share that origin, `fetch('/data?hours=…')` in `index.html` keeps working unchanged, and no other process or website can reach the data: nothing listens on a port. Add `PyQtWebEngine` to the project dependencies. This task only builds and tests the scheme and its handler; Task 7 builds the window that uses it.

**Acceptance criteria:**
- [x] A function registers the scheme (with the flags `fetch` needs, such as secure and CORS-enabled) and must be called before `QApplication` is created; the handler maps every request to `routes.py` and replies with its status, content type and body.
- [x] Unknown paths fail with a "not found" error and never read files outside the package's `web` folder.
- [x] Tests run the handler headless (`QT_QPA_PLATFORM=offscreen`) and load `/`, `/data?hours=1` and an unknown path; they are skipped with a clear reason when `PyQtWebEngine` is not installed.

**Verification:**
- [ ] Tests pass: `make test` (on Linux with `PyQtWebEngine` installed, the new tests run instead of being skipped)
- [x] Build succeeds: `pip install -e ".[dev]"` installs `PyQtWebEngine`
- [ ] Manual check (Linux): a ten-line script that opens a `QWebEngineView` on `battery://app/` shows the graph with data.

**Dependencies:** Task 4

**Parent:** None

**Children:** None

**Files likely touched:**
- `src/battery_graph/desktop/__init__.py` (new)
- `src/battery_graph/desktop/scheme.py` (new)
- `tests/unit/test_scheme.py` (new)
- `pyproject.toml`

**Estimated scope:** Small to Medium: 2 new modules, 1 test file, dependency change

## Handoff (round 1)

**Implementation summary**
- New package `battery_graph.desktop` with `scheme.py`:
  - `register_scheme()` registers `battery://` (syntax `Host`, flags `SecureScheme | CorsEnabled`); must run before `QApplication`; calling it again does nothing.
  - `BatterySchemeHandler(QWebEngineUrlSchemeHandler)` maps each request to `routes.route(path, query, config, loader)`: 200 goes to `job.reply(content_type, QBuffer)` (the buffer is parented to the job); 404 goes to `UrlNotFound`; any other status or an exception in the router goes to `RequestFailed`; methods other than GET/HEAD go to `RequestDenied`; hosts other than `app` go to `UrlNotFound`. Paths are only looked up in the fixed route table of `routes.py`, so nothing outside the package `web` folder can be read (tests cover `..`, `%2e%2e`, `%2f` and real-but-unrouted files such as `/__init__.py`).
  - `install_handler(profile, config, loader)` installs the handler (parented to the profile) and a fetch shim script; `APP_URL = battery://app/`.
- **Finding (decision for the reviewer/orchestrator):** Qt WebEngine 5.15 (PyQtWebEngine 5.15.7) refuses `fetch()` on any custom scheme whatever the flags. The `FetchApiAllowed` flag only arrived in Qt 6.6. XHR works once the scheme is CORS-enabled. A test reproduced this (`TypeError: Failed to fetch`, also with LocalScheme/LocalAccessAllowed/CSP-ignored flags). To keep `index.html` unchanged (it is Task 5's file), `install_handler` adds a `QWebEngineScript` (DocumentCreation, MainWorld, main frame only) that sends `fetch()` calls for `battery:` URLs through XHR and leaves all other URLs on the native `fetch`. The alternatives are moving to PyQt6/Qt >= 6.6 (a larger dependency change) or switching `index.html` to XHR.
- **Pitfall for Task 7:** in PyQt5, `QWebEnginePage(profile)` picks the `QWebEnginePage(parent: QObject)` overload and silently uses the *default* profile. Use `QWebEnginePage(profile, parent)`. This is documented in the `install_handler` docstring.
- `pyproject.toml`: added `PyQtWebEngine` to dependencies; `[tool.setuptools.package-data] "battery_graph.web" = ["*", "vendor/*"]` for Task 5.

**Files changed**
- `src/battery_graph/desktop/__init__.py` (new)
- `src/battery_graph/desktop/scheme.py` (new)
- `tests/unit/test_scheme.py` (new)
- `pyproject.toml`
- this card, `tasks/status.d/6.md`

**Tests and results**
- `.venv/Scripts/python.exe -m pip install -e ".[dev]"`: installed PyQtWebEngine 5.15.7 / PyQtWebEngine-Qt5 5.15.2 on Windows.
- `MPLBACKEND=Agg .venv/Scripts/python.exe -m pytest`: 167 passed, 0 failed (Windows; 20 new tests in `tests/unit/test_scheme.py` ran, none skipped). This run included Task 5's uncommitted working-tree changes.
- `node --test tests/js/chart-logic.test.js`: 20/20 passed. (The settings' glob form `tests/js/*.test.js` also works; `node --test tests/js/` without a glob fails on this Node version, which is unrelated to this task.)
- New tests: handler mapping through a stand-in job (`/`, `/chart-logic.js`, `/data?hours=1`, 7 unknown or traversal URLs, POST denied, router error); scheme registration flags; shim installed once; end to end through a real `QWebEnginePage` on an off-the-record profile (`/` loads the page, `/data?hours=1` returns JSON, the page's own `fetch('/data?hours=1')` succeeds, `fetch('/nope')` rejects, unknown path load fails). Without PyQtWebEngine the module is skipped by `pytest.importorskip` with a clear reason.
- **Windows note:** Qt WebEngine 5.15.2 crashes on `QT_QPA_PLATFORM=offscreen` on Windows (access violation at profile creation, also with `--disable-gpu`/`QT_OPENGL=software`). The fixture therefore sets `offscreen` on every platform except Windows, where the native platform is used. The page has no view, so no window opens.
- **Not run:** the Linux/WSL run. WSL Ubuntu (Python 3.14) has neither `venv` nor `pip` (`sudo apt install python3.14-venv` is needed, and I cannot do that). Also not run: the manual Linux check (ten-line `QWebEngineView` script).

**Skills used:** test-driven-development (the end-to-end fetch test failed first, which exposed the Qt 5 fetch limitation), debugging-and-error-recovery (offscreen crash and profile overload), source-driven-development (Qt scheme flags).

**Documentation:** the module docstring covers usage, the call order and the fetch shim. README is a shared file I do not own; the user-facing desktop docs belong to Task 11, and this task adds no user-facing command.

**Remaining issues:** the fetch-shim decision above; the Linux test run and the manual check are still to do; `index.html` still loads Chart.js from the CDN until Task 5 lands (the end-to-end tests do not depend on it).

## Review (round 1): APPROVED

**Verdict:** APPROVED, no blocking issues.

**Checked**
- Acceptance criteria: `register_scheme()` registers `battery://` (Host syntax, `SecureScheme | CorsEnabled`, idempotent, documented as pre-`QApplication`); `BatterySchemeHandler` maps every request through `routes.route` and replies with its content type and body; 404 maps to `UrlNotFound`, other statuses and router exceptions to `RequestFailed`, non-GET/HEAD to `RequestDenied`, foreign hosts to `UrlNotFound`. Paths only resolve through the fixed route table, so no file outside `web/` is reachable; tests cover `..`, `%2e%2e`, `%2f` and unrouted package files. Tests skip via `pytest.importorskip` with a clear reason.
- Fetch shim claim: confirmed against the Qt docs. `FetchApiAllowed` is documented "since Qt WebEngine 6.6" and is absent from the Qt 5.15 flag enum (SecureScheme, LocalScheme, LocalAccessAllowed, NoAccessAllowed, ServiceWorkersAllowed, ViewSourceAllowed, ContentSecurityPolicyIgnored, CorsEnabled). The Qt 5.15 docs suggest CorsEnabled is enough for fetch, but I reproduced the failure: with `_install_fetch_shim` stubbed out, `test_page_can_fetch_data_from_its_own_origin` fails with `TypeError: Failed to fetch`. So the shim is needed while the project stays on PyQt5.
- Shim scope: added only to the profile passed to `install_handler` (not global), main frame only (`setRunsOnSubFrames(False)`), exits at once unless `location.protocol === 'battery:'`, and only sends URLs whose resolved protocol is `battery:` through XHR; every other URL uses the native `fetch`. The shim is explained in the module docstring, the `install_handler` docstring and the handoff.
- `pyproject.toml`: `PyQtWebEngine` added; `"vendor/*"` package-data for Task 5 is correct.
- Docs: module docstrings cover usage, call order, the shim and the PyQt5 `QWebEnginePage(profile, parent)` pitfall. The rationale for leaving README alone (Task 11 owns the user-facing docs, no new command) holds. The status fragment is accurate.

**Tests (run by reviewer, Windows)**
- `MPLBACKEND=Agg .venv/Scripts/python.exe -m pytest`: 167 passed, 0 failed (20 in `test_scheme.py`, none skipped; the working tree also held Task 5's uncommitted changes).
- `node --test tests/js/*.test.js`: 20/20 passed.
- Without the shim: the fetch end-to-end test fails, as described above.

**Non-blocking notes**
- The shim ignores `init.body`, `init.headers` and `signal`. That is harmless today because the handler only serves GET/HEAD.
- Under the shim, a non-200 route makes `fetch()` reject with `TypeError` rather than resolve with `ok === false`, because a Qt 5 `reply()` always answers 200 and the handler fails the job instead. `index.html` already treats both cases as errors. Moving to Qt >= 6.6 later would allow dropping the shim and setting `FetchApiAllowed`.
- Not run (carried to Task 7 or a later Linux pass): the Linux/WSL test run (WSL lacks python3-venv) and the manual ten-line `QWebEngineView` check. The matching Verification boxes stay unticked.
