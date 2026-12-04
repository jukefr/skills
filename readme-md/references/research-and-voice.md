# Research Rationale, Voice, and Refactoring Guide

## 1. What Makes a Good README

Across open-source documentation standards (Standard Readme, Make a README, Write the Docs, Diataxis) and repository onboarding studies, the highest-performing READMEs share four traits:

1. **Fast first-visit comprehension (under 60 seconds)**: Visitors decide whether to try, trust, or close a repository above the fold. Leading with a plain title, a concrete 1 to 2 sentence summary, a single row of real status/stack/license badges, and one grounded visual preview answers "what is this, does it work, and is it for me?" before the first scroll.
2. **Short time to first run**: Putting copy-pasteable `Install` and `Quick start` commands near the top removes onboarding friction. Burying installation below architecture essays, motivation walls, or 40-row config tables causes visitors to bounce.
3. **Progressive disclosure via `docs/`**: A README that tries to serve as a landing page, full configuration reference, contributor runbook, and architecture spec serves none of those audiences well. Splitting deep material into focused `docs/<topic>.md` files linked from `## Docs` keeps the entry point fast for humans and prevents coding agents or search tools from drowning in irrelevant context.
4. **High signal-to-noise badges and formatting**: A single row of 3 to 5 accurate `flat-square` badges gives a fast health check. Vanity counters (stars, forks, repo size), perpetually red CI badges, emoji-decorated headings, and wall-to-wall bold labels read as noise and signal auto-generated filler.

## 2. Humanizing Technical READMEs

Always apply the installed `humanizer` skill (for example `~/.agents/skills/humanizer/SKILL.md`, if available) on finished `README.md` and `docs/*.md` prose. The patterns below show the most frequent AI tells that sneak into technical documentation and how to fix them for Kay's voice (plain, direct, concrete, understated).

### Sales intros and inflated significance
**Before:**
> Next-generation terminal multiplexing reimagined. `paneo` seamlessly elevates your workflow with a robust, cutting-edge experience designed for modern developers.

**After:**
> Split one terminal window into resizable panes, tabs, and movable floating windows, and keep everything running in the background even if you close your terminal or drop SSH.

### `not X but Y` contrasts and clipped negative tails
**Before:**
> `itsy` is not just another coding wrapper, it is a local-first runtime built for real constraints. No bloat. No cloud lock-in. No guesswork.

**After:**
> A Rust terminal coding agent with a fullscreen TUI built for small local models (8B to 35B) via Ollama, LM Studio, llama.cpp, vLLM, and OpenAI-compatible endpoints.

### Mechanical `**Bold Label:**` feature lists and decorative emojis
**Before:**
> ## ✨ Key Features
> - 🚀 **Blazing-Fast Discovery:** Seamlessly detects running local model servers.
> - 🎨 **Rich Theming:** Offers a diverse array of curated built-in themes.
> - 🔒 **Robust Privacy:** Stores all state locally to ensure zero repository pollution.

**After:**
> ## What it does
> - First-run Quick Setup scans for running Ollama, LM Studio, llama.cpp, vLLM, and Jan servers and reads active context windows from `/api/ps`.
> - Includes 8 built-in themes (`adaptive`, `tokyo-night`, `catppuccin-mocha`, `dracula`, `gruvbox-dark`, `rose-pine`, `light`, `minimal`) with live preview in `Ctrl+,`.
> - Stores per-project memory and the tree-sitter code graph under `~/.config/itsy/` so nothing is written into your repository.

### Em dashes, spaced hyphens, and curly quotes
**Before:**
> Configuration lives in `config.toml` — changes reload live without restarting — and the default “adaptive” preset inherits your terminal’s palette.

**After:**
> Configuration lives at `~/.config/paneo/config.toml`. Saving changes reloads themes, borders, and keybindings live across attached windows, and the default `adaptive` preset inherits your terminal's ANSI palette.

### Staged openers, dramatic closers, and horizontal rules
**Before:**
> Here's what you need to know before getting started. Let's dive in!
>
> ---
>
> ## Installation
> ...
>
> ---
>
> Ready to transform your terminal? Give it a spin today!

**After:**
> ## Install
> ...
> (End cleanly on `## License` with no sales closer and no `---` dividers between sections.)

## 3. Before and After: Trimming a Bloated README

### Before: 330-line kitchen-sink `README.md` (anti-pattern)
- Opens with an 8-bullet internal stack dump, em dashes everywhere, and links to `AGENTS.md`.
- No `flat-square` badges and no visual preview.
- Embeds a 35-row environment variable table, a 20-row pre-push hook table, hardcoded dev test accounts, a staging deployment checklist with internal TODOs, a 25-line ASCII directory tree, and personal local machine paths (`/home/alice/...`).
- Separates every section with `---` horizontal rules.

### After: ~65-line `README.md` + focused `docs/`
- **`README.md` (~65 lines)**:
  - `# Project` + 1 concrete sentence + 4 `flat-square` badges (Stack, License, Ko-fi) + hero preview image.
  - `## What it does`: 4 concrete user-facing bullets.
  - `## Run locally`: 6-line copy-paste setup (`docker compose up -d`, install, `dev`).
  - `## Docs`: links to `docs/configuration.md`, `docs/development.md`, `docs/architecture.md`, and `docs/deployment.md`.
  - `## License`: SPDX identifier and `[LICENSE](./LICENSE)`.
- **Extracted to `docs/`**:
  - `docs/configuration.md`: full backend and frontend environment variable tables.
  - `docs/development.md`: test suites, devcontainer, Turborepo commands, and pre-push quality gates.
  - `docs/architecture.md`: workspace layout and service boundaries.
  - `docs/deployment.md`: staging deploy pipeline and operational runbooks.
- **Deleted outright**: internal scratch TODOs, local `/home/...` paths, repeated `---` dividers, and `AGENTS.md` rules (kept solely in `AGENTS.md`).
