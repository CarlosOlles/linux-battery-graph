# Public repository audit — 2026-12-11

The repository was developed as private and then made public. This audit checks it against the same criteria used for the author's other public projects: secrets and personal data, third-party content, license, AI agent files, leftover artifacts, README accuracy, agent-skill credits and static analysis.

Scope: the working tree at `8d2c501` and the full history (36 commits, one branch, no tags, no releases).

## 1. Secrets and personal data

Method: `git log --all -p` searched for API keys, tokens, passwords, private keys, certificates, connection strings, `Authorization` headers, `.env` files, email addresses, Windows and Unix home paths and machine names. The list of every file ever added was reviewed as well.

| Check | Result |
| --- | --- |
| Tokens, keys, passwords, certificates | None |
| `.env` files, connection strings | None |
| CI workflows and GitHub Actions secrets | No `.github/` directory has ever existed |
| Home paths, user names, machine names | None in file contents |
| Email addresses in file contents | None |
| Commit author emails | Reported only, not changed (see below) |

Every file ever added is still present in the tree (34 paths); no file was deleted or renamed in history, so nothing is hidden in old commits.

Commit authorship: 35 of the 36 commits used a work email address as author and committer; the latest commit used the owner's personal address.

**History rewrite: done at the owner's request.** It was limited to the authorship of those 35 commits, which now name the owner's personal identity. The steps:

1. A `git bundle` of all refs was saved outside the repository as a backup.
2. `git -c core.autocrlf=false filter-branch --env-filter` rewrote the author and committer name and email of the affected commits. Their dates, messages and contents were left unchanged.
3. `git diff` between the old and the new HEAD is empty. A per-commit comparison confirmed that only the authorship changed.

Every commit hash changed. Clones and forks made before the rewrite still hold the old history.

## 2. Third-party content

No bundled, downloaded or decompiled code, and no images, sounds or fonts. The web page loads Chart.js and `chartjs-adapter-date-fns` from the jsDelivr CDN at runtime; neither is stored in the repository.

The CDN URLs carry no version and no Subresource Integrity hash, so every page load fetches the latest release. A future major release could break the page. Pinning versions and adding `integrity` attributes is listed as a follow-up.

## 3. License

The previous `LICENSE` was the MIT license with the author as copyright holder, created from the GitHub interface; it was the author's own, not a template's.

To require attribution in redistributions, the project now uses Apache-2.0, as the author's other projects do:

- `LICENSE`: the official Apache-2.0 text from apache.org.
- `NOTICE`: copyright line and link to the repository.
- `pyproject.toml`: `license = "Apache-2.0"` and `license-files = ["LICENSE", "NOTICE"]`. This SPDX form needs setuptools 77 or later, so the build requirement was raised from 61. A wheel built after the change carries `License-Expression: Apache-2.0` and both files.

## 4. AI agent files

The repository has never contained `CLAUDE.md`, `AGENTS.md`, `.claude/`, `.codex/`, `.agents/`, memory files or agent plans, in the tree or in history. There was nothing to migrate to the global installation and no references to update.

## 5. Leftover template files and artifacts

No unused template scripts, unreferenced images, build outputs or agent working files were found. `.gitignore` already excludes Python build outputs, virtual environments, coverage data and CSV logs.

The original specification, `battery_monitoring_spec.md`, sat in the repository root. It was moved, not deleted, to `docs/battery-monitoring-spec.md` and linked from the README.

## 6. README

The README was rewritten for a public reader. Each command, path and statement was checked against the code; these were wrong:

| Previous statement | Fact |
| --- | --- |
| `default_hours` is "overridden by `--hours`" | `battery-graph` has no `--hours` option; it only accepts `--no-web` |
| Example `config.ini` with a comment after `default_hours = 24` | `configparser` keeps the comment as part of the value and loading fails with `ConfigError`. Reproduced. |
| "Closing the browser tab also shuts it down" | The page sends `navigator.sendBeacon('/shutdown')`, which is a POST; the server only handles GET and answers 501. Reproduced. |
| Data gaps "appear as breaks in the line" | Gaps longer than 5 minutes are drawn as grey dashed segments |
| Colour settings in `config.ini` | They affect only the matplotlib renderer; the web page uses fixed colours |
| Example log lines without milliseconds | Python's default `asctime` includes milliseconds |
| systemd `ExecStart` under `Projects/battery_graph` | The repository is named `linux-battery-graph` |
| `fallback_color` setting | Exists in the code but was not documented |

New sections: status, features, tech stack, command table, data format, known limitations, documentation links, AI agents, license.

## 7. Agent skills used

Sources searched:

- Claude Code logs for this project: only the session that produced this audit exists.
- Codex sessions (`~/.codex/sessions` and `~/.codex/archived_sessions`, 677 files, `.zst` files decompressed): none has this project as its working directory or mentions it.
- The repository: the specification does not follow the `spec-driven-development` template, and there are no reports, notes or plans in a skill's format. Commit messages such as `test(tdd): …` show a test-first workflow but do not prove that a skill was loaded.

Development took place in March 2026, apparently on another machine, whose logs are not available. **No skill use is confirmed**, so the README lists none; it states that the code was written with Codex and Claude Code.

The GitHub repository description says it was "Made with Claude Code, using Agents and Skills". That claim cannot be backed by the records available here.

## 8. SonarCloud

At the start of the audit the project was not linked. The owner then linked it as `CarlosOlles_linux-battery-graph` with automatic analysis. The first analysis (2026-12-11) found 4 open issues, all in the project's own code (none in third-party code or artifacts), no security hotspots and no duplication:

| Severity | Rule | Location | Issue |
| --- | --- | --- | --- |
| Major (vulnerability) | `text:S8565` | `pyproject.toml` | No lock file or fully pinned dependency list |
| Minor (code smell) | `javascript:S7773` | `src/battery_graph/web/index.html`, lines 229–231 | Use `Number.parseInt` instead of `parseInt` (3 issues) |

`.sonarcloud.properties` was added. It excludes `docs/`, `tasks/` and Markdown files from the analysis, marks `tests/` as test code, and sets the Python version to 3.9. `scripts/sonar-issues.cjs` was copied from the author's TimerGratis project with this project's key and branch (`main`). It is a read-only lister that uses the public SonarCloud API and needs no token. The `sonar-remediation` workflow uses it to file and fix the issues. Although the project is Python, the script runs on any machine with Node 18 or later.

## Other findings

These are tracked as tasks 1–3 in the Tasks.md backlog (`tasks/board/`, plan in `tasks/plan.md`); none is fixed yet.

- **Unprotected local endpoints.** `/data` answers with `Access-Control-Allow-Origin: *`, and `GET /shutdown` stops the server. Any web page open in the same browser could read the battery history or stop the server if it finds the random port. Impact is low, because the data is only battery levels and the server only listens on `localhost`, but the CORS header is not needed because the page is served from the same origin.
- **Shutdown on tab close does not work** (see section 6). A `do_POST` handler for `/shutdown` would fix it.
- **Retention vs. time windows.** The default retention is 7 days, but the page offers 15-day and 30-day windows.

## Changes made

| Commit | Change |
| --- | --- |
| `chore: license under Apache-2.0 with attribution NOTICE` | `LICENSE`, `NOTICE`, `pyproject.toml` |
| `docs: move the original specification into docs/` | `docs/battery-monitoring-spec.md` |
| `docs: rewrite README for the public repository` | `README.md` |
| `docs: add public repository audit report` | This file |
| `chore(tasks): bootstrap Tasks.md backlog with the audit's web fixes` | `tasks/`, `.gitignore` |
| `chore(sonar): exclude documentation and backlog from SonarCloud analysis` | `.sonarcloud.properties` |
| `docs: record audit follow-up decisions` | This file |
| `chore(sonar): add read-only SonarCloud issue lister` | `scripts/sonar-issues.cjs`, `README.md`, this file |

Quality gate before each commit: `pytest`, 113 passed.

The author rewrite in section 1 was applied last, after every other commit. Publishing it needs a force push protected by `--force-with-lease`.
