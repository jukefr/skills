---
name: readiness-report
description: >
  Scan any project against a structured set of engineering quality criteria and
  produce a scored readiness report. Optionally fix failing items.
  Use when you want to audit a codebase's health across style, testing, docs,
  security, observability, and more.
trigger: /readiness-report
---

# /readiness-report

Evaluate a project against a tiered checklist of engineering quality criteria,
research the best current tools for any gaps, and produce a scored report.
Optionally fix failing items using the researched recommendations.

## Usage

```
/readiness-report               # scan current directory
/readiness-report <path>        # scan a specific path
/readiness-report --fix         # scan, research, then offer to fix each failing item
/readiness-report --fix-all     # scan, research, then fix all fixable items without prompting
/readiness-report --category security   # limit scan to one category
```

---

## Criteria reference

Each criterion has a tier:

| Tier | Meaning |
|------|---------|
| **Basic** | Must exist before any code review |
| **Intermediate** | Must pass before shipping v1 |
| **Advanced** | Tackle opportunistically; revisit before public release |

### Style & Validation

| Criterion | Tier | How to detect |
|-----------|------|---------------|
| Linter configured | Basic | Linter config file at root or linter section in build manifest |
| Type checker configured | Basic | Type checker config file at root or strict-mode flag in build manifest |
| Code formatter | Basic | Formatter config file at root or formatter section in build manifest |
| Pre-commit / pre-push hooks | Intermediate | Git hooks directory, pre-commit framework config, or hook manager config |
| Strict typing enforced | Intermediate | Strict flag enabled in type checker config (not just installed) |
| Duplicate code detection | Advanced | Duplicate detection tool config or duplicate-code check in hooks / CI |
| Cyclomatic complexity limit | Advanced | Complexity checker config or complexity rule in linter config |
| Dead code detection | Advanced | Dead code tool config wired into hooks or CI |
| Import / layer contracts | Advanced | Import boundary tool config with explicit layer definitions |
| Naming consistency enforced | Advanced | Naming convention rules active in linter config |
| Large file guard | Advanced | Hook or CI step rejecting files above a line-count threshold |
| Technical debt tracking | Advanced | TODO/FIXME/HACK scanner wired into hooks or CI |
| N+1 query detection | Advanced | Query analysis tool or ORM query logging enabled in test environment |

### Build System

| Criterion | Tier | How to detect |
|-----------|------|---------------|
| Build commands documented | Intermediate | Setup and run commands present in README or agent-instructions file |
| Dependencies pinned | Intermediate | Lock file committed to version control |
| VCS CLI tools documented | Intermediate | Required CLI tools listed in setup docs |
| Monorepo tooling | Intermediate | Monorepo orchestrator config or workspace declarations in build manifest |
| Automated PR review | Intermediate | CI job that posts automated review comments on pull requests |
| Single-command setup | Advanced | Single command in docs that bootstraps a working dev environment from clone |
| Feature flag infrastructure | Advanced | Feature flag module or config file in source |
| Unused dependency detection | Advanced | Unused dependency checker wired into hooks or CI |
| Version drift detection | Advanced | Cross-package version consistency checker in hooks or CI |
| Release automation | Advanced | Release automation config (changelog generator, tag/release creator) |
| Release notes automation | Advanced | Changelog file present and changelog generator config committed |
| Bundle / build size tracking | Advanced | Bundle analysis tool or size budget config in build pipeline |
| Build performance tracking | Advanced | Build timing recorded and compared across commits |
| Dead feature flag detection | Advanced | Script or lint rule that flags stale / unreferenced feature flags |
| Rollback documented | Advanced | Rollback procedure in runbooks or automation script |
| Fast CI feedback | Advanced | Pre-push gate completes under 2 min; full CI pipeline under 8 min |
| Agentic development | Advanced | Agent-instructions file documenting how AI agents should work in this repo |

### Testing

| Criterion | Tier | How to detect |
|-----------|------|---------------|
| Unit tests exist | Basic | Test directory or test files present alongside source |
| Tests runnable | Intermediate | Test command documented in README / agent-instructions file |
| Coverage threshold set | Intermediate | Coverage failure threshold configured in test runner or CI |
| Integration tests exist | Advanced | Tests that hit real services (database, network) rather than mocks |
| Test file naming conventions | Advanced | Naming pattern enforced by test collector config |
| Test isolation | Advanced | Per-test teardown, transactional rollback, or ephemeral DB per run |
| Flaky test detection | Advanced | Automatic retry config that surfaces intermittently-failing tests |
| Test performance tracking | Advanced | Slow-test reporting enabled in test runner config |

### Documentation

| Criterion | Tier | How to detect |
|-----------|------|---------------|
| README present | Basic | README file at project root |
| Agent-instructions file present | Intermediate | AGENTS.md, CLAUDE.md, or equivalent at root |
| API docs generated | Intermediate | Auto-generated API docs endpoint or built docs output committed |
| Architecture documented | Advanced | Architecture diagrams or written architecture docs in docs directory |
| API schema docs | Advanced | Generated client, committed OpenAPI spec, or published type-level docs |
| Agent-instructions freshness validation | Advanced | Script that verifies commands referenced in agent-instructions still exist |
| Documentation freshness | Advanced | CI check that key docs were touched within a defined time window |
| Service map documented | Advanced | List of services with ports and responsibilities in docs |

### Development Environment

| Criterion | Tier | How to detect |
|-----------|------|---------------|
| Env template present | Basic | `.env.example` or `.env.sample` at root |
| Database migrations present | Intermediate | Migrations directory with versioned migration files |
| Dev container defined | Intermediate | Dev container config file (`.devcontainer/`) |
| Local services setup | Intermediate | Container orchestration file that starts all required local services |
| Dev container tested in CI | Advanced | CI job that builds the dev container image |

### Debugging & Observability

| Criterion | Tier | How to detect |
|-----------|------|---------------|
| Structured logging | Intermediate | Structured / JSON logging library configured, not plain print statements |
| Error tracking | Intermediate | Error capture middleware or error event table — errors are stored, not just logged |
| Runbooks documented | Intermediate | Runbooks directory covering common incident scenarios |
| Health check endpoint | Advanced | Liveness and/or readiness route in the application |
| Circuit breakers | Advanced | Circuit breaker or retry/backoff library wired to outbound calls |
| Distributed tracing | Advanced | Trace IDs propagated across service boundaries |
| Metrics endpoint | Advanced | Metrics endpoint or metrics collection library configured |
| Profiling instrumentation | Advanced | Profiler available in the container or optional sidecar documented |
| Code quality metrics | Advanced | Code quality dashboard or static quality report generated in CI |
| Alerting configured | Advanced | Alert rules defined and wired to a notification channel |
| Deployment observability | Advanced | Observability doc linking dashboards, log queries, and alert rules |

### Security

| Criterion | Tier | How to detect |
|-----------|------|---------------|
| .gitignore comprehensive | Basic | Gitignore excludes secrets, build artefacts, and dependency directories |
| Branch protection documented | Intermediate | Branch protection rules documented or config committed |
| CODEOWNERS file | Intermediate | CODEOWNERS file mapping paths to owning teams |
| SAST configured | Intermediate | Static analysis security tool wired into hooks or CI, blocking on high severity |
| Dependency update automation | Intermediate | Automated dependency update tool configured or scheduled update job |
| Secrets management | Intermediate | Secrets backend documented; `.env` gitignored; no secrets in source |
| Dependency CVE scanning | Intermediate | Vulnerability scanner for dependencies wired into hooks or CI |
| Secret scanning | Advanced | Committed-secret scanner with a stored baseline |
| PII handling | Advanced | PII masking module and redacting log formatter present in source |
| Sensitive data log scrubbing | Advanced | Log output filtered for sensitive patterns before writing to stdout or files |
| Privacy compliance docs | Advanced | Data inventory, retention policy, and compliance notes in docs |
| DAST scanning | Advanced | Dynamic application security testing tool in CI pipeline |
| Minimum release age policy | Advanced | Dependency update policy requiring a minimum age before adoption |

### Task Discovery

| Criterion | Tier | How to detect |
|-----------|------|---------------|
| Issue templates | Intermediate | Issue template directory with at least bug and feature templates |
| Issue label system | Intermediate | Label definitions file or label system documented |
| PR template | Intermediate | Pull request template file |
| Backlog health automation | Advanced | Script or bot that flags unlabelled or stale issues |

### Product & Experimentation

| Criterion | Tier | How to detect |
|-----------|------|---------------|
| Analytics instrumentation | Advanced | Analytics helper, events table, or analytics platform config |
| Error-to-insight pipeline | Advanced | Scheduled job or process that aggregates errors into actionable insights |

---

## Step 1 — Resolve target path

If no path argument was given, use `.` (current directory). Do not ask the user.

## Step 2 — Understand the project stack

Before scanning, read enough to identify the languages, frameworks, and package managers in use:

```bash
ls -1 <path>
cat <path>/package.json 2>/dev/null | python3 -m json.tool | head -40
cat <path>/pyproject.toml 2>/dev/null | head -40
cat <path>/README.md 2>/dev/null | head -30
```

Record: primary language(s), framework(s), package manager(s), CI platform, VCS host. This
drives which criteria apply and which tool categories to research later.

## Step 3 — Scan each criterion

For each criterion in the tables above, determine its status:

- **PASS** — evidence found (file exists, config present, command documented)
- **FAIL** — criterion applies to this stack and evidence is absent
- **N/A** — criterion does not apply to this stack
- **PARTIAL** — some evidence exists but it is incomplete or stub-only

Do not assume FAIL without checking. Use `find`, `grep`, and `cat` to look for evidence before
marking something missing. Check the project root, `scripts/`, `.github/`, CI config files,
build manifests (`package.json`, `pyproject.toml`, `Makefile`), and the agent-instructions file.

For each FAIL, note **what specifically is absent** so the research step has a clear target.

## Step 4 — Research best-fit tools for every failing criterion

**For every criterion that scored FAIL or PARTIAL**, use web search to identify the best
currently-maintained solution for the project's specific stack.

Run this research **before** computing scores or generating the report. The recommendations in
the report should be grounded in current reality, not training-data assumptions.

For each failing criterion, search for:

> "best [criterion category] tool for [language/framework] [current year]"

Evaluate results against these filters:

- **Active maintenance** — last release within 12 months, open issues being responded to
- **Ecosystem fit** — idiomatic for the detected stack (don't recommend a Java tool for a Python project)
- **Adoption signal** — stars, downloads, or known usage in comparable projects
- **Licence** — open-source or has a viable free tier for the project's context

Record for each criterion:
- Recommended tool / approach (with a one-line rationale)
- Whether it integrates with the detected CI platform and package manager
- Any significant caveats (paid tier required, platform-specific, etc.)

Criteria that are purely structural (README present, .gitignore, env template, CODEOWNERS,
PR template, issue templates, runbooks, docs files) do not need tool research — note "no tool
needed, create the file" instead.

## Step 5 — Compute scores

For each category:
- Score = (PASS + 0.5 × PARTIAL) / (PASS + FAIL + PARTIAL)
- Report as fraction and percentage

Overall score = same formula across all non-N/A criteria.

## Step 6 — Generate the report

```markdown
# Readiness Report — <project name> — <date>

**Stack:** <languages, frameworks, package managers, CI platform>

Overall: **X/Y criteria passing (NN%)**

## Scores by Category

| Category | Score | Pass rate |
|----------|-------|-----------|
| Style & Validation | X/Y | NN% |
| Build System | X/Y | NN% |
...

---

## Passing ✓

| Criterion | Evidence |
|-----------|----------|
| README present | README.md at root |
...

---

## Partial ⚠

| Criterion | What exists | What's missing |
|-----------|-------------|----------------|

---

## Failing ✗

| Criterion | Tier | Recommended solution | Notes |
|-----------|------|----------------------|-------|
| Linter configured | Basic | <tool from research> | <one-line rationale> |
...

---

## Not applicable (N/A)

| Criterion | Reason |
|-----------|--------|

---

## Priority fixes (Basic + Intermediate only)

Numbered list of the highest-priority gaps with the specific researched recommendation for each.
```

## Step 7 — Fix mode

If `--fix` or `--fix-all` was given, work through each FAIL item using the tool identified in
Step 4.

**For `--fix`:** show the proposed change (tool chosen, config to create) and ask for
confirmation before applying.

**For `--fix-all`:** apply all auto-fixable items without prompting. Report what was fixed,
what was skipped, and what needs manual action.

### What is auto-fixable

Auto-fixable (Claude can create the file or config):

- Missing `.gitignore` — generate standard patterns for the detected stack
- Missing `.env.example` — scan source for environment variable references and create template
- Missing `README.md` — generate minimal README from project name and detected commands
- Missing agent-instructions file — generate minimal AGENTS.md from detected stack and commands
- Missing issue templates — generate standard bug and feature templates
- Missing PR template — generate standard checklist template
- Missing CODEOWNERS — generate from `git log` author history
- Missing lock file — run the detected package manager's lock command
- Missing coverage threshold — add threshold config to the detected test runner's config file
- Missing dev container — generate `.devcontainer/devcontainer.json` for the detected stack
- Missing env template — create from detected env var references in source

For each auto-fixable item, use the tool recommended by the research step, not a hardcoded
default. Generate minimal, idiomatic config for that tool based on the detected stack.

### What requires manual action (never auto-fix)

Output a clear action block for each:

```
MANUAL ACTION REQUIRED: <criterion>
  Recommended tool: <from research step>
  Steps:
    1. <concrete first step>
    2. <concrete second step>
  Estimated effort: S / M / L
```

Manual-only criteria:

- Branch protection rules (requires VCS platform admin access)
- SAST / DAST integration (requires CI credentials and policy decisions)
- Alerting (requires infra and notification channel decisions)
- Distributed tracing (requires instrumentation throughout the codebase)
- Analytics instrumentation (requires product and schema decisions)
- Secret scanning baseline (requires a clean-repo scan to establish baseline)
- Dependency update automation (requires access to configure the VCS platform or CI)

## Step 8 — After fixing

Re-scan every criterion that was touched and update the report scores.

```
Fixed N items:
  + <what was created/changed>
  ...

Score improved: X/Y → X'/Y' (NN% → NN'%)

Remaining manual actions: N items — see "Manual action required" blocks above.
```

## Honesty rules

- Never mark something PASS without actual observed evidence.
- Never mark something FAIL without checking all reasonable locations.
- If a tool is installed but not wired into hooks or CI, mark PARTIAL.
- If a config file exists but is a stub or has only placeholder content, mark PARTIAL.
- Never recommend a tool without having searched for it — training data about tools goes stale.
- Never auto-fix production code (routes, models, services) without explicit user confirmation.
