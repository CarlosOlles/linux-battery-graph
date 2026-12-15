## Task 4: Move the request routing into a Qt-free module

**Description:** First step of the migration from a web server to a Linux desktop executable (see `tasks/plan.md`, "Migration to a Linux executable"). Today `BatteryRequestHandler` in `web_server.py` decides what each path returns (`/`, `/chart-logic.js`, `/data`) and builds the JSON payload inline. The desktop window (Tasks 6 and 7) must return exactly the same content without an HTTP server. Move that logic into a new module, `battery_graph/visualizer/routes.py`, with one function that takes a path, the query and the config/loader and returns a small `Response` value (status, content type, body bytes). `web_server.py` then calls that function, so the current `battery-graph` keeps working unchanged while the migration is in progress. `/shutdown` stays in `web_server.py`: it only exists for the browser tab.

**Acceptance criteria:**
- [x] `routes.py` imports neither `http.server` nor Qt, and returns the same bodies and content types as today for `/`, `/chart-logic.js` and `/data` (including the `hours` parameter and its fallback to `default_hours`), and a 404 response for unknown paths.
- [x] `web_server.py` delegates to `routes.py`; its existing tests pass without changes to their assertions.
- [x] New unit tests cover `routes.py` directly, with no server running.

**Verification:**
- [x] Tests pass: `make test`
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

---

## Handoff (round 1, implementation)

**Summary:** New `battery_graph.visualizer.routes` holds the transport-independent routing. `route(path, query, config, loader) -> Response` takes the URL path, the raw query string (parsed inside with `parse_qs`), the `Config` and any object with `load(hours)` (a `RecordLoader` Protocol; `DataLoader` satisfies it). `Response` is a frozen dataclass `(status, content_type, body)`. `/` and `/chart-logic.js` read the packaged assets from `battery_graph.web`; `/data` builds the same JSON payload as before, with the same `hours` parsing (first value; missing, empty or non-integer falls back to `config.default_hours`); anything else returns `NOT_FOUND = Response(404, "", b"")`. `web_server.py` keeps only HTTP concerns: `/shutdown` (GET and POST), the 405 for other POSTs, header writing and the `Access-Control-Allow-Origin: *` header on JSON responses, which stays as before.

**Files changed:**
- `src/battery_graph/visualizer/routes.py` (new)
- `src/battery_graph/visualizer/web_server.py` (handler delegates to `route()`; unused `importlib.resources`, `json`, `parse_qs` imports removed)
- `tests/unit/test_routes.py` (new, 17 tests, no server)

**Tests and results:**
- `MPLBACKEND=Agg .venv/Scripts/python.exe -m pytest`: 138 passed, 0 failed (121 existing + 17 new in `test_routes.py`); 20 pre-existing deprecation warnings.
- `node --test tests/js/*.test.js`: 20/20 passed.
- `tests/unit/test_web_server.py` unchanged and passing.
- Build check `pip install -e ".[dev]"`: not run (pyproject.toml unchanged).
- Manual check (Linux, `battery-graph` in a browser, switching time windows): not run. The HTTP tests exercise `/`, `/chart-logic.js`, `/data?hours=` and `/shutdown` against a real server.

**Behaviour difference (intended, minor):** the 404 response now carries `Content-Length: 0` (previously no Content-Length). Status and empty body are unchanged.

**Skills used:** test-driven-development (tests written before `routes.py`), incremental-implementation.

**Decisions:**
- `route()` takes the raw query string rather than a parsed dict so a Qt URL scheme handler (Tasks 6 and 7) can pass `QUrl.query()` directly.
- CORS stays in `web_server.py`: it is an HTTP-transport concern, not page content.
- A test parses `routes.py` with `ast` and fails if it imports `http*` or any Qt binding.

**Documentation:** no README change needed; the user-facing behaviour and commands are unchanged. The module docstring documents the new boundary.

**Remaining issues:** none.

---

## Review (round 1): APPROVED

**Scope reviewed:** `src/battery_graph/visualizer/routes.py` (new), `src/battery_graph/visualizer/web_server.py`, `tests/unit/test_routes.py` (new), this card, `tasks/status.d/4.md`. No changes outside the owned paths.

**Acceptance criteria:**
- `routes.py` imports only `importlib.resources`, `json`, `dataclasses`, `typing`, `urllib.parse` and project modules: no `http.server`, no Qt. Verified by reading and by the `ast` guard test.
- Bodies and content types match the previous handler: `/` -> `text/html`, `/chart-logic.js` -> `text/javascript`, `/data` -> `application/json` with the same payload shape. `hours` parsing is equivalent to the old code: `parse_qs` drops blank values, so `hours=` falls back to `default_hours` as before; non-integers fall back; first value wins. Unknown paths return 404 with an empty body.
- `web_server.py` delegates via `route()`; `/shutdown` (GET/POST) and the 405 for other POSTs stay in the server; `Access-Control-Allow-Origin: *` is still sent only on JSON. `tests/unit/test_web_server.py` is unchanged and passes.
- 17 direct unit tests, no server running.

**Tests (run by the reviewer):**
- `MPLBACKEND=Agg .venv/Scripts/python.exe -m pytest`: 138 passed, 0 failed (20 pre-existing warnings).
- `node --test tests/js/*.test.js`: 20/20 passed.
- `pip install -e ".[dev]"`: not run (pyproject.toml unchanged). Manual Linux check: not run. Both stay unticked.

**Findings (non-blocking):**
- The 404 now carries `Content-Length: 0`. This is harmless and more correct for HTTP clients, and the handoff discloses it.
- The README "Project structure" tree does not list `visualizer/routes.py`. README is a shared file outside this task's owned paths, so add the line in Task 11 (README rewrite) or a later README touch.
- The negative `hours` value is passed through to the loader, as it was before. This is not a regression.

**Documentation:** the module docstring documents the boundary. The user-facing behaviour is unchanged, so leaving the README usage untouched is justified (see the structure-tree note above).
