---
name: repo-standards
description: >-
  Standards for writing humanized, high-quality GitHub READMEs, badges,
  Conventional Commits git messages, repo metadata (descriptions and topics),
  and choosing/applying Kay's preferred copyleft licenses (AGPL-3.0, GPL-3.0,
  CC BY-NC-SA 4.0). Use whenever creating a new repository, committing changes
  or writing git commit messages, writing or improving a README, adding badges,
  setting GitHub descriptions or topics, or choosing/updating a project's
  LICENSE file.
---

# Repository, Commit, README, and Licensing Standards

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
4. **Visual preview (when possible)**: One focused visual right below the badges showing at a glance what the project does (an image, animated GIF, or short video, whichever fits best; see `Visual preview` below).
5. **What it does / Features**: Concrete capabilities grounded in the actual code. Skip obvious filler.
6. **Requirements / Prerequisites**: Runtimes, compilers, system packages, or external services actually required.
7. **Installation & Quick start / Usage**: Copy-pasteable commands verified against the real `package.json`, `Makefile`, `Cargo.toml`, `flake.nix`, or source files. Never invent flags, endpoints, or scripts.
8. **Configuration / Project layout / Development & Tests**: Include only what helps a contributor or user run, configure, or navigate the repo.
9. **Support & License**:
   - Mention Ko-fi (`https://ko-fi.com/cmoswipe`) briefly if helpful (the badge already links it at the top).
   - `## License` with the SPDX identifier and a link to `[LICENSE](./LICENSE)` (plus note any bundled third-party licenses if applicable).

### Visual preview
When a visual makes the project easier to grasp at a glance, include one directly below the badges with descriptive alt text (for example, `![K-OS Dracula desktop preview with animated About emblem](assets/k-os-preview.gif)`). If the repo does not already have one, capture or generate one when practical. Skip it for tiny single-file exercises or text-only repos where a graphic would be filler.

- **Choose the format that fits the project:**
  - **Static image (PNG or SVG)**: Good for themes, static UI layouts, rendered output, or clean diagrams (Mermaid diagrams also work well for simple architecture or data flows).
  - **Animated GIF**: Good when motion explains the project, such as terminal sessions, interactive tools, animations, or a combined preview (like `jukefr/k-os`'s `assets/k-os-preview.gif`, which pairs the desktop theme with its animated About emblem). Keep dimensions crisp (around 900 to 1200 px wide) and file size small by optimizing frame diffs and palettes (for example, ImageMagick `-layers OptimizeTransparency` or `gifsicle`).
  - **Short video (MP4 or WebM)**: Good for gameplay, audio, smooth 60 fps demos, or longer flows where a GIF would look muddy or grow too large. GitHub Markdown does not play committed relative `.mp4` or `.webm` files inline, so use a GitHub user-attachment video URL (or link from a thumbnail image in `assets/`) and avoid committing bulky video files to git.
- **Keep it grounded in the real project**: Build previews from real screenshots, terminal output, assets, colors, or config values from the codebase. Prefer one unified hero visual showing the main surfaces together over several scattered screenshots.
- **Keep assets tidy**: Store committed images and GIFs in `assets/` (or the repo's existing media directory) and reference them with relative paths so they render on GitHub and in forks. If generated by a script (for example, SVG/PNG compositing with `rsvg-convert` and `magick`, or a terminal recorder), keep generation reproducible and clean up temporary files.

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

## 5. Git Commit Messages

Use [Conventional Commits](https://www.conventionalcommits.org/) for all git commits:

```text
<type>(<optional scope>): <description>
```

### Standard types
- `feat`: new user-facing feature or capability
- `fix`: bug fix
- `docs`: documentation-only changes (README, guides, comments)
- `chore`: maintenance, repo housekeeping, or tooling changes that do not affect runtime behavior
- `refactor`: code restructuring with no behavior change
- `style`: formatting, whitespace, or lint fixes with no logic change
- `test`: adding or updating tests
- `perf`: performance improvement
- `build`: build system, packaging, or dependency changes
- `ci`: CI/CD workflow changes
- `revert`: reverting a previous commit

### Commit message rules
- **Imperative, lowercase subject**: Write the description in imperative present tense with a lowercase first letter and no trailing period (for example, `feat(auth): add session refresh`, `fix: handle empty config file`, `docs: update install steps`).
- **Keep subjects short**: Aim for 50 characters or fewer and stay under 72 characters.
- **Scopes**: Use a short lowercase scope only when it clarifies which component changed, and match existing scopes from `git log` when the repo already uses them (for example, `feat(repo-standards): ...`).
- **Breaking changes**: Add `!` before the colon (for example, `feat!: drop Node 18 support`) and/or include a `BREAKING CHANGE: <summary>` footer explaining what broke and how to migrate.
- **Optional body**: Leave one blank line after the subject when extra context helps explain why the change was made. Keep body text plain and free of AI tells.
- **Atomic commits**: Put unrelated changes in separate commits so each commit has one clear purpose.
- **CI safety**: Check `.github/workflows/` before pushing docs-only commits, and append `[skip ci]` to the commit message if a push workflow builds or overwrites GitHub releases.

## 6. Verification Checklist

Before committing and pushing:
1. Confirm every `img.shields.io` badge URL returns HTTP 200 with a valid SVG title, no error text, and a rendered icon whenever `logo=` is set.
2. Confirm every command, path, env var, and script in the README exists in the codebase.
3. If the README includes a visual preview, inspect the rendered image, GIF, or video to verify that it loads cleanly, matches the current code/assets, has readable contrast and layout (no clipping or flicker), and stays lightweight.
4. Confirm the LICENSE file, license badge (pointing to the real default branch), `## License` section, and manifest license fields all agree.
5. Confirm commit messages follow Conventional Commits (`<type>(<optional scope>): <description>`), use imperative lowercase subjects, and include `[skip ci]` when needed for docs-only commits.
6. Run a final pass checking for em/en dashes, curly quotes, stale forge URLs, and AI tells.
