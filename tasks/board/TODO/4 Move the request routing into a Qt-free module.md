## Task 4: Move the request routing into a Qt-free module

**Description:** First step of the migration from a web server to a Linux desktop executable (see `tasks/plan.md`, "Migration to a Linux executable"). Today `BatteryRequestHandler` in `web_server.py` decides what each path returns (`/`, `/chart-logic.js`, `/data`) and builds the JSON payload inline. The desktop window (Tasks 6 and 7) must return exactly the same content without an HTTP server. Move that logic into a new module, `battery_graph/visualizer/routes.py`, with one function that takes a path, the query and the config/loader and returns a small `Response` value (status, content type, body bytes). `web_server.py` then calls that function, so the current `battery-graph` keeps working unchanged while the migration is in progress. `/shutdown` stays in `web_server.py`: it only exists for the browser tab.

**Acceptance criteria:**
- [ ] `routes.py` imports neither `http.server` nor Qt, and returns the same bodies and content types as today for `/`, `/chart-logic.js` and `/data` (including the `hours` parameter and its fallback to `default_hours`), and a 404 response for unknown paths.
- [ ] `web_server.py` delegates to `routes.py`; its existing tests pass without changes to their assertions.
- [ ] New unit tests cover `routes.py` directly, with no server running.

**Verification:**
- [ ] Tests pass: `make test`
- [ ] Build succeeds: `pip install -e ".[dev]"`
- [ ] Manual check (Linux): `battery-graph` still opens the graph in the browser, and switching time windows updates it.

**Dependencies:** None (Task 2 is superseded by Task 8, so it no longer competes for `web_server.py`).

**Parent:** None

**Children:** None

**Files likely touched:**
- `src/battery_graph/visualizer/routes.py` (new)
- `src/battery_graph/visualizer/web_server.py`
- `tests/unit/test_routes.py` (new)

**Estimated scope:** Small: 2 files plus a new test
