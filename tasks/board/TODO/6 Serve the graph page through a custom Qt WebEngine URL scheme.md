## Task 6: Serve the graph page through a custom Qt WebEngine URL scheme

**Description:** The desktop window will show the existing page in a `QWebEngineView`. Instead of an HTTP server on a localhost port, register a custom URL scheme (for example `battery://app/`) with `QWebEngineUrlScheme` and answer its requests with a `QWebEngineUrlSchemeHandler` that calls `routes.py` from Task 4. Because the page and its data share that origin, `fetch('/data?hours=…')` in `index.html` keeps working unchanged, and no other process or website can reach the data: nothing listens on a port. Add `PyQtWebEngine` to the project dependencies. This task only builds and tests the scheme and its handler; Task 7 builds the window that uses it.

**Acceptance criteria:**
- [ ] A function registers the scheme (with the flags `fetch` needs, such as secure and CORS-enabled) and must be called before `QApplication` is created; the handler maps every request to `routes.py` and replies with its status, content type and body.
- [ ] Unknown paths fail with a "not found" error and never read files outside the package's `web` folder.
- [ ] Tests run the handler headless (`QT_QPA_PLATFORM=offscreen`) and load `/`, `/data?hours=1` and an unknown path; they are skipped with a clear reason when `PyQtWebEngine` is not installed.

**Verification:**
- [ ] Tests pass: `make test` (on Linux with `PyQtWebEngine` installed, the new tests run instead of being skipped)
- [ ] Build succeeds: `pip install -e ".[dev]"` installs `PyQtWebEngine`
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
