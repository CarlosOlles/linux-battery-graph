## Task 1: Stop the server when the browser tab closes

**Description:** On `pagehide`, the web page calls `navigator.sendBeacon('/shutdown')`. `sendBeacon` always sends a POST, but `BatteryRequestHandler` only implements `do_GET`, so the server answers `501 Unsupported method` and keeps running after the tab is closed. Make `/shutdown` accept POST and set the stop event, the same as GET does today, so that closing the tab stops `battery-graph`. Other paths sent by POST must still be rejected. Found in the public repository audit (`docs/maintenance/2026-12-11-public-repository-audit.md`, section 6).

**Acceptance criteria:**
- [x] `POST /shutdown` returns 200 and sets `stop_event`.
- [x] `POST` to any other path (for example `/data`) does not set `stop_event` and returns an error status (404 or 405).
- [x] The README "Known limitations" section no longer says that closing the tab leaves the server running, and the "View the graph" section says that closing the tab stops it.

**Verification:**
- [x] Tests pass: `make test` (or `MPLBACKEND=Agg pytest`), including new tests in `tests/unit/test_web_server.py` for POST `/shutdown` and POST to another path.
- [x] Build succeeds: `pip install -e ".[dev]"`
- [ ] Manual check: on Linux, run `battery-graph`, close the tab, and confirm that the command exits on its own.

**Dependencies:** None. The reload question in `tasks/plan.md` is resolved: a reload stops the server too.

**Parent:** None

**Children:** None

**Files likely touched:**
- `src/battery_graph/visualizer/web_server.py`
- `tests/unit/test_web_server.py`
- `README.md`

**Estimated scope:** Small: 1-2 files (plus a README line)
