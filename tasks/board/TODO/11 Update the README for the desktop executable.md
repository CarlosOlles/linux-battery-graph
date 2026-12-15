## Task 11: Update the README for the desktop executable

**Description:** Once the server is gone (Task 8) and the AppImage exists (Task 10), the README describes a tool that no longer exists: a local HTTP server, a browser tab, a CDN that needs internet access, and "Closing the browser tab stops the server". Rewrite the affected sections for the desktop window and the AppImage, and update the screenshots if the window frame changes how they look.

**Acceptance criteria:**
- [ ] Features, Tech stack, Installation, Usage ("View the graph"), Commands and Known limitations describe the desktop window and the AppImage (download, `chmod +x`, run, oldest supported distribution), with no mention of a server, port, browser tab or CDN.
- [ ] Installing from source still documents `make install`, `make bundle` and `make appimage`, and the test count in the Commands table is correct.
- [ ] `grep -niE "server|localhost|browser|cdn" README.md` returns only intended mentions (for example the systemd service).

**Verification:**
- [ ] Tests pass: `make test` (to confirm the test count quoted)
- [ ] Build succeeds: not applicable (documentation only)
- [ ] Manual check: follow the README's AppImage steps on a clean Linux machine exactly as written.

**Dependencies:** Tasks 8 and 10

**Parent:** None

**Children:** None

**Files likely touched:**
- `README.md`
- `docs/screenshots/*.png` (only if they need to be retaken)

**Estimated scope:** Small: 1 file
