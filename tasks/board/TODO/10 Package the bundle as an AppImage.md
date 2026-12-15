## Task 10: Package the bundle as an AppImage

**On hold (2026-12-15):** waiting for a Linux test machine. The owner has no Linux system for several months; this task stays in TODO until it can be built and checked in a Linux virtual machine.

**Description:** Wrap the PyInstaller folder from Task 9 in a single-file AppImage, `battery-graph-<version>-x86_64.AppImage`, so users download one file, mark it executable and run it. Build an AppDir with an `AppRun` that starts the bundled `battery-graph` and passes its arguments through, a `battery-graph.desktop` entry, and an icon, then run `appimagetool`. An AppImage only runs on systems whose glibc is at least as new as the one it was built on, so run the build inside a pinned, old-enough container (for example Ubuntu 22.04) from a `make appimage` target, and document the oldest supported distribution. Qt WebEngine's Chromium sandbox often fails inside an AppImage; handle it explicitly (see Risks in `tasks/plan.md`) rather than silently disabling it.

**Acceptance criteria:**
- [ ] `make appimage` builds the AppImage in a container from a clean checkout and writes it to `dist/`; the version in the file name comes from `pyproject.toml`.
- [ ] The AppImage starts the graph window on at least two distributions (for example Ubuntu 22.04 and Fedora current), and `--no-web` reaches the bundled program.
- [ ] The `.desktop` file passes `desktop-file-validate`, and the README states the oldest supported glibc/distribution and how the sandbox is handled.

**Verification:**
- [ ] Tests pass: `make test`
- [ ] Build succeeds: `make appimage`
- [ ] Manual check (Linux): `chmod +x dist/battery-graph-*.AppImage && ./dist/battery-graph-*.AppImage` on two distributions shows the graph; the app appears with its icon when integrated with a desktop launcher.

**Dependencies:** Task 9

**Parent:** None

**Children:** None

**Files likely touched:**
- `packaging/appimage/AppRun` (new)
- `packaging/appimage/battery-graph.desktop` (new)
- `packaging/appimage/battery-graph.svg` (new)
- `packaging/appimage/Dockerfile` (new)
- `Makefile`

**Estimated scope:** Medium: 4-5 small files
