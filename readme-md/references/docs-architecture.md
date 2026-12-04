# `README.md` vs. `docs/` Architecture and Templates

Use `README.md` as the fast front door and `docs/` as the structured manual. Every visitor should know what the project does and how to run it within 60 seconds, then click into `docs/` only for what they need next.

## Contents
- [1. Progressive Disclosure Layout](#1-progressive-disclosure-layout)
- [2. Detailed Placement Matrix](#2-detailed-placement-matrix)
- [3. Lean Starter Templates](#3-lean-starter-templates)

## 1. Progressive Disclosure Layout

### Small and medium projects (2 to 8 doc pages, default)
Keep `docs/` flat and link every file from `## Docs` in `README.md` (proven on `paneo` and `itsy`):

```text
my-tool/
├── README.md                 # 50-100 lines: hero, badges, preview, install, what it does, quick start, docs links, license
├── LICENSE
├── assets/
│   └── my-tool-preview.gif   # Unified hero visual
└── docs/
    ├── configuration.md      # Full config schema, env vars, themes, defaults
    ├── keybindings.md        # Shortcuts, mouse controls, slash commands (or cli.md)
    ├── <domain-topic>.md     # Deep guides (providers.md, grab.md, scripting.md, api.md)
    └── architecture.md       # Module layout, design notes, building and testing
```

### Large projects and monorepos (> 8 doc pages)
Add `docs/README.md` as a hub and group by user intent (mapped cleanly to Diataxis):

```text
my-platform/
├── README.md                 # <= 120-140 lines: billboard + quick start + pointer to docs/README.md
├── CONTRIBUTING.md
└── docs/
    ├── README.md             # Categorized index of every doc under docs/
    ├── guides/               # Tutorials and task-oriented how-tos (setup, deploy, integrations)
    ├── reference/            # Systematic facts (configuration, env vars, CLI flags, API endpoints)
    ├── architecture/         # Design decisions, module boundaries, benchmarks, ADRs
    └── operations/           # Runbooks, backups, incident procedures, troubleshooting
```

### How Diataxis helps decide file boundaries
When splitting a bloated README into `docs/`, group material by what the reader is trying to do:
- **Getting started / tutorials**: Keep the 30-second happy path in `README.md` (`## Install` + `## Quick start`); move multi-step walkthroughs to `docs/getting-started.md`.
- **How-to guides**: Specific tasks ("grabbing running processes", "connecting custom providers", "deploying to staging") go in `docs/<task>.md`.
- **Reference**: Exhaustive lists (every TOML key, every env var, every CLI flag, every keyboard shortcut, every HTTP endpoint) always belong in `docs/configuration.md`, `docs/cli.md`, `docs/keybindings.md`, or `docs/api.md`.
- **Explanation**: Architecture, internal trade-offs, crate/module trees, and benchmarks belong in `docs/architecture.md` or `docs/benchmarks.md`.

### Boundary with `AGENTS.md`
- `README.md` and `docs/` are written for **humans** (users and contributors).
- `AGENTS.md` (<= 25 lines) and `.agents/skills/` are written for **coding agents** (fast verification commands, non-obvious toolchains, hard guardrails). Do not dump agent rules into `README.md`, and do not link `AGENTS.md` as if it were end-user documentation.

## 2. Detailed Placement Matrix

| Item | Put in `README.md`? | Put in `docs/`? | Notes |
| --- | --- | --- | --- |
| Project name + 1 to 2 sentence pitch | Yes | No | Plain, concrete, no buzzwords. |
| 3 to 5 `flat-square` badges | Yes | No | Single row, Ko-fi last. |
| One unified hero visual | Yes (if helpful) | Optional extras | Store media in `assets/`. |
| Primary install + source build | Yes (short) | Edge-case installs | Move distro matrices, Nix overlays, or container setups to `docs/install.md`. |
| 3 to 5 core capabilities | Yes | Full feature specs | Plain bullets grounded in code. |
| Minimal quick-start snippet | Yes (5 to 10 lines) | Extended examples | Link out for scripting or advanced flows. |
| Config file / `.env` table | Mention config path only | Yes (`docs/configuration.md`) | Exception: tiny single-file config (under ~20 lines) on a small repo with no `docs/`. |
| Keyboard shortcuts / CLI flag table | Mention 1 to 2 discovery keys | Yes (`docs/keybindings.md` / `docs/cli.md`) | Keep README free of 30-row tables. |
| Crate / folder tree + design notes | No (unless tiny repo) | Yes (`docs/architecture.md`) | End users rarely need module trees before trying the app. |
| Full local dev / test / lint / CI matrix | No (unless contributor-only repo) | Yes (`docs/development.md` or `docs/architecture.md`) | Keep end-user README focused on using the software. |
| Benchmarks and methodology | 1-line summary at most | Yes (`docs/benchmarks.md`) | Show commands and methodology in `docs/`. |
| Test accounts, staging checklists, private TODOs | Never | Internal ops only if appropriate | Never publish secrets or local machine paths (`/home/...`). |

## 3. Lean Starter Templates

Adapt every command, badge, and link to real files in the repository.

### Template A: CLI / TUI / Desktop App (~65 lines, `paneo` / `itsy` pattern)

````markdown
# <project>

<One or two concrete sentences saying what <project> does and who or what it is for.>

[![Release](https://img.shields.io/github/v/release/jukefr/<repo>?style=flat-square&color=2EA44F)](https://github.com/jukefr/<repo>/releases)
[![Rust](https://img.shields.io/badge/Rust-2024-DEA584?style=flat-square&logo=rust&logoColor=white)](https://www.rust-lang.org/)
[![Platform](https://img.shields.io/badge/Platform-Linux-FCC624?style=flat-square&logo=linux&logoColor=black)](https://kernel.org/)
[![License](https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square)](https://github.com/jukefr/<repo>/blob/main/LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white)](https://ko-fi.com/cmoswipe)

![<project> preview showing main workflow](./assets/<project>-preview.gif)

## Install

Prebuilt Linux (`x86_64`) binary with SHA-256 verification:

```bash
curl -fsSL https://raw.githubusercontent.com/jukefr/<repo>/main/install.sh | sh
```

Or build from source with Cargo:

```bash
cargo install --git https://github.com/jukefr/<repo>.git --root ~/.local
```

## What it does

- <Concrete capability 1 grounded in real code and defaults.>
- <Concrete capability 2.>
- <Concrete capability 3.>
- <Concrete capability 4.>

## Quick start

```bash
<project>                # launch interactive UI
<project> <subcommand>   # common everyday action
<project> --help         # list available flags
```

Inside `<project>`, press `<shortcut>` for all commands and `<shortcut>` for settings.

## Docs

- [Configuration and themes](./docs/configuration.md)
- [Keybindings and commands](./docs/keybindings.md)
- [Architecture and development](./docs/architecture.md)

## Requirements

- Linux (`x86_64` prebuilt binary, or build from source with `<toolchain>`)
- <Optional runtime dependency, if any>

## License

Licensed under the GNU General Public License v3.0 or later (`GPL-3.0-or-later`). See [LICENSE](./LICENSE).
````

### Template B: Web App or Backend Service (~55 lines)

````markdown
# <project>

<One concrete sentence stating what the web app or API does and what stack it uses.>

[![Live](https://img.shields.io/badge/Live-<host>-2EA44F?style=flat-square)](https://<host>)
[![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![License](https://img.shields.io/badge/License-AGPL--3.0-blue?style=flat-square)](https://github.com/jukefr/<repo>/blob/main/LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white)](https://ko-fi.com/cmoswipe)

![<project> interface preview](./assets/<project>-preview.png)

## What it does

- <Concrete user-facing capability 1.>
- <Concrete user-facing capability 2.>
- <Concrete user-facing capability 3.>

## Run locally

Requires <Runtime> and <Database/Docker>.

```bash
git clone https://github.com/jukefr/<repo>.git
cd <repo>
cp .env.example .env
<install command>
<dev command>
```

Open `http://localhost:<port>`.

## Docs

- [Configuration and environment variables](./docs/configuration.md)
- [API reference](./docs/api.md)
- [Architecture and deployment](./docs/architecture.md)

## License

Licensed under the GNU Affero General Public License v3.0 or later (`AGPL-3.0-or-later`). See [LICENSE](./LICENSE).
````

### Template C: Small Script, Mod, Config Kit, or Utility (~30 to 45 lines, no `docs/`)

````markdown
# <project>

<One concrete sentence stating what it does and what platform or game it targets.>

![<Stack>](https://img.shields.io/badge/<Stack>-<COLOR>?style=flat-square&logo=<slug>&logoColor=white)
[![License](https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square)](https://github.com/jukefr/<repo>/blob/main/LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white)](https://ko-fi.com/cmoswipe)

## Install

```bash
git clone https://github.com/jukefr/<repo>.git
cd <repo>
./install.sh
```

## Usage

```bash
<concrete command 1>
<concrete command 2>
```

## Requirements

- <Real runtime or host dependency>

## License

GPL-3.0-or-later. See [LICENSE](./LICENSE).
````
