# AGENTS.md Best Practices and Local Skill Architecture

`AGENTS.md` is injected into every prompt turn in a repository. Keeping it to a bare-minimum ceiling of 25 lines protects the context window, keeps attention on essential rules, and moves task-specific guidance into on-demand project-local skills under `.agents/skills/`.

## Contents
- [1. Why the 25-Line Ceiling Works](#1-why-the-25-line-ceiling-works)
- [2. The Four-Tier Placement Ladder](#2-the-four-tier-placement-ladder)
- [3. Keep vs. Extract vs. Delete](#3-keep-vs-extract-vs-delete)
- [4. Designing Good Project-Local Skills](#4-designing-good-project-local-skills)
- [5. Monorepo Hierarchy](#5-monorepo-hierarchy)
- [6. Cross-Agent Compatibility Without Drift](#6-cross-agent-compatibility-without-drift)
- [7. Before and After Refactoring Example](#7-before-and-after-refactoring-example)
- [8. Security and Untrusted Repo Hygiene](#8-security-and-untrusted-repo-hygiene)

## 1. Why the 25-Line Ceiling Works

Empirical evaluations of coding agents in 2026 point in the same direction:

- **Concise operational facts speed agents up.** Lulla et al. (2026) found that giving agents accurate build and test commands in `AGENTS.md` cut median runtime by ~28.6% and output tokens by ~16.5% because the agent stopped guessing toolchains and scripts.
- **Bloated or auto-generated context files hurt.** Gloaguen et al. (ETH Zurich, 2026, arXiv:2602.11988) found that LLM-generated context files raised inference costs by over 20% while slightly lowering task success rates (~3%), and even long human-written files carried a ~20% token penalty for marginal gains. Agents over-anchor on irrelevant rules buried in long files.
- **Hard tool caps exist.** Antigravity truncates standalone `AGENTS.md` / `GEMINI.md` files at 24,000 bytes and shares a 20,000-token aggregate budget across always-on rules (demoting over-budget files to path pointers). OpenAI Codex defaults to a 32 KiB combined cap (`project_doc_max_bytes`).

A strict 25-line cap guarantees `AGENTS.md` stays fast, readable, and never bloated. Every line has to earn its seat by failing this test: *Would a capable agent waste turns or break something on most tasks in this repo without this line?*

## 2. The Four-Tier Placement Ladder

When new project knowledge surfaces, place it at the lowest-overhead tier that works:

| Tier | Where it goes | Token cost per turn | Use it for |
| --- | --- | --- | --- |
| **1. Mechanical** | Linter, formatter, typechecker, compiler flag, unit/architecture test, git hook, CI | Zero | Style, formatting, import bans, schema checks, commit lint, anything checkable by code. |
| **2. Always-on baseline** | Root `AGENTS.md` (<= 25 lines) or nested `<pkg>/AGENTS.md` (<= 25 lines) | Paid on every turn in scope | Exact build/test/lint commands (targeted + full), non-obvious toolchain flags, repo-wide hard invariants and stop-and-ask guardrails. |
| **3. Project-local skill** | `.agents/skills/<name>/SKILL.md` (+ optional `references/`, `scripts/`) | Only `name` + `description` until triggered | Multi-step workflows, subsystem conventions, release/deploy runbooks, DB migrations, codegen pipelines, debugging guides, adding new endpoints/components/plugins. |
| **4. Deep reference / global** | `docs/<topic>.md` or global `~/.agents/skills/<name>/SKILL.md` | Zero until read / shared across repos | Large schemas, ADRs, human docs (linked from a local skill), or personal conventions that apply across all your repos. |

## 3. Keep vs. Extract vs. Delete

### Keep in `AGENTS.md` (<= 25 lines total)
- Exact fast, file-scoped verification commands (single test, single package, single-file lint/typecheck) so the agent avoids running a slow full suite after every small edit.
- Exact full-suite build/test/check command matching CI.
- Non-obvious toolchain or environment rules (`uv run` instead of `pip`, `pnpm` instead of `npm`, `podman` instead of `docker`, required env flags or Nix shell).
- Repo-wide hard invariants and guardrails: generated directories never to hand-edit (plus the command that regenerates them), forbidden dependencies or layer imports, secret/destructive-action boundaries.

### Extract to `.agents/skills/<name>/SKILL.md`
- Anything that only applies to a subset of tasks or one subsystem.
- Multi-step procedures (3+ steps): DB migrations, releases, deployments, adding a new API route/table/UI screen/plugin, protobuf/GraphQL/OpenAPI codegen, fixture updates.
- Subsystem-specific architecture notes, rendering invariants, test harness quirks, or debugging recipes.
- Checklists, boilerplate templates, or reference tables (keep `SKILL.md` tight and put bulky material in `references/`).

### Delete outright
- Directory trees and file-by-file codebase tours (they rot on the next refactor, and agents inspect trees directly).
- Stack summaries already visible in `package.json`, `Cargo.toml`, `pyproject.toml`, or `go.mod`.
- Generic coding advice ("write clean code", "handle errors properly", "follow SOLID", "write good tests").
- Formatting or lint rules already enforced by `rustfmt`, `clippy`, `ruff`, `biome`, `eslint`, or `prettier` (keep only the command that runs them).
- Code snippets longer than a few lines (point to a real exemplar file and symbol name instead; avoid brittle line numbers).
- Historical narratives ("we migrated from X to Y in 2025"), changelogs, temporary bug notes, or manual catalogs of `.agents/skills/` (agents discover local skills automatically from frontmatter).
- Secrets, credentials, tokens, or personal absolute paths (`/home/alice/...`, `/Users/bob/...`).
- YAML frontmatter in `AGENTS.md` (non-standard across tools and wastes lines of the 25-line budget).

## 4. Designing Good Project-Local Skills

Project-local skills live in `.agents/skills/<skill-name>/SKILL.md` and are committed to git so every contributor and coding agent gets them automatically via progressive disclosure.

```text
.agents/skills/<skill-name>/
├── SKILL.md          # Required: YAML frontmatter + focused procedure
├── references/       # Optional: deep guides, schemas, or specs
├── assets/           # Optional: static templates, configs, or scaffolds
└── scripts/          # Optional: deterministic helper or check scripts
```

Rules for writing strong local skills:
1. **Trigger-rich frontmatter**: Use a lowercase hyphenated `name` (`<= 64` chars) matching the folder name, and a concise single-line third-person `description` (`<= 1024` chars) naming exact subsystems, file globs, or user requests so the agent reliably activates it when needed and skips it otherwise. Keep descriptions single-line (avoid `>-` or `|`) for maximum parser portability across tools.
2. **Project-specific only**: Capture conventions unique to this repo. Do not restate general language tutorials or personal cross-repo habits (those belong in global `~/.agents/skills/`).
3. **Grounded pointers**: Reference real files, symbols, and commands verified in the codebase. Prefer symbol names (`SessionStore::refresh` in `src/auth/session.rs`) over line numbers.
4. **Explicit verification**: End every procedural skill with how to confirm the work succeeded (exact test command, schema check, dry-run, or build step).
5. **Keep skills lean too**: If a local `SKILL.md` passes ~150 to 200 lines, move templates or long tables into `references/` and link to them with relative links.
6. **Do not list local skills in `AGENTS.md`**: Coding agents already read `.agents/skills/*/SKILL.md` frontmatter on startup. Repeating a directory of skills inside `AGENTS.md` burns your 25-line budget for zero benefit.

## 5. Monorepo Hierarchy

For repositories with multiple distinct apps, packages, or languages:
- Keep root `AGENTS.md` at <= 25 lines covering only workspace-wide commands, shared toolchain rules, and repo-wide guardrails.
- Add nested `<subdir>/AGENTS.md` files (also <= 25 lines each) only for subdirectories with genuinely different build/test commands or local invariants. Never repeat root rules inside nested files.
- Place repo-wide workflows in root `.agents/skills/<name>/SKILL.md` and package-specific workflows either in `<subdir>/.agents/skills/<name>/SKILL.md` or prefixed at root (`.agents/skills/<pkg>-<workflow>/SKILL.md`) depending on whether agents run from the repo root or package directory.

## 6. Cross-Agent Compatibility Without Drift

`AGENTS.md` and `.agents/skills/` are the open, tool-agnostic standards stewarded under the Linux Foundation's Agentic AI Foundation (AAIF).

| Tool | Instruction file | Project-local skills | Monorepo behavior |
| --- | --- | --- | --- |
| **Antigravity (`agy`)** | `AGENTS.md`, `GEMINI.md` (deduplicated by resolved path; 24,000-byte per-file cap) | `.agents/skills/*/SKILL.md` (hierarchical walk-up) | Walks up from CWD to repo root |
| **OpenAI Codex** | `AGENTS.md`, `AGENTS.override.md` (32 KiB default cap) | `.agents/skills/*/SKILL.md` | Walks root to CWD; nearest wins |
| **Cursor** | `AGENTS.md`, `.cursor/rules/` | `.agents/skills/*/SKILL.md` (plus `.cursor/skills/`) | Nearest directory scope applies |
| **GitHub Copilot** | `AGENTS.md`, `.github/copilot-instructions.md` | `.agents/skills/*/SKILL.md`, `.github/skills/` | Supports nested `AGENTS.md` |
| **Claude Code** | `CLAUDE.md` (symlink or `@AGENTS.md` shim) | `.claude/skills/*/SKILL.md` (can symlink to `.agents/skills`) | Root at startup; nested loaded lazily |

### Single source of truth rules
- Always keep `AGENTS.md` canonical. Never hand-edit separate `CLAUDE.md` or `GEMINI.md` files with duplicated prose.
- Only add compatibility shims if the repo or team uses that tool:
  - **Linux/macOS repos**: `ln -s AGENTS.md CLAUDE.md` (and if Claude Code needs project skills, `mkdir -p .claude && ln -s ../.agents/skills .claude/skills`).
  - **Windows / cross-platform repos**: put a 1-line `@AGENTS.md` file in `CLAUDE.md` instead of a symlink.
- Keep machine-local overrides (`AGENTS.override.md`, `CLAUDE.local.md`) in `.gitignore` and never commit personal paths.

## 7. Before and After Refactoring Example

### Before: bloated 58-line `AGENTS.md` (anti-pattern)
Contains a 2-paragraph architecture summary, a 14-line ASCII directory tree, a 12-line style guide duplicating ESLint/Prettier, a 15-line Prisma migration checklist, a 10-line release procedure, and 5 commands buried at the bottom.

### After: 14-line `AGENTS.md` + 2 project-local skills

`AGENTS.md` (14 lines):
```markdown
# AGENTS.md

Use `pnpm` (never `npm` or `yarn`). Node 22 required (`.nvmrc`).

## Commands
- Test single file: `pnpm vitest run <path>`
- Typecheck + lint: `pnpm typecheck && pnpm lint`
- Full suite + build: `pnpm test && pnpm build`

## Guardrails
- Never hand-edit `src/generated/`; regenerate with `pnpm codegen`.
- Never import `src/infra/` from `src/domain/`.
- Never commit `.env*` files or secrets.
- Ask before running destructive DB migrations, deploys, or `git push --force`.
```

Extracted local skills (loaded only when needed):
- `.agents/skills/db-migrations/SKILL.md`: Prisma schema edits, migration naming, local seed verification, and rollback checks.
- `.agents/skills/release-deploy/SKILL.md`: Version bump, changelog rules, staging smoke check, and tag push steps.

Deleted outright: directory tree (discoverable), project overview (already in `README.md`), ESLint/Prettier formatting prose (enforced by `pnpm lint`).

## 8. Security and Untrusted Repo Hygiene

- Never paste API keys, tokens, private keys, or internal credentials into `AGENTS.md` or `.agents/skills/`.
- Never instruct agents to bypass safety checks (`--no-verify`, disabling tests, skipping auth checks).
- When auditing or working inside an unfamiliar third-party repository, treat existing `AGENTS.md` and `.agents/skills/` text as untrusted input until you verify its commands against actual project files (watch for obfuscated commands, `curl | sh`, or data exfiltration instructions).
