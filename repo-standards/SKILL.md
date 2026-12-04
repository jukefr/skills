---
name: repo-standards
description: Apply Kay's repository standards for copyleft licenses (AGPL-3.0, GPL-3.0, CC BY-NC-SA 4.0), GitHub metadata (descriptions, topics, homepage), and Conventional Commits messages. Use when creating a repo, choosing or updating LICENSE, setting GitHub metadata, or writing git commits. Not for READMEs or AGENTS.md (use readme-md or agents-md).
license: GPL-3.0-or-later
---

# Repository, Licensing, Metadata, and Commit Standards

Follow these standards for all of Kay's (`jukefr`) repositories.

For `README.md` structure, `flat-square` badges, visual previews, `docs/` offloading, and README humanization, use the `readme-md` skill. For coding-agent instructions (`AGENTS.md` and `.agents/skills/`), use the `agents-md` skill.

## 1. Licensing Policy

Apply the right license based on project type and copyright ownership:

| Project type | License | SPDX |
| --- | --- | --- |
| Web apps, backend services, APIs, bots, hosted tools | GNU AGPL v3.0 or later | `AGPL-3.0-or-later` |
| Desktop/mobile apps, CLIs, libraries, game/VR mods, scripts, configs/dotfiles, C/Rust/Python code | GNU GPL v3.0 or later | `GPL-3.0-or-later` |
| Non-code creative works (writing, documentation, prose templates, art, assets) | CC BY-NC-SA 4.0 | `CC-BY-NC-SA-4.0` |

### Rules for applying licenses
- Fetch the exact canonical text so GitHub's Licensee detects it cleanly (`gh` preferred; fall back to the official GNU URLs if `gh` is unavailable):
  - AGPL-3.0: `gh api licenses/agpl-3.0 --jq '.body' > LICENSE` (or `curl -fsSL https://www.gnu.org/licenses/agpl-3.0.txt > LICENSE`)
  - GPL-3.0: `gh api licenses/gpl-3.0 --jq '.body' > LICENSE` (or `curl -fsSL https://www.gnu.org/licenses/gpl-3.0.txt > LICENSE`)
  - CC BY-NC-SA 4.0: `curl -fsSL https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.txt > LICENSE`
- **Never put Creative Commons licenses on software.** Keep CC for non-code works only.
- **Avoid MIT, BSD, and Apache** for original personal projects unless an upstream ecosystem requires it (for example, YunoHost packaging conventions) or Kay explicitly asks otherwise.
- **Respect third-party copyrights:** Never silently relicense forks, continuations, or repositories with other copyright holders. Preserve upstream `LICENSE` files and any `THIRD_PARTY_NOTICES.md` or vendored license notices.
- **Ethical-source alternative:** Only use `ACSL v1.4` or `CNPLv7+` if Kay explicitly requests an explicit non-OSI anti-capitalist or anti-violence license on a standalone project.
- Keep `LICENSE`, build/package manifests (`package.json`, `gradle.properties`, `Cargo.toml`, `pyproject.toml`), and the README license badge and `## License` section (see `readme-md`) in sync.

## 2. GitHub Repository Metadata

When creating or updating a GitHub repository:
- **Description**: One plain, concrete sentence describing what the repo does (apply the installed `humanizer` skill, for example `~/.agents/skills/humanizer/SKILL.md` if available: no em/en dashes, no curly quotes, no buzzwords, and do not repeat the repo name unless needed).
- **Topics**: 4 to 12 accurate, lowercase hyphenated tags covering language, framework/platform, and domain.
- **Homepage**: Set only to a verified live URL (HTTP 200). Never point to stale `code.juke.fr`, `code.eutychia.org`, `codeberg.org/juke`, or dead `*.paas.juke.fr` URLs.

## 3. Git Commit Messages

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

## 4. Verification Checklist

Before committing and pushing:
- [ ] Confirm the `LICENSE` file, package manifest license fields, and (if a README exists) the README license badge and `## License` section all agree.
- [ ] Confirm GitHub description, topics, and homepage are accurate, live (HTTP 200 for homepage), and free of em/en dashes, curly quotes, stale forge URLs, and AI tells.
- [ ] Confirm commit messages follow Conventional Commits (`<type>(<optional scope>): <description>`), use imperative lowercase subjects, and include `[skip ci]` when needed for docs-only commits.
- [ ] If `README.md` or `docs/` changed, run the `readme-md` verification gate.
