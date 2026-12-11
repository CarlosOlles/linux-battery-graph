## SQ-001: Resolve SonarCloud issues in `src/battery_graph/web/index.html`

**Status:** Done

**File:** `src/battery_graph/web/index.html`

**Issues:**

| Key | Rule | Severity | Line | Message |
| --- | --- | --- | --- | --- |
| [AaJk-NVQN6DI4759B5cU](https://sonarcloud.io/project/issues?id=CarlosOlles_linux-battery-graph&open=AaJk-NVQN6DI4759B5cU) | javascript:S7773 | MINOR | 229 | Prefer `Number.parseInt` over `parseInt`. |
| [AaJk-NVQN6DI4759B5cV](https://sonarcloud.io/project/issues?id=CarlosOlles_linux-battery-graph&open=AaJk-NVQN6DI4759B5cV) | javascript:S7773 | MINOR | 230 | Prefer `Number.parseInt` over `parseInt`. |
| [AaJk-NVQN6DI4759B5cW](https://sonarcloud.io/project/issues?id=CarlosOlles_linux-battery-graph&open=AaJk-NVQN6DI4759B5cW) | javascript:S7773 | MINOR | 231 | Prefer `Number.parseInt` over `parseInt`. |

**Acceptance criteria:**
- [x] Every listed issue is resolved by a behavior-preserving change (no `// NOSONAR`, no rule exclusions).
- [x] Tests cover any changed behavior.
- [x] All quality gates pass: `MPLBACKEND=Agg pytest`.

**File ownership:** `src/battery_graph/web/index.html` and its tests.

**Documentation:** No update needed. The change swaps the global `parseInt` for `Number.parseInt` in the internal `makeGradient` helper, and the page looks and behaves the same, so nothing in README.md or `docs/battery-monitoring-spec.md` describes it. README.md tracks no individual SonarCloud issues; its project status (version 0.1.0, single BAT0) is unchanged. The audit report `docs/maintenance/2026-12-11-public-repository-audit.md` (section 8) is a dated record of the first analysis and stays as written. `tasks/plan.md` tracks this ticket's status and belongs to the orchestrator.
