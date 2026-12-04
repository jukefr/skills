# AGENTS.md and Project-Local Skill Templates

Adapt these strictly to verified commands and invariants from the target repository. Never copy placeholder commands verbatim without confirming them against the real manifests and CI workflows.

## Contents
- [1. Bare-Minimum `AGENTS.md` Templates (<= 25 lines)](#1-bare-minimum-agentsmd-templates--25-lines)
- [2. Project-Local Skill Template (`.agents/skills/<name>/SKILL.md`)](#2-project-local-skill-template-agentsskillsnameskillmd)
- [3. Cross-Agent Shims and `.gitignore` Snippets](#3-cross-agent-shims-and-gitignore-snippets)
- [4. Optional Maintenance Automation](#4-optional-maintenance-automation)

## 1. Bare-Minimum `AGENTS.md` Templates (<= 25 lines)

### TypeScript / Node (`pnpm`) (13 lines)
```markdown
# AGENTS.md

Use `pnpm` (not `npm` or `yarn`).

## Commands
- Targeted test: `pnpm vitest run <file>`
- Typecheck and lint: `pnpm typecheck && pnpm lint`
- Full check: `pnpm test && pnpm build`

## Guardrails
- Never edit `src/gen/` manually; regenerate with `pnpm codegen`.
- Keep `src/domain/` free of imports from `src/infra/`.
- Never commit `.env*` files or secrets; ask before destructive migrations or deploys.
```

### Rust / Cargo (12 lines)
```markdown
# AGENTS.md

## Commands
- Targeted test: `cargo test -p <crate> <test_name>`
- Fast check + lint: `cargo clippy --workspace --all-targets -- -D warnings`
- Full test suite: `cargo test --workspace`
- Format check: `cargo fmt --all -- --check`

## Guardrails
- Keep integration tests serialized (`-- --test-threads=1`); they share one local SQLite file.
- Never write hidden dotfolders into user project directories; store state under `~/.config/<app>/`.
- Never commit secrets or bypass hooks with `--no-verify`.
```

### Python (`uv` + `pytest` + `ruff`) (13 lines)
```markdown
# AGENTS.md

Use `uv run` for all Python commands (never system `pip` or `python`).

## Commands
- Targeted test: `uv run pytest tests/<file>.py -k <name>`
- Lint and format: `uv run ruff check <path> && uv run ruff format --check <path>`
- Typecheck: `uv run mypy src/`
- Full suite: `uv run pytest`

## Guardrails
- Never edit `migrations/versions/` after merge; generate new revisions with Alembic.
- Never commit `.env*`, fixtures with real PII, or credentials.
```

### Monorepo Root `AGENTS.md` (13 lines)
```markdown
# AGENTS.md

Use `pnpm` at repo root and `cargo` inside `crates/`. Subdirectories carry local `AGENTS.md` files with package-specific commands.

## Workspace Commands
- JS/TS affected tests: `pnpm --filter <pkg> test`
- Rust workspace tests: `cargo test --workspace`
- Full CI check: `just ci`

## Guardrails
- Never edit `packages/schema/gen/`; run `just proto` after changing `.proto` files.
- Cross-package imports must go through public entrypoints (`index.ts` or `lib.rs`).
- Never commit secrets; ask before production deploys or destructive DB changes.
```

### Nested Monorepo Package `apps/web/AGENTS.md` (10 lines)
```markdown
# Web App (apps/web)

## Commands
- Unit test file: `pnpm --filter web vitest run <file>`
- Typecheck + lint: `pnpm --filter web typecheck && pnpm --filter web lint`
- E2E smoke: `pnpm --filter web playwright test <spec>`

## Local Rules
- All API calls must go through `src/lib/apiClient.ts` (never raw `fetch` in components).
- Keep server-only modules ending in `.server.ts` out of client bundles.
```

## 2. Project-Local Skill Template (`.agents/skills/<name>/SKILL.md`)

Create a local skill whenever a workflow, subsystem convention, or runbook falls outside the 25-line `AGENTS.md` baseline:

```markdown
---
name: <lowercase-hyphenated-name>
description: <Single-line third-person summary of what this workflow covers and exact triggers: which files, subsystems, or user requests should activate it.>
---

# <Workflow or Subsystem Title>

<One concrete sentence stating the goal and scope in this repository.>

## When This Applies
- <Specific directory, file type, or task trigger.>

## Steps
1. <Concrete step naming the exact file or symbol to inspect or edit.>
2. <Concrete step with exact repo command.>
3. <Edge case or invariant specific to this repo.>

## References (Optional)
- See [references/<guide>.md](./references/<guide>.md) for <bulky schema/template/checklist>.

## Verification
- Run `<exact command>` and confirm <observable pass condition>.
```

### Concrete Example: `.agents/skills/db-migrations/SKILL.md`
```markdown
---
name: db-migrations
description: Create, test, and verify PostgreSQL schema migrations in this repository using Drizzle. Use whenever editing src/db/schema/, adding or altering tables or indexes, generating SQL migrations, or debugging migration drift.
---

# Database Migrations

Keep schema definitions in `src/db/schema/` and generated SQL in `drizzle/` in sync without breaking zero-downtime rollouts.

## Rules
- Never hand-edit already-applied files under `drizzle/`.
- Split destructive column drops across two releases: stop reading/writing first, drop in a follow-up migration.
- Pause and ask before running migrations against staging or production.

## Steps
1. Update table definitions in `src/db/schema/`.
2. Generate SQL migration: `pnpm db:generate --name <short_slug>`.
3. Inspect the generated SQL in `drizzle/` for locking `ALTER TABLE` statements or unintended drops.
4. Apply locally and re-run seed fixtures: `pnpm db:migrate && pnpm db:seed`.

## Verification
- `pnpm vitest run tests/db/` passes cleanly against the migrated local database.
- `pnpm db:check` reports zero schema drift.
```

## 3. Cross-Agent Shims and `.gitignore` Snippets

Only create compatibility symlinks or shims when the repo uses those additional tools.

### Linux / macOS symlinks (single source of truth)
```bash
# Share AGENTS.md with Claude Code
ln -s AGENTS.md CLAUDE.md

# Share project-local skills with Claude Code (if needed)
mkdir -p .claude
ln -s ../.agents/skills .claude/skills
```

### Cross-platform / Windows `CLAUDE.md` shim (1 line)
```markdown
@AGENTS.md
```

### `.gitignore` entries for local-only overrides
```gitignore
AGENTS.override.md
CLAUDE.local.md
```

## 4. Optional Maintenance Automation

### Pull request template checkbox (`.github/pull_request_template.md`)
```markdown
- [ ] If commands, toolchains, invariants, or workflows changed, updated `AGENTS.md` (<= 25 lines) or the relevant `.agents/skills/` file.
```

### Lightweight CI drift check (optional)
If a repository vendors `audit_agents_md.py` (for example under `scripts/audit_agents_md.py`), run it in CI with `--strict --no-git` (or full git history via `fetch-depth: 0`):

```yaml
- name: Audit AGENTS.md and local skills
  run: python3 scripts/audit_agents_md.py --strict --no-git
```
