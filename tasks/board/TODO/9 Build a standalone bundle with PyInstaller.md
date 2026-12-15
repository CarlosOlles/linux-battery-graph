## Task 9: Build a standalone bundle with PyInstaller

**On hold (2026-12-15):** waiting for a Linux test machine. The owner has no Linux system for several months; this task stays in TODO until it can be built and checked in a Linux virtual machine.

**Description:** Freeze `battery-graph` into a self-contained folder (PyInstaller `--onedir`) that runs on a Linux machine with no Python and no pip packages installed. Qt WebEngine is the hard part: the bundle must include `QtWebEngineProcess`, its `resources/*.pak` files, `icudtl.dat` and the locales, plus the package's `web` folder (with the vendored scripts from Task 5), so that `importlib.resources` finds `index.html` when frozen. Keep the build in a checked-in `.spec` file and a `make bundle` target. This task carries the highest risk of the migration, so it starts as soon as the window exists (Task 7), in parallel with Task 8.

**Acceptance criteria:**
- [ ] `make bundle` produces `dist/battery-graph/battery-graph` from a clean checkout, using only the checked-in spec file and the dev dependencies (PyInstaller added to the `dev` extra).
- [ ] On a Linux machine or container with no Python installed, the bundled `battery-graph` opens the window and draws data from `~/battery_logs/` (or the configured `storage_path`), and `--no-web` still works or fails with a clear message if matplotlib is left out (decide and document which).
- [ ] The bundle size is recorded in the card's review notes, and `build/` and `dist/` stay ignored by git.

**Verification:**
- [ ] Tests pass: `make test`
- [ ] Build succeeds: `make bundle`
- [ ] Manual check: copy `dist/battery-graph/` to a clean container or VM (for example `docker run --rm -it -e DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix ubuntu:22.04`), run it, and confirm the graph shows with demo data from `scripts/generate_demo_data.py`.

**Dependencies:** Task 7

**Parent:** None

**Children:** None

**Files likely touched:**
- `packaging/battery-graph.spec` (new)
- `packaging/entry.py` (new, only if the spec needs a script entry point)
- `Makefile`
- `pyproject.toml`

**Estimated scope:** Medium: 3-4 files, but expect several build-and-run iterations
