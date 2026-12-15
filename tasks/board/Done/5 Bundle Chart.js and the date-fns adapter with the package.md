## Task 5: Bundle Chart.js and the date-fns adapter with the package

**Description:** `index.html` loads Chart.js and `chartjs-adapter-date-fns` from the jsDelivr CDN with no version and no integrity check. A desktop executable must work offline and must not run code fetched at start-up, so copy exact, pinned releases of both files into `src/battery_graph/web/vendor/` and load them from there. Record the versions and their licences (both MIT) in `NOTICE` and in a short `vendor/README.md` that says where each file came from and how to update it. This replaces Task 3 (Subresource Integrity), which is superseded: once the files are inside the package there is no CDN to check. Until Task 7 lands, the HTTP server must also serve the new files, so add the vendor paths to the routing from Task 4.

**Acceptance criteria:**
- [x] `index.html` has no `https://` script or stylesheet URL; it loads the two libraries from `vendor/`.
- [x] The vendored files are byte-identical to the pinned upstream release files, whose versions and source URLs are recorded in `vendor/README.md`, and `NOTICE` names both libraries and their licences.
- [ ] The graph renders with the time axis and tooltips working, with the network turned off.

**Verification:**
- [x] Tests pass: `make test` and `make test-js`
- [ ] Build succeeds: `pip install -e ".[dev]"`, and `vendor/*` is inside the built wheel (`python -m build` or `pip wheel .`, then list the wheel contents).
- [ ] Manual check (Linux): disconnect from the network, run `battery-graph`, and confirm that the 24 h and 7 d windows draw, the tooltip shows, and the browser console has no failed requests.

**Dependencies:** Task 4 (the vendor files are served through `routes.py`).

**Parent:** None

**Children:** None

**Files likely touched:**
- `src/battery_graph/web/vendor/chart.umd.min.js` (new)
- `src/battery_graph/web/vendor/chartjs-adapter-date-fns.bundle.min.js` (new)
- `src/battery_graph/web/vendor/README.md` (new)
- `src/battery_graph/web/index.html`
- `src/battery_graph/visualizer/routes.py`
- `NOTICE`
- `pyproject.toml` (only if `package-data` does not already pick up the subfolder)

**Estimated scope:** Medium: 3-5 files (the two vendored files are copied, not written)

---

## Handoff (round 1, backlog-worker)

**Summary:** Chart.js 4.6.3 (`dist/chart.umd.min.js`) and chartjs-adapter-date-fns 3.0.0 (`dist/chartjs-adapter-date-fns.bundle.min.js`) are vendored byte-for-byte into `src/battery_graph/web/vendor/`. `index.html` loads them from `/vendor/...` (no `https://` URL left). `routes.py` serves exactly these two files as `text/javascript` via explicit entries in `_STATIC_ROUTES` (no directory serving, so `README.md`, licences, `.map` and `..` paths are 404). `_read_web_asset` now walks `/`-separated names with chained `joinpath` (Python 3.9-compatible).

**Provenance:** files taken from the official npm tarballs (registry.npmjs.org) and checked identical to the jsDelivr copies at the explicit version. SHA-256: chart.umd.min.js `aa7281a4...c96ea8`, adapter bundle `ea7ab30d...1b5615` (full values, tarball URLs/hashes and an update procedure in `vendor/README.md`).

**Files changed:**
- `src/battery_graph/web/vendor/chart.umd.min.js` (new, upstream)
- `src/battery_graph/web/vendor/chartjs-adapter-date-fns.bundle.min.js` (new, upstream)
- `src/battery_graph/web/vendor/LICENSE-chart.js.md`, `LICENSE-chartjs-adapter-date-fns.md` (new, upstream `package/LICENSE.md`)
- `src/battery_graph/web/vendor/README.md` (new)
- `src/battery_graph/web/vendor/.gitattributes` (new: `* -text`, because the repo has `core.autocrlf=true` and line-ending conversion would break byte-identity on Windows checkouts)
- `src/battery_graph/web/index.html`, `src/battery_graph/visualizer/routes.py`, `tests/unit/test_routes.py`, `NOTICE`

**Tests and results:**
- `MPLBACKEND=Agg .venv/Scripts/python.exe -m pytest`: 147 passed excluding Task 6's untracked `tests/unit/test_scheme.py`; with it, 1-3 failures all in `test_scheme.py::TestThroughWebEngine` (Task 6 work in progress, not touched by this task). `tests/unit/test_routes.py`: 26 passed (9 new: vendor files served with the right bytes and version banners; README/licence/map/traversal paths 404; index has no http(s) URL and loads Chart.js before the adapter).
- `node --test tests/js/*.test.js`: 20/20 passed.
- Wheel: `pip wheel . --no-deps` lists all `battery_graph/web/vendor/*` files and `NOTICE`. This relies on the `"vendor/*"` package-data line that Task 6 has added to `pyproject.toml` in the working tree (uncommitted, owned by Task 6); pending until Task 6 lands.
- Browser check (Windows, built-in browser, demo data, current HTTP server): network log shows only `localhost` requests (`/`, both `/vendor/*` files, `/chart-logic.js`, `/data`), no console errors, `Chart.version` 4.6.3, x scale type `time` with day ticks in the 7 d window, tooltip shows a date-fns formatted title ("Mon, Dec 14, 11:12 PM") and value. 24 h and 7 d windows both drew.
- Not run: the Linux manual check with the network physically disconnected (no external request is made, as the network log shows, but the literal offline run on Linux was not performed). `pip install -e ".[dev]"` not re-run (pyproject not changed by this task).

**Skills used:** test-driven-development (vendor route tests written first, seen failing), built-in-browser (render check).

**Decisions:**
- Explicit per-file routes rather than serving `vendor/` as a directory: no path traversal surface, and Task 6's scheme handler gets the same whitelist through `route()`.
- Source map not shipped: `chart.umd.min.js` keeps its `sourceMappingURL` comment (byte-identity); only DevTools requests the `.map`, which gets a 404. Documented in `vendor/README.md`.
- `NOTICE` also names the libraries embedded in the builds: `@kurkle/color` (in Chart.js UMD) and `date-fns` 2.x (in the adapter `.bundle`), both MIT.

**Documentation:** `vendor/README.md` (versions, URLs, SHA-256, update steps) and `NOTICE`. The top-level README is not changed here: it does not mention the CDN, and Task 11 rewrites it for the desktop executable.

**Remaining issues:** the wheel check depends on Task 6's `pyproject.toml` change; the Linux offline manual check is still to be run.

---

## Review (round 1, reviewer): APPROVED

**Verified by the reviewer:**
- Byte-identity: re-downloaded `chart.js@4.6.3/dist/chart.umd.min.js` and `chartjs-adapter-date-fns@3.0.0/dist/chartjs-adapter-date-fns.bundle.min.js` from jsDelivr and both npm tarballs from registry.npmjs.org. SHA-256 of the CDN files, the files inside the tarballs and the vendored files all match `vendor/README.md` (`aa7281a4...c96ea8`, `ea7ab30d...1b5615`); tarball hashes match too (`669713ee...6db9`, `53e583be...a498`). Both `LICENSE-*.md` files are identical (`cmp`) to each tarball's `package/LICENSE.md`. 4.6.3 and 3.0.0 are the current npm `latest` releases.
- `.gitattributes` (`* -text`) resolves to `text: unset` for the vendor folder; no file there contains CR, so the committed blobs equal upstream.
- `index.html` has no `http(s)://` URL; Chart.js loads before the adapter, both from `/vendor/`.
- `routes.py`: exact-match whitelist of the two files only; README, licences, `.map`, `/vendor/` and `..` paths return 404 (covered by tests). `_read_web_asset` splits on `/` only for whitelisted constant names, so there is no traversal surface.
- `NOTICE` names Chart.js, chartjs-adapter-date-fns and the embedded `@kurkle/color` and `date-fns`, all MIT, with copyright lines matching the upstream licences.
- Tests: `MPLBACKEND=Agg .venv/Scripts/python.exe -m pytest --ignore=tests/unit/test_scheme.py`: 147 passed. `node --test tests/js/*.test.js`: 20/20 passed.
- Changes are limited to the owned paths (`pyproject.toml`, `desktop/` and `test_scheme.py` belong to Task 6 and are not in this commit).

**Not verified / residual (non-blocking):**
- Wheel content: `battery_graph.web` package-data is `["*"]` at this commit, which does not include the `vendor/` subfolder; the `"vendor/*"` line comes with Task 6. Until Task 6 is committed, a non-editable install from this commit would return 404 for the libraries. Editable installs and the source tree work. Verification box left unchecked until Task 6 lands.
- The graph rendering with the network off (acceptance criterion 3) and the Linux manual check were not run by the reviewer; the worker's browser check (only localhost requests, time axis and tooltip working) is the evidence. Boxes left unchecked.

**Findings:** none blocking. Documentation (`vendor/README.md`, `NOTICE`, status fragment) is accurate; the rationale for leaving the top-level README unchanged (it does not mention the CDN; Task 11 rewrites it) holds.
