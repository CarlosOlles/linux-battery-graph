## SQ-002: Resolve SonarCloud issues in `pyproject.toml`

**Status:** Done (accepted risk, no code change)

**File:** `pyproject.toml`

**Issues:**

| Key | Rule | Severity | Line | Message |
| --- | --- | --- | --- | --- |
| [AaJk-NW8N6DI4759B5cX](https://sonarcloud.io/project/issues?id=CarlosOlles_linux-battery-graph&open=AaJk-NW8N6DI4759B5cX) | text:S8565 | MAJOR (VULNERABILITY) | - | Dependency versions are not predictable if the lock file (uv.lock, poetry.lock, pdm.lock, pylock.toml or a fully pinned requirements.txt) is missing. |

**Decision (2026-12-11):** Option 3. The maintainer will mark the issue as "Accepted" in SonarCloud.

**Question that was asked:** Should the project ship a lock file, and with which tool? Options:
1. Adopt `uv` and commit `uv.lock` (the install instructions and `make install` would change).
2. Commit a fully pinned `requirements.txt` (for example, generated with `pip-compile`) next to the loose ranges in `pyproject.toml`.
3. Do not lock: `battery-graph` is installed as a package on many Linux distributions with Python >= 3.9 and system PyQt5, so pinned versions could conflict. In that case, mark the issue as "Accepted" in SonarCloud.

**Acceptance criteria:**
- [x] The listed issue is resolved by the chosen approach, or marked in SonarCloud by a maintainer (the maintainer marks it Accepted).
- [x] All quality gates pass (no code change): `MPLBACKEND=Agg pytest`.

**File ownership:** `pyproject.toml` (and the lock file, if one is added).
