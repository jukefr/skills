---
name: repo-standards
description: >-
  Standards for writing humanized, high-quality GitHub READMEs, badges, repo
  metadata (descriptions and topics), and choosing/applying Kay's preferred
  copyleft licenses (AGPL-3.0, GPL-3.0, CC BY-NC-SA 4.0). Use whenever creating
  a new repository, writing or improving a README, adding badges, setting GitHub
  descriptions or topics, or choosing/updating a project's LICENSE file.
---

# Repository, README, and Licensing Standards

Follow these standards for all of Kay's (`jukefr`) repositories.

## 1. Licensing Policy

Apply the right license based on project type and copyright ownership:

| Project type | License | SPDX | Badge label |
| --- | --- | --- | --- |
| Web apps, backend services, APIs, bots, hosted tools | GNU AGPL v3.0 or later | `AGPL-3.0-or-later` | `AGPL--3.0` |
| Desktop/mobile apps, CLIs, libraries, game/VR mods, scripts, configs/dotfiles, C/Rust/Python code | GNU GPL v3.0 or later | `GPL-3.0-or-later` | `GPL--3.0` |
| Non-code creative works (writing, documentation, prose templates, art, assets) | CC BY-NC-SA 4.0 | `CC-BY-NC-SA-4.0` | `CC%20BY--NC--SA%204.0` |

### Rules for applying licenses
- Fetch the exact canonical text so GitHub's Licensee detects it cleanly:
  - AGPL-3.0: `gh api licenses/agpl-3.0 --jq '.body' > LICENSE`
  - GPL-3.0: `gh api licenses/gpl-3.0 --jq '.body' > LICENSE`
  - CC BY-NC-SA 4.0: `curl -sL https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.txt > LICENSE`
- **Never put Creative Commons licenses on software.** Keep CC for non-code works only.
- **Avoid MIT, BSD, and Apache** for original personal projects unless an upstream ecosystem requires it (for example, YunoHost packaging conventions) or Kay explicitly asks otherwise.
- **Respect third-party copyrights:** Never silently relicense forks, continuations, or repositories with other copyright holders. Preserve upstream `LICENSE` files and any `THIRD_PARTY_NOTICES.md` or vendored license notices.
- **Ethical-source alternative:** Only use `ACSL v1.4` or `CNPLv7+` if Kay explicitly requests an explicit non-OSI anti-capitalist or anti-violence license on a standalone project.
- Keep `LICENSE`, the README license badge, the README `## License` section, and build/package manifests (`package.json`, `gradle.properties`, `Cargo.toml`, `pyproject.toml`) in sync.

## 2. Writing a Good README

Follow established open-source README standards (Standard Readme / Make a README / Write the Docs), scaled honestly to the size of the project. A 200-line C exercise should have a tight 30-line README, not padded corporate documentation.

### Structure
1. **Title (`# Project Name`)**: Plain project name. Do not turn the heading into a link to an old forge.
2. **One-line summary**: One concrete sentence stating what the project does and who or what it is for.
3. **Badges (`style=flat-square`)**: 3 to 5 relevant badges on consecutive lines:
   - Live app URL (green `#2EA44F`, only if verified HTTP 200) or package/mod registry (for example, Modrinth downloads).
   - GitHub release badge (`github/v/release/jukefr/<repo>`) **only if the repo actually has GitHub releases**.
   - GitHub Actions build badge **only if an active passing workflow exists**.
   - 1 to 2 core stack or platform badges with verified Simple Icons logos.
   - License badge linking to `https://github.com/jukefr/<repo>/blob/<default-branch>/LICENSE`.
   - **Mandatory Ko-fi badge (always last):**
     ```markdown
     [![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white)](https://ko-fi.com/cmoswipe)
     ```
4. **Screenshot or visual preview** (if the project has a UI and an image already exists in the repo).
5. **What it does / Features**: Concrete capabilities grounded in the actual code. Skip obvious filler.
6. **Requirements / Prerequisites**: Runtimes, compilers, system packages, or external services actually required.
7. **Installation & Quick start / Usage**: Copy-pasteable commands verified against the real `package.json`, `Makefile`, `Cargo.toml`, `flake.nix`, or source files. Never invent flags, endpoints, or scripts.
8. **Configuration / Project layout / Development & Tests**: Include only what helps a contributor or user run, configure, or navigate the repo.
9. **Support & License**:
   - Mention Ko-fi (`https://ko-fi.com/cmoswipe`) briefly if helpful (the badge already links it at the top).
   - `## License` with the SPDX identifier and a link to `[LICENSE](./LICENSE)` (plus note any bundled third-party licenses if applicable).

### Grounding & Hygiene
- Point clone commands, issue links, and file links to `https://github.com/jukefr/<repo>` (never stale `code.juke.fr`, `code.eutychia.org`, `codeberg.org/juke`, or dead `*.paas.juke.fr` URLs).
- Do not leak internal planning notes, scratch reminders, or unrelated project names into public READMEs.
- Preserve genuine project artifacts (screenshots, real config examples, real architecture notes, intentional author jokes/character).

## 3. Mandatory Humanizer Pass

Before finishing any new or rewritten README, GitHub description, or profile text, read and apply the `humanizer` skill (`/home/user/.agents/skills/humanizer/SKILL.md`).

Quick checklist to verify on the final text:
- **No `not X but Y` contrasts** or clipped negative tails ("No accounts. No bloat.").
- **No one-line dramatic closers** or staged run-ups ("Here's what you need to know", "Let's dive in").
- **No forced triads** (three-part parallel lists added for rhythm rather than meaning).
- **No em dashes (`—`), en dashes (`–`), spaced hyphens (` -- `), or curly quotes** in prose. Use commas, periods, colons, or parentheses instead, and straight quotes (`'`, `"`).
- **No stock AI words**: avoid `actually`, `additionally`, `align with`, `bolstered`, `crucial`, `deep dive`, `delve`, `enduring`, `enhance`, `garner`, `highlight`, `interplay`, `intricate`, `key` (adjective), `landscape`, `meticulous`, `pivotal`, `quietly`, `robust`, `showcase`, `tapestry`, `testament`, `underscore`, `valuable`, `vibrant`, `seamless`, `elevate`, `unlock`, `leverage`, `cutting-edge`.
- **No decorative formatting**: use sentence-case headings, skip decorative emojis in headings/bullets, skip horizontal rules between every section, and avoid turning every bullet list into `**Bold Label:** text` when plain prose or unbolded bullets read better.
- Match Kay's voice: plain, direct, concrete, and understated.

## 4. GitHub Repository Metadata

When creating or updating a GitHub repository:
- **Description**: One plain, concrete, humanized sentence describing what the repo does (no em dashes, no buzzwords, do not repeat the repo name unless needed).
- **Topics**: 4 to 12 accurate, lowercase hyphenated tags covering language, framework/platform, and domain.
- **Homepage**: Set only to a verified live URL (HTTP 200).
- **CI safety**: Check `.github/workflows/` before pushing docs-only commits. Add `[skip ci]` to the commit message if a push workflow builds or overwrites GitHub releases.

## 5. Verification Checklist

Before committing and pushing:
1. Confirm every `img.shields.io` badge URL returns HTTP 200 with a valid SVG title, no error text, and a rendered icon whenever `logo=` is set.
2. Confirm every command, path, env var, and script in the README exists in the codebase.
3. Confirm the LICENSE file, license badge (pointing to the real default branch), `## License` section, and manifest license fields all agree.
4. Run a final pass checking for em/en dashes, curly quotes, stale forge URLs, and AI tells.
