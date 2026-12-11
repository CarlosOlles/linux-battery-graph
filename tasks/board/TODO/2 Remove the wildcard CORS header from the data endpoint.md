## Task 2: Remove the wildcard CORS header from the data endpoint

**Description:** `GET /data` answers with `Access-Control-Allow-Origin: *`. The page that calls it is served by the same server, so the header is not needed. It lets any website open in the same browser read the local battery history if it finds the server's random port. Remove the header so that only same-origin requests can read the response. Found in the public repository audit (`docs/maintenance/2026-12-11-public-repository-audit.md`, "Other findings").

**Acceptance criteria:**
- [ ] `GET /data` responses no longer include an `Access-Control-Allow-Origin` header.
- [ ] The web page still loads and refreshes its data (same origin).
- [ ] A test asserts that the header is absent.

**Verification:**
- [ ] Tests pass: `make test` (or `MPLBACKEND=Agg pytest`)
- [ ] Build succeeds: `pip install -e ".[dev]"`
- [ ] Manual check: run `battery-graph`, switch between time windows, and confirm that the graph updates and the browser console shows no CORS errors.

**Dependencies:** Task 1 (both tasks edit `web_server.py` and its tests; run them one after the other to avoid conflicts)

**Parent:** None

**Children:** None

**Files likely touched:**
- `src/battery_graph/visualizer/web_server.py`
- `tests/unit/test_web_server.py`

**Estimated scope:** XS: 1 file plus its test
