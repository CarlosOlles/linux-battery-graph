## Task 3: Pin CDN scripts with Subresource Integrity

**Description:** `src/battery_graph/web/index.html` loads `https://cdn.jsdelivr.net/npm/chart.js` and `https://cdn.jsdelivr.net/npm/chartjs-adapter-date-fns/dist/chartjs-adapter-date-fns.bundle.min.js` with no version and no `integrity` attribute. Every page load fetches the latest release, so a new major version can break the graph, and a compromised CDN file would run unchecked. Pin both URLs to exact versions that work with the current code, and add `integrity` (sha384) and `crossorigin="anonymous"` attributes. When the task was written (2026-12-11), the latest versions were chart.js 4.6.3 and chartjs-adapter-date-fns 3.0.0; confirm that they are compatible before choosing them. Use exact file paths (for example `.../chart.js@4.6.3/dist/chart.umd.min.js`), not the package root, so the hash matches a fixed file. Found in the public repository audit (`docs/maintenance/2026-12-11-public-repository-audit.md`, section 2).

**Acceptance criteria:**
- [ ] Both `<script>` tags use exact-version URLs and carry `integrity="sha384-…"` and `crossorigin="anonymous"`.
- [ ] Each hash matches the file served at its URL (computed with `openssl dgst -sha384 -binary | openssl base64 -A`, or read from jsDelivr's SRI data).
- [ ] A unit test fails if either script tag loses its pinned version or its `integrity` attribute.

**Verification:**
- [ ] Tests pass: `make test` (or `MPLBACKEND=Agg pytest`)
- [ ] Build succeeds: `pip install -e ".[dev]"`
- [ ] Manual check: run `battery-graph`; the graph, its time axis, the coloured segments and the grey gap segments render, and the browser console shows no integrity or script errors.

**Dependencies:** None

**Parent:** None

**Children:** None

**Files likely touched:**
- `src/battery_graph/web/index.html`
- `tests/unit/test_web_page.py` (new)
- `README.md` (only if the tech stack line names versions)

**Estimated scope:** Small: 1-2 files
