# Implementation Plan: From a web server to a Linux desktop executable

## Overview

`battery-graph` started a local HTTP server on a random port and opened the graph in the browser. This plan replaces that with a desktop window that shows the same page inside Qt WebEngine, with no server and no port, and ships it as a single-file AppImage that runs without Python installed.

It extends the earlier plan built from the public repository audit (`docs/maintenance/2026-12-11-public-repository-audit.md`). Task 1 of that plan (stop the server when the tab closes) is done. Tasks 2 (wildcard CORS header on `/data`) and 3 (Subresource Integrity on the CDN scripts) were dropped on 2026-12-15 because the migration removes what they fixed: Task 8 deletes the server and `/data`, and Task 5 puts the scripts inside the package. Their cards were removed from the board; git history keeps them.

## Backlog

Tasks are tracked in a [Tasks.md](https://github.com/BaldissaraMatheus/Tasks.md) board. The task root is `tasks/board/`: one directory per lane and one Markdown card per task. Board settings go in `tasks/config/`, which git ignores.

Lanes: `TODO`, `In Progress`, `To Review`, `In Review`, `Done`. Each task moves forward one lane at a time:

`TODO` -> `In Progress` -> `To Review` -> `In Review` -> `Done`

- New tasks start in `TODO`.
- A worker moves a task to `In Progress` when it starts, and to `To Review` once the task is implemented and its tests pass.
- A reviewer moves the task to `In Review` before inspecting it, then to `Done` if approved.
- The only backward move: if the reviewer requests changes, the review report is prepended to the card and the task returns from `In Review` to `TODO`.

To open the board, start Docker and run this from the repository root, in Git Bash or a Linux shell:

```bash
docker run -d --name tasksmd-linux-battery-graph \
  -e PUID=1000 -e PGID=1000 \
  -e TITLE="linux-battery-graph" \
  -p 8095:8080 \
  -v "$(pwd)/tasks/board/:/tasks/" \
  -v "$(pwd)/tasks/config/:/config/" \
  --restart unless-stopped \
  baldissaramatheus/tasks.md
```

The board is then available at <http://localhost:8095>. This command has not been run yet, because the Docker daemon was not running when the backlog was created (2026-12-11).

## Architecture Decisions

- **The window reuses the existing page.** A `QWebEngineView` (PyQt5 + `PyQtWebEngine`) shows `index.html` and `chart-logic.js` as they are, so the look, the seven time windows and the JS tests carry over. A native Qt/matplotlib rewrite was rejected: it would mean rebuilding the whole interface.
- **Data reaches the page through a custom URL scheme, not QWebChannel.** A `QWebEngineUrlSchemeHandler` for `battery://app/` answers `/`, the scripts and `/data`. The page's `fetch('/data?hours=…')` keeps working unchanged, and nothing listens on a port, so no other process or website can read the battery history.
- **The routing moves into a Qt-free module (`routes.py`) first.** The HTTP server and the scheme handler share it during the migration, so `battery-graph` works at every step, and the logic stays testable without Qt.
- **Chart.js and the date-fns adapter are vendored** at pinned versions inside the package. The executable must work offline and must not run code fetched at start-up. This reverses the earlier decision to keep third-party files out of the repository.
- **Distribution is an AppImage built from a PyInstaller `--onedir` bundle**, in a pinned container so the glibc baseline is known. The collector (`battery-collect`) stays a pip-installed command run by the systemd user service; see Open Questions.
- `--no-web` keeps opening the deprecated matplotlib graph; its name is kept for compatibility.
- No dependency lock file (SQ-002): `battery-graph` is installed from source on Linux systems that often provide their own PyQt5 and matplotlib, so pinned versions could conflict with them. The SonarCloud lock-file issue (text:S8565) stays accepted. The AppImage pins its own dependencies at build time.

## Task List

### Done (audit fixes)
- [x] Task 1: Stop the server when the browser tab closes
- ~~Task 2: Remove the wildcard CORS header from the data endpoint~~ (dropped: superseded by Task 8)
- ~~Task 3: Pin CDN scripts with Subresource Integrity~~ (dropped: superseded by Task 5)

### Phase 1: Foundation (the web server still works after each task)
- [ ] Task 4: Move the request routing into a Qt-free module
- [ ] Task 5: Bundle Chart.js and the date-fns adapter with the package (after Task 4)
- [ ] Task 6: Serve the graph page through a custom Qt WebEngine URL scheme (after Task 4; can run in parallel with Task 5, different files)

### Checkpoint: Foundation
- [ ] `make test` and `make test-js` pass
- [ ] Manual check on Linux: `battery-graph` still works in the browser, offline

### Phase 2: Desktop window
- [ ] Task 7: Open the graph in a desktop window instead of the browser (after Tasks 5 and 6)
- [ ] Task 8: Remove the HTTP server (after Task 7)

### Checkpoint: Desktop window
- [ ] `make test` and `make test-js` pass
- [ ] Manual check on Linux: `battery-graph` opens a window, no port is open, closing the window exits with code 0
- [ ] Review with the user before packaging

### Phase 3: Packaging
- [ ] Task 9: Build a standalone bundle with PyInstaller (after Task 7; can run in parallel with Task 8; highest risk, start early)
- [ ] Task 10: Package the bundle as an AppImage (after Task 9)
- [ ] Task 11: Update the README for the desktop executable (after Tasks 8 and 10)

### Checkpoint: Complete
- [ ] The AppImage runs on two distributions with no Python installed
- [ ] README matches the new behaviour
- [ ] All acceptance criteria met, ready for review

## Risks and Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| PyInstaller misses Qt WebEngine files (`QtWebEngineProcess`, `.pak` resources, `icudtl.dat`, locales) and the window stays blank | High | Task 9 runs right after Task 7, in parallel with Task 8, and is checked on a clean container with no Python |
| Chromium's sandbox fails inside an AppImage (no SUID helper, user namespaces disabled on some distributions) | High | Detect it in `AppRun`; fall back to `QTWEBENGINE_DISABLE_SANDBOX=1` only when the sandbox cannot start, and document it. The page loads only bundled files, which limits the exposure |
| AppImage size (Qt WebEngine adds well over 100 MB) | Medium | Accepted; Task 9 records the size. Exclude matplotlib from the bundle if `--no-web` is dropped there |
| glibc too new on the build machine, so the AppImage fails on older systems | Medium | Build inside a pinned Ubuntu 22.04 container; document the oldest supported distribution |
| `PyQtWebEngine` wheels for PyQt5 are no longer updated, and Qt 5's Chromium is old | Medium | Acceptable for a page that loads only local files; moving to PyQt6/`PyQt6-WebEngine` is a later, separate change |
| `fetch` to a custom scheme needs the right scheme flags and fails silently otherwise | Medium | Task 6 tests the handler headless before the window exists |
| Wayland vs X11 rendering differences in Qt WebEngine | Low | Manual checks on both in Task 7 |
| Manual checks need a Linux machine with `BAT0` (development happens on Windows) | Low | Demo data from `scripts/generate_demo_data.py`; unit tests run headless |

## Open Questions

- Should the AppImage also run the collector (for example `battery-graph.AppImage collect`), so users who never install from source can log data? Default for now: no, the collector stays a pip command.
- Should `--no-web` be renamed (for example `--matplotlib`) or dropped from the AppImage to save space?
- Should a CI workflow build the AppImage and attach it to a GitHub release on each tag? Not part of this plan; it can be a follow-up once Task 10 works.
- ~~Should a page reload stop the server?~~ Resolved on 2026-12-14 (yes); no longer relevant once the server is removed.

## SonarCloud tickets

| Ticket | File | Issues | Status |
| --- | --- | --- | --- |
| [SQ-001](board/Done/SQ-001-web-index-html.md) | `src/battery_graph/web/index.html` | 3 × javascript:S7773 | Done |
| [SQ-002](board/Done/SQ-002-pyproject-toml.md) | `pyproject.toml` | 1 × text:S8565 | Done (accepted risk) |
