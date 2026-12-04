---
name: readme-md
description: Write, update, trim, and audit lean GitHub README.md files and docs/ folders with flat-square badges, hero previews, and humanized prose. Use when creating or shortening a README, adding or verifying badges or preview media, organizing docs/, or syncing user docs after code changes. Not for AGENTS.md, licenses, or commits (use agents-md or repo-standards).
license: GPL-3.0-or-later
compatibility: Requires Python 3 for scripts/audit_readme.py (optional network access for --check-badges and git for branch checks).
---

# README.md and `docs/` Architecture

Keep every `README.md` lean, scannable in under 60 seconds, and consistent across Kay's (`jukefr`) projects, moving deep references, full configurations, keybinding tables, and architecture notes into `docs/`.

## Bundled resources

Paths below are relative to this skill directory; load only when needed:
- [references/badges-and-media.md](references/badges-and-media.md): Read when adding or checking `flat-square` badges, Simple Icons slugs, colors, or capturing/optimizing hero visual previews.
- [references/docs-architecture.md](references/docs-architecture.md): Read when splitting a README into `docs/`, applying Diataxis boundaries, or picking a project-type starter template.
- [references/research-and-voice.md](references/research-and-voice.md): Read when refactoring a bloated README or reviewing prose against common AI tells.
- [scripts/audit_readme.py](scripts/audit_readme.py): Run to verify length budgets, badge style/order/HTTP SVG rendering, link and anchor integrity, `docs/` orphan reachability, stale URLs, and prose tells.

Pair with `repo-standards` for licensing policy, GitHub repository metadata, and Conventional Commits, and with `agents-md` for coding-agent instructions (`AGENTS.md` and `.agents/skills/`).

## 1. Coherent Identity and README Blueprint

Every project README follows the same predictable top-to-bottom shape proven on `paneo` and `itsy`, scaled honestly to the size of the project.

### Above the fold (in this exact order)
1. **Plain title (`# Project Name`)**: Match the project or repository name. No emojis, no tagline stuffed into the heading, and no link to a forge.
2. **One-line pitch**: One or two concrete sentences explaining what the project does and who or what it is for. A plain comparison is welcome when it clarifies fast (for example, "a mouse-friendly alternative to `tmux`").
3. **Single-row `flat-square` badges**: 3 to 5 relevant badges on consecutive lines with no blank lines between them, ending with the mandatory Ko-fi badge (see Section 3).
4. **Optional status callout**: Add a short GitHub alert (`> [!NOTE]`) or 1-line blockquote only when an important caveat helps the visitor immediately (for example alpha status or "server-side mod only"). Skip otherwise.
5. **Hero visual preview (when practical)**: One focused image, animated GIF, or GitHub video right below the badges showing the real project at a glance. Skip for tiny scripts or text-only repos where a graphic would be filler.

### User-first body sections
1. **`## Install`** (or `## Run locally` for services and web apps): Put the fastest copy-paste install path first (one-line installer or package manager), followed by the build-from-source fallback.
2. **`## What it does`**: 3 to 5 concrete bullets grounded in real code, defaults, and capabilities. Write plain sentences instead of `**Bold Label:**` filler lists.
3. **`## Quick start`** (or `## Usage`): One tight, copy-pasteable command or code block with short aligned comments, plus one sentence telling the user how to discover the rest inside the app (for example `Ctrl+Space` or `/`).
4. **`## Docs`**: A short bullet list of relative links into `docs/` (for example `- [Configuration and themes](./docs/configuration.md)`). Include only when the project has a `docs/` folder.
5. **`## Requirements`**: 2 to 4 short bullets listing real runtime, OS, or optional dependencies. Omit if trivial or already covered by `## Install`.
6. **`## License`**: License name, SPDX identifier, link to `[LICENSE](./LICENSE)`, and any upstream attribution or third-party license note.

### Size budgets
- **Tiny script, single-file tool, or exercise**: ~25 to 50 lines. No `docs/` folder.
- **Standard CLI, TUI, app, library, mod, or web service**: **~50 to 100 lines** (soft ceiling **120 lines**, matching `paneo` at 72 lines and `itsy` at 65 lines).
- **Large monorepo or multi-service product**: Keep root `README.md` at **<= 120 to 140 lines** as a gateway, moving setup matrices, architecture, and runbooks into `docs/`.

## 2. Placement Rule: What Goes in `README.md` vs. `docs/`

Route every piece of documentation to the right layer instead of piling everything into the root README:

| Content | Where it goes | Rule |
| --- | --- | --- |
| Identity, pitch, badges, hero visual, fast install, 3 to 5 core capabilities, quick start, docs index, requirements, license | `README.md` | Must earn its spot in a 60-second first visit. |
| Full config files (`config.toml`, `.env` tables), theme catalogs, env var matrices | `docs/configuration.md` | Reference material needed after install. |
| Full keybindings, mouse controls, CLI flag tables, slash commands | `docs/keybindings.md` or `docs/cli.md` | Lookup tables belong in `docs/`, not on the landing page. |
| Provider setups, platform guides, scripting/API specs, specialized features, deployment | `docs/<topic>.md` | One focused file per topic (`providers.md`, `scripting.md`, `api.md`, `deployment.md`). |
| Architecture, crate/module trees, design notes, contributor build/test steps, benchmarks | `docs/architecture.md`, `docs/development.md`, `docs/benchmarks.md` | Keep contributor depth out of the end-user landing flow. |
| Troubleshooting, FAQs, migration guides | `docs/troubleshooting.md`, `docs/migration.md` | Just-in-time help linked from `## Docs`. |
| Coding-agent commands, toolchains, and hard guardrails | `AGENTS.md` + `.agents/skills/` | Follow the `agents-md` skill; never duplicate agent ops in `README.md`. |
| Release history, contribution rules, issue forms | `CHANGELOG.md`, `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/` | Standard GitHub repository files. |
| Internal scratch notes, private TODOs, local `/home/...` paths, stale forge URLs | Delete | Never leak private workflow clutter into public docs. |

### `docs/` conventions
- **Start flat**: For 2 to 8 documents, keep lowercase hyphenated topic files directly inside `docs/` (`configuration.md`, `keybindings.md`, `architecture.md`).
- **Add an index only when large**: Once `docs/` grows past ~8 to 10 files, add `docs/README.md` and group files by user intent (guides, reference, architecture, operations).
- **Zero orphans, zero empty stubs**: Every `docs/*.md` file must be linked from `README.md` (`## Docs`) or `docs/README.md`. Do not create a `docs/` folder for a 10-line note that fits naturally in the README.
- **Single source of truth**: Never copy full tables or configs into both `README.md` and `docs/`. Give a minimal working snippet in `README.md` and link to `docs/` for the complete reference.
- **Same writing bar**: Every file in `docs/` gets the same grounding, sentence-case headings, and humanizer pass as `README.md`.

## 3. Badges and Visual Previews

### Badge rules (details in `references/badges-and-media.md`)
- Use `style=flat-square` on every Shields badge, placed on consecutive lines so they render as one clean horizontal row.
- Include **3 to 5 badges** total in this order:
  1. **Status, Live URL, Release, or Registry** (0 to 2, strictly verified): live app URL (`#2EA44F`, only if HTTP 200), GitHub release (`github/v/release/jukefr/<repo>?style=flat-square&color=2EA44F`, only if releases actually exist), `Status-Alpha` / `Status-WIP` (`F59E0B`) before stable release, registry downloads, or CI status (only if an active passing workflow exists).
  2. **Core stack or platform** (1 to 2 max) with verified Simple Icons `logo=` slugs and readable `logoColor=`.
  3. **License badge** linking to `https://github.com/jukefr/<repo>/blob/<default-branch>/LICENSE`, matching `LICENSE` and package manifests (see `repo-standards` for license policy).
  4. **Mandatory Ko-fi badge (always last)**:
     ```markdown
     [![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white)](https://ko-fi.com/cmoswipe)
     ```
- **Skip vanity and broken badges**: Never add star counts, fork counts, repo-size badges, multi-row badge walls, or perpetually failing CI badges.

### Visual preview rules
- Prefer one unified hero visual showing the main surfaces together over scattered screenshots.
- Store committed PNG, SVG, and GIF files in `assets/` (or the repo's existing media folder) and reference them with relative paths and descriptive alt text.
- Choose the format that fits: static PNG/SVG (or Mermaid diagram) for static UIs and flows; palette-optimized GIF (~900 to 1200 px wide) for terminal sessions and motion; GitHub user-attachment video (not bulky committed `.mp4`/`.webm` files) for 60 fps or audio demos.
- Ground every visual in real screenshots, terminal captures, or codebase assets, and clean up temporary generator artifacts.

## 4. Workflows

### Mode A: Write a new README
1. **Inspect ground truth first**: Read real manifests (`Cargo.toml`, `package.json`, `pyproject.toml`, `Makefile`, `flake.nix`), `install.sh`, `LICENSE`, `.github/workflows/`, source entrypoints, and git default branch and tags. Never invent flags, scripts, endpoints, or badges.
2. **Draft within the lean budget**: Follow the Section 1 blueprint. Put deep configuration, keybindings, and architecture straight into `docs/` rather than inflating `README.md`.
3. **Run the humanizer pass** (Section 5) and **verify** (Section 6).

### Mode B: Update after project changes
1. Update `README.md` and affected `docs/*.md` in the same task when install steps, user-facing features, CLI flags, config keys, shortcuts, or requirements change.
2. Enforce **one-in, one-out**: if an addition pushes `README.md` past ~100 to 120 lines, extract the deeper reference section into `docs/<topic>.md` and leave a short link in `## Docs`.
3. Verify changed commands, badges, and links with `audit_readme.py`.

### Mode C: Trim and refactor a bloated README
1. Run `python3 scripts/audit_readme.py <repo_path>` to flag length, missing badges, large tables, broken links, stale URLs, and prose tells.
2. Move reference tables, env var lists, full config examples, directory trees, and dev/deploy runbooks into focused `docs/<topic>.md` files without losing real technical facts.
3. Rebuild root `README.md` to the Section 1 blueprint with a clean `## Docs` index.
4. Preserve genuine project artifacts (real screenshots, real config values, intentional author character) while deleting leaked internal notes and stale links.
5. Run the humanizer pass across `README.md` and every new or edited `docs/*.md` file, then verify.

## 5. Mandatory Humanizer Pass and Grounding

Before finishing any new or rewritten `README.md` or `docs/*.md`, read and apply the installed `humanizer` skill (for example `~/.agents/skills/humanizer/SKILL.md`, if available) and enforce every rule below.

Check every edited doc against Kay's voice (plain, direct, concrete, understated):
- **No `not X but Y` contrasts** or clipped negative tails ("No accounts. No bloat.").
- **No dramatic one-line closers** or staged openers ("Here's what you need to know", "Let's dive in").
- **No forced triads** added for rhythm rather than meaning.
- **No em dashes (`—`), en dashes (`–`), spaced double hyphens (` -- `), or curly quotes** in prose. Use commas, periods, colons, or parentheses, and straight quotes (`'`, `"`).
- **No stock AI words**: avoid `actually`, `additionally`, `align with`, `bolstered`, `crucial`, `deep dive`, `delve`, `enduring`, `enhance`, `garner`, `highlight`, `interplay`, `intricate`, `key` (adjective), `landscape`, `meticulous`, `pivotal`, `quietly`, `robust`, `showcase`, `tapestry`, `testament`, `underscore`, `valuable`, `vibrant`, `seamless`, `elevate`, `unlock`, `leverage`, `cutting-edge`.
- **No decorative formatting**: use sentence-case headings, skip decorative emojis in headings and bullets, skip horizontal rules (`---`) between every section, and avoid turning every bullet list into `**Bold Label:** text` when plain bullets or prose read better.
- **Clean URLs**: point clone commands, issue links, and repo links to `https://github.com/jukefr/<repo>` (never stale `code.juke.fr`, `code.eutychia.org`, `codeberg.org/juke`, or dead `*.paas.juke.fr` URLs).

## 6. Verification Gate

Run the bundled auditor before committing:

```bash
python3 scripts/audit_readme.py --check-badges --strict <repo_path>
```

Confirm every item passes:
- [ ] `README.md` fits the lean size budget, follows the coherent top-to-bottom structure, and puts deep references in `docs/`.
- [ ] Every `img.shields.io` badge uses `style=flat-square`, renders on one clean row (3 to 5 badges), returns HTTP 200 with a clean SVG and rendered icon (when `logo=` is set), points `License` to the real default branch, and places Ko-fi last.
- [ ] Every command, flag, path, env var, and script in `README.md` and `docs/` exists in the live repository.
- [ ] Every `docs/*.md` file is linked (no orphans) and every relative link and image resolves.
- [ ] Any visual preview was inspected for readability, contrast, current UI accuracy, and reasonable file size.
- [ ] `README.md` and all edited `docs/*.md` files passed the `humanizer` check with zero em/en dashes, curly quotes, stale forge URLs, or AI tells.
