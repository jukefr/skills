# Badges and Visual Previews

Consistent `flat-square` badges and grounded hero visuals give every repository under `jukefr` an immediately recognizable top block without visual clutter.

## Contents
- [1. Badge Row Order and Rules](#1-badge-row-order-and-rules)
- [2. Visual Previews](#2-visual-previews)

## 1. Badge Row Order and Rules

Place **3 to 5 badges** on consecutive lines directly below the one-line summary (no blank lines between them so GitHub wraps them into one single row):

```markdown
[![Release](https://img.shields.io/github/v/release/jukefr/<repo>?style=flat-square&color=2EA44F)](https://github.com/jukefr/<repo>/releases)
[![Rust](https://img.shields.io/badge/Rust-2024-DEA584?style=flat-square&logo=rust&logoColor=white)](https://www.rust-lang.org/)
[![Platform](https://img.shields.io/badge/Platform-Linux-FCC624?style=flat-square&logo=linux&logoColor=black)](https://kernel.org/)
[![License](https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square)](https://github.com/jukefr/<repo>/blob/main/LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white)](https://ko-fi.com/cmoswipe)
```

### Slot order
1. **Status, Live URL, Release, CI, or Registry** (0 to 2 badges, only when verified):
   - Live app URL (green `#2EA44F`, only if live HTTP 200):
     ```markdown
     [![Live](https://img.shields.io/badge/Live-app.example.com-2EA44F?style=flat-square)](https://app.example.com)
     ```
   - GitHub Release (only if the repository actually has published GitHub releases):
     ```markdown
     [![Release](https://img.shields.io/github/v/release/jukefr/<repo>?style=flat-square&color=2EA44F)](https://github.com/jukefr/<repo>/releases)
     ```
   - Pre-release / Alpha status (use instead of Release while before first stable release):
     ```markdown
     [![Status](https://img.shields.io/badge/Status-Alpha-F59E0B?style=flat-square)](https://github.com/jukefr/<repo>/releases)
     ```
   - GitHub Actions CI (only if an active, passing workflow exists):
     ```markdown
     [![CI](https://img.shields.io/github/actions/workflow/status/jukefr/<repo>/ci.yml?style=flat-square&label=CI)](https://github.com/jukefr/<repo>/actions/workflows/ci.yml)
     ```
   - Package or mod registry (only if published, for example crates.io, npm, PyPI, Modrinth):
     ```markdown
     [![Modrinth](https://img.shields.io/modrinth/dt/<slug>?style=flat-square&logo=modrinth&logoColor=white&color=00AF5C)](https://modrinth.com/mod/<slug>)
     ```
2. **Core stack and platform** (1 to 2 badges max):
   Use verified Simple Icons `logo=` slugs and pick `logoColor=white` on dark colors or `logoColor=black` on bright colors (such as yellow `#FCC624` or `#F7DF1E`).
3. **License badge** (always link to the real default branch `LICENSE` file):
   - GPL-3.0:
     ```markdown
     [![License](https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square)](https://github.com/jukefr/<repo>/blob/main/LICENSE)
     ```
   - AGPL-3.0:
     ```markdown
     [![License](https://img.shields.io/badge/License-AGPL--3.0-blue?style=flat-square)](https://github.com/jukefr/<repo>/blob/main/LICENSE)
     ```
   - CC BY-NC-SA 4.0 (non-code creative works only):
     ```markdown
     [![License](https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0-blue?style=flat-square)](https://github.com/jukefr/<repo>/blob/main/LICENSE)
     ```
   - Upstream / fork licenses (never silently relicense third-party code): substitute `MIT`, `Apache--2.0`, or `BSD--3--Clause` to match `LICENSE`.
4. **Mandatory Ko-fi badge (always last)**:
   ```markdown
   [![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white)](https://ko-fi.com/cmoswipe)
   ```

### Common stack badge recipes

| Stack / Platform | Markdown |
| --- | --- |
| Rust (2024) | `[![Rust](https://img.shields.io/badge/Rust-2024-DEA584?style=flat-square&logo=rust&logoColor=white)](https://www.rust-lang.org/)` |
| Platform: Linux | `[![Platform](https://img.shields.io/badge/Platform-Linux-FCC624?style=flat-square&logo=linux&logoColor=black)](https://kernel.org/)` |
| Arch Linux / Omarchy | `[![Arch Linux](https://img.shields.io/badge/Arch%20Linux-Omarchy-1793D1?style=flat-square&logo=archlinux&logoColor=white)](https://archlinux.org/)` |
| TypeScript | `![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)` |
| Next.js | `![Next.js](https://img.shields.io/badge/Next.js-000000?style=flat-square&logo=nextdotjs&logoColor=white)` |
| Python | `![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)` |
| FastAPI | `![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)` |
| NestJS | `![NestJS](https://img.shields.io/badge/NestJS-E0234E?style=flat-square&logo=nestjs&logoColor=white)` |
| Prisma | `![Prisma](https://img.shields.io/badge/Prisma-2D3748?style=flat-square&logo=prisma&logoColor=white)` |
| Go | `![Go](https://img.shields.io/badge/Go-00ADD8?style=flat-square&logo=go&logoColor=white)` |
| Bash / Shell | `![Bash](https://img.shields.io/badge/Bash-4EAA25?style=flat-square&logo=gnubash&logoColor=white)` |
| NixOS / Nix | `![Nix](https://img.shields.io/badge/Nix-5277C3?style=flat-square&logo=nixos&logoColor=white)` |
| Markdown | `![Markdown](https://img.shields.io/badge/Markdown-000000?style=flat-square&logo=markdown&logoColor=white)` |

### Badges to skip
- **GitHub stars, forks, watchers, issues, repo size**: GitHub already displays these in the sidebar, and low numbers add noise instead of signal.
- **Perpetually failing or unmaintained CI/coverage badges**: A red badge tells visitors the project is broken. Fix the workflow or remove the badge.
- **Decorative or multi-row badge walls**: More than 5 badges wrap onto multiple lines and look like automated filler.
- **Unverified Simple Icons slugs**: Shields silently drops invalid `logo=` names and renders a plain badge without an icon. Always test with `audit_readme.py --check-badges` (or `curl`).

### Escaping rules for Shields static URLs
Inside `https://img.shields.io/badge/<LABEL>-<MESSAGE>-<COLOR>`:
- Hyphen `-` becomes `--` (for example `GPL--3.0`, `Ko--fi`)
- Underscore `_` becomes `__` (or space)
- Space becomes `%20` (for example `Arch%20Linux`)

## 2. Visual Previews

When a visual explains the project faster than prose, put one unified hero preview directly below the badges (and optional status callout) using descriptive alt text:

```markdown
![itsy fullscreen TUI preview showing chat with diffs, inline slash palette, settings panel, and quick setup](./assets/itsy-preview.gif)
```

Skip visual previews on tiny scripts, single-file utilities, libraries without UI output, or text-only repos where a graphic would just pad the page.

### Pick the right format
- **Static PNG or SVG**: Best for themes, static UI layouts, rendered output, or clean visual comparisons. Keep PNGs crisp (900 to 1400 px wide) and compressed (`optipng` or `pngquant`).
- **Mermaid diagram**: Best for simple data flows, state machines, or system topologies where text stays sharper and easier to maintain than a raster image.
- **Animated GIF**: Best when motion explains the tool (TUI flows, pane dragging, interactive command palettes, animated branding). Target **900 to 1200 px wide**, clean frame timing, and a light file size (aim under ~3 to 5 MB; optimize with `gifsicle -O3 --lossy=60` or ImageMagick `-layers OptimizeTransparency`).
- **Short video (MP4 or WebM)**: Best for gameplay, audio, smooth 60 fps demos, or longer walkthroughs. GitHub Markdown does not play committed relative `.mp4`/`.webm` files inline, so upload via a GitHub user-attachment URL (or link from a thumbnail image in `assets/`) instead of committing large video blobs to git.

### Preview quality checklist
- **Grounded in real output**: Capture from real terminal runs (`vhs`, `asciinema` + `agg`, or real window screenshots) or real codebase assets, never fake mockups with invented features.
- **One unified hero over many screenshots**: Combine key states into one clean GIF or composite rather than scattering five screenshots down the README.
- **Stored tidily in `assets/`**: Reference with relative paths (`./assets/<name>.gif` or `assets/<name>.png`) so images render cleanly on GitHub, in forks, and offline.
- **Reproducible and clean**: If a script builds the preview, keep the generator clean and delete temporary frames before committing.
- **Inspect the final file**: Verify contrast, text legibility on both GitHub light and dark themes, no clipping, and no rapid flashing or flicker.
