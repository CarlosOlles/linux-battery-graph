# Implementation Plan: Web visualizer fixes from the public repository audit

## Overview

The public repository audit (`docs/maintenance/2026-12-11-public-repository-audit.md`) found three problems in the web visualizer: closing the tab does not stop the server, `/data` allows cross-origin reads, and the CDN scripts are neither pinned nor integrity-checked. This plan turns each problem into one backlog task.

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

- `/shutdown` accepts POST, because `navigator.sendBeacon` can only send POST. GET stays, so that existing tests and manual use keep working.
- The CORS header is removed, not restricted: the page and the API share an origin, so no cross-origin access is needed.
- No dependency lock file (SQ-002): `battery-graph` is installed on Linux systems that often provide their own PyQt5 and matplotlib, so pinned versions could conflict with them. The SonarCloud lock-file issue (text:S8565) is accepted.
- CDN scripts are pinned to exact file URLs with SRI rather than vendored. This keeps third-party files out of the repository.

## Task List

### Phase 1: Server
- [ ] Task 1: Stop the server when the browser tab closes
- [ ] Task 2: Remove the wildcard CORS header from the data endpoint (after Task 1: same files)

### Checkpoint: Server
- [ ] `make test` passes
- [ ] Manual check on Linux: closing the tab stops `battery-graph`, and the graph still loads data

### Phase 2: Front end
- [ ] Task 3: Pin CDN scripts with Subresource Integrity (independent; can run in parallel with Phase 1)

### Checkpoint: Complete
- [ ] All acceptance criteria met
- [ ] README "Known limitations" matches the new behaviour
- [ ] Ready for review

## Risks and Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| The latest Chart.js or date-fns adapter breaks the time axis | Medium | Pin the versions that render correctly; check the page in a browser |
| Once Task 1 is done, reloading the page also fires `pagehide`, stops the server, and the reloaded page fails to load | Medium | Decide the expected behaviour before Task 1 starts (see Open Questions) |
| Manual checks need a Linux laptop with `BAT0` | Low | Unit tests cover the HTTP behaviour; manual checks run on Linux |

## Open Questions

- Should a page reload stop the server? Once `/shutdown` accepts POST, `pagehide` also fires on reload. Options: accept it and document that the page cannot be reloaded, or have the server wait a few seconds before stopping and cancel the shutdown if the page requests `/` or `/data` again.

## SonarCloud tickets

| Ticket | File | Issues | Status |
| --- | --- | --- | --- |
| [SQ-001](board/Done/SQ-001-web-index-html.md) | `src/battery_graph/web/index.html` | 3 × javascript:S7773 | Done |
| [SQ-002](board/Done/SQ-002-pyproject-toml.md) | `pyproject.toml` | 1 × text:S8565 | Done (accepted risk) |
