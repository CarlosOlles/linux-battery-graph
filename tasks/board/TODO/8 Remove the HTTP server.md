## Task 8: Remove the HTTP server

**Description:** After Task 7 nothing starts the HTTP server. Delete `web_server.py`, its tests and the `/shutdown` route, and remove the `webbrowser` and `threading` start-up code from `visualizer/__main__.py`. This also closes the audit finding behind Task 2 (the wildcard CORS header on `/data`), which is superseded: the endpoint no longer exists. Update the deprecation message in `renderer.py`, which still tells users to use "the web-based renderer".

**Acceptance criteria:**
- [ ] No module in `src/` imports `http.server`, `webbrowser` or `web_server`, and `grep -rn "localhost\|shutdown\|Access-Control" src/` finds nothing.
- [ ] The routing tests from Task 4 still cover every page path; no coverage of `/`, the scripts or `/data` is lost.
- [ ] The `GraphRenderer` deprecation message points to the desktop window.

**Verification:**
- [ ] Tests pass: `make test` and `make test-js`
- [ ] Build succeeds: `pip install -e ".[dev]"`
- [ ] Manual check (Linux): `battery-graph` and `battery-graph --no-web` both still open their graphs.

**Dependencies:** Task 7

**Parent:** None

**Children:** None

**Files likely touched:**
- `src/battery_graph/visualizer/web_server.py` (deleted)
- `tests/unit/test_web_server.py` (deleted)
- `src/battery_graph/visualizer/__main__.py`
- `src/battery_graph/visualizer/renderer.py`

**Estimated scope:** Small: 2 deletions and 2 small edits
