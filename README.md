# skills

Personal agent skills for Antigravity (`agy`) and other coding agents that read `~/.agents/skills/`.

![Agent Skills](https://img.shields.io/badge/Agent-Skills-6C4DD6?style=flat-square)
![Markdown](https://img.shields.io/badge/Markdown-000000?style=flat-square&logo=markdown&logoColor=white)
[![License](https://img.shields.io/badge/license-GPL--3.0-blue?style=flat-square)](https://github.com/jukefr/skills/blob/main/LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white)](https://ko-fi.com/cmoswipe)

## Skills

- [`agents-md`](./agents-md/SKILL.md): create, sync, and audit bare-minimum `AGENTS.md` files (25-line cap), extract out-of-scope project workflows into project-local `.agents/skills/` packages, reconcile `CLAUDE.md`/`GEMINI.md` siblings without drift, and run deterministic drift and reference checks (`scripts/audit_agents_md.py`).
- [`cli-app`](./cli-app/SKILL.md): architecture and polish patterns for Rust/Linux CLI and fullscreen TUI apps (first-launch setup wizard, interactive config panel with WCAG contrast tests, Kitty keyboard protocol and stderr hygiene, GitHub auto-updater with confirmation popup and compact changelog, live hot-reload on upgrade, session bug-report recorder with issue templates, automated GitHub Releases, and SHA-256 verified `install.sh`).
- [`market-research`](./market-research/SKILL.md): decision-oriented market research, competitive intelligence, Voice-of-Customer demand validation, bottom-up market sizing, go-to-market feasibility, and source-grounded profit-per-period modeling with a Bear/Base/Bull P&L calculator (`scripts/profit_model.py`).
- [`readme-md`](./readme-md/SKILL.md): write, update, trim, and audit lean, humanized GitHub `README.md` files and `docs/` folders with a coherent identity (`flat-square` badges, hero previews, progressive disclosure into `docs/`, and `scripts/audit_readme.py`).
- [`repo-standards`](./repo-standards/SKILL.md): standards for Conventional Commits messages, GitHub descriptions and topics, and applying Kay's preferred copyleft licenses (`AGPL-3.0-or-later`, `GPL-3.0-or-later`, and `CC-BY-NC-SA-4.0`).

## Installation

Clone the repository and run [`install.sh`](./install.sh) to symlink every skill directory containing a `SKILL.md` into `~/.agents/skills/` and `~/.gemini/config/skills/`:

```bash
git clone https://github.com/jukefr/skills.git ~/Projects/skills
cd ~/Projects/skills
./install.sh
```

New `agy` windows pick up the symlinked skills automatically.

## Adding and validating a skill

Create a folder at the repository root containing a `SKILL.md` with YAML frontmatter (`name` matching the folder name and a single-line `description`), validate it, run the test suite, and re-run `./install.sh`:

```bash
python3 scripts/validate_skills.py --strict .
python3 -m unittest discover -s tests
./install.sh
```

## License

GPL-3.0-or-later. See [LICENSE](./LICENSE).
