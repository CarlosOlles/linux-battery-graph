## Task 5: Bundle Chart.js and the date-fns adapter with the package

**Description:** `index.html` loads Chart.js and `chartjs-adapter-date-fns` from the jsDelivr CDN with no version and no integrity check. A desktop executable must work offline and must not run code fetched at start-up, so copy exact, pinned releases of both files into `src/battery_graph/web/vendor/` and load them from there. Record the versions and their licences (both MIT) in `NOTICE` and in a short `vendor/README.md` that says where each file came from and how to update it. This replaces Task 3 (Subresource Integrity), which is superseded: once the files are inside the package there is no CDN to check. Until Task 7 lands, the HTTP server must also serve the new files, so add the vendor paths to the routing from Task 4.

**Acceptance criteria:**
- [ ] `index.html` has no `https://` script or stylesheet URL; it loads the two libraries from `vendor/`.
- [ ] The vendored files are byte-identical to the pinned upstream release files, whose versions and source URLs are recorded in `vendor/README.md`, and `NOTICE` names both libraries and their licences.
- [ ] The graph renders with the time axis and tooltips working, with the network turned off.

**Verification:**
- [ ] Tests pass: `make test` and `make test-js`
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
