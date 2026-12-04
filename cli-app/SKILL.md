---
name: cli-app
description: Build, upgrade, and polish Linux CLI and fullscreen TUI apps in Rust (Ratatui and crossterm). Use when scaffolding terminal apps or adding setup wizards, config panels, WCAG theme contrast tests, Kitty keybindings, GitHub auto-updaters, live hot-reload, session bug recorders, static musl releases, or SHA-256 install.sh. Not for web or GUI apps.
license: GPL-3.0-or-later
compatibility: Targets Linux CLI and TUI applications in Rust (Cargo; optional Podman for local static musl builds).
---

# CLI and TUI App Engineering Standards

Reusable patterns proven on `paneo` and `itsy` for building polished, resilient Linux terminal applications (primarily Rust with `ratatui` + `crossterm`, adaptable to other compiled CLIs).

Pair with `readme-md` for READMEs, badges, and `docs/`, and `repo-standards` for licenses (`GPL-3.0-or-later`), GitHub metadata, and Conventional Commits.

## Bundled assets

Paths below are relative to this skill directory; read only when scaffolding that component:
- [assets/bug_report.yml](assets/bug_report.yml): Starter `.github/ISSUE_TEMPLATE/bug_report.yml` wired for `<app> record`.
- [assets/release-workflow.yml](assets/release-workflow.yml): Tag-triggered GitHub Actions workflow building static musl tarballs + `SHA256SUMS.txt`.
- [assets/install.sh](assets/install.sh): POSIX `sh` one-line installer with fail-closed SHA-256 verification and atomic binary swap.

## 1. XDG Paths and Zero Repo Pollution

Never create hidden dotfolders (like `.myapp/`) inside a user's project directory. Route all persistent state through a single `paths` module:

- Config: `~/.config/<app>/config.toml`
- Project-scoped state (DBs, sessions, snapshots, traces): `~/.config/<app>/projects/<hash-or-slug>/`
- Bug-report recordings: `~/.config/<app>/recordings/` (`0600` permissions)
- Versioned config schema with explicit migrations so old configs upgrade cleanly and unknown future versions fail loudly instead of silently clobbering fields.
- Always write config and state files atomically: write to `<target>.tmp.<pid>` in the same directory, set permissions, and `rename` over `<target>`.

## 2. Terminal Hygiene and Keyboard Input

Fullscreen TUIs break in subtle ways if terminal modes or background prints leak. Enforce these invariants from day one:

1. **RAII terminal guard**: Wrap raw mode, alternate screen, bracketed paste, mouse capture (`EnableMouseCapture` / `DisableMouseCapture`), and Kitty keyboard flags in a `Drop` guard (plus a panic hook) so crashes and `exec()` relaunches always leave the user's shell clean.
2. **Mouse wheel + non-yanking scroll**: Enable `EnableMouseCapture` whenever the TUI has a scrollable viewport (holding `Shift` + drag preserves native terminal text selection), compute word-wrapped visual line counts for `max_scroll` (matching `Paragraph::wrap`), and never reset `scroll = 0` on incoming streaming tokens while the user is scrolled up (`scroll < 0`). Also provide keyboard fallbacks (`PageUp`/`PageDown`, `Shift+Up`/`Down`, `Ctrl+Home`/`End`) and a subtle scroll indicator in the composer hairline.
3. **Global `fullscreen::is_active()` gate**: Set an `AtomicBool` while the alternate screen is owned. Guard every diagnostic print, logger, and HTTP retry log behind `!fullscreen::is_active()` so raw `println!` / `eprintln!` output never bleeds over the TUI.
4. **Kitty Keyboard Protocol for punctuation combos (`Ctrl+,`, etc.)**:
   - In legacy VT100 mode, terminals cannot encode `Ctrl+,` distinctly and emit a plain `,`.
   - When `TERM` is not `""`, `"dumb"`, `"linux"`, or `"vt100"`, push `PushKeyboardEnhancementFlags(KeyboardEnhancementFlags::DISAMBIGUATE_ESCAPE_CODES)` on startup and pop `PopKeyboardEnhancementFlags` inside the RAII guard.
   - Always provide universal fallbacks (`Alt+,`, `Alt+Shift+,`, `F2`) for legacy terminals, SSH, or multiplexers that do not forward CSI u sequences.
   - Handle `KeyEventKind::Press | KeyEventKind::Repeat` (skip `Release` so Kitty-enabled terminals never double-fire keys).
   - Account for non-US keyboard layouts (for example AZERTY where digits need Shift, or shifted `<` / `,` variants).

## 3. Calm Fullscreen TUI Layout and Theme Contrast

Keep the interface readable and calm, following modern terminal tools (Claude Code, Codex, paneo):

- **Borderless primary canvas**: Avoid heavy boxes around every pane. Use open breathing room, 1-line hairline horizontal dividers (`─`) around the composer/input area, and subtle accent bars (`▎`) only where visual grouping helps (user turns, diffs, active banners).
- **Progressive responsive footer**: Never drop critical live indicators (such as token/context usage, active mode, or `● REC`) on 80-column splits. Degrade left-side metadata in explicit width tiers (full path + git branch -> short branch -> model only -> truncated model) before sacrificing right-side live counters.
- **Stationary modals**: Center overlays predictably and avoid jumping their top edge as dynamic content (autocomplete suggestions, filter results) grows or shrinks.
- **Selected-row WCAG AA contrast (`>= 4.5:1`)**:
  - Highlighted rows in config panels, multi-select menus, and command palettes often fail contrast when an accent foreground sits on an accent background, especially in `adaptive` (native ANSI) themes.
  - Give every theme explicit selection tokens: `selected_bg`, `selected_fg`, `selected_accent`, and `selected_muted`.
  - Add a unit test computing relative luminance and asserting WCAG AA contrast (`>= 4.5:1`) for selected and normal rows across every built-in theme (including an explicit dark-terminal palette check for `adaptive`).
- **Default to `adaptive`**: Respect the user's native terminal palette out of the box, with curated named themes (`tokyo-night`, `catppuccin-mocha`, `dracula`, `gruvbox-dark`, `rose-pine`, `light`, `minimal`) selectable in Settings.

## 4. First-Launch Setup Wizard

When no config file exists yet (and on `<app> --init` anytime):

- Open an in-TUI centered Quick Setup modal instead of dumping raw terminal prompts (keep `--init --classic` or non-TTY fallback for headless/SSH setups).
- Auto-detect the local environment in the background (running local servers, ports, active capabilities, terminal environment) so the default choice works with a single `Enter`.
- Keep the flow to 2 to 4 essential choices (never a 10-step questionnaire), with instant preview where visual (theme, bar position), a clear Skip option, and atomic save to `~/.config/<app>/config.toml`.

## 5. Interactive Config Panel (`Ctrl+,`)

Every user-facing setting should be editable without hunting for TOML syntax:

- Trigger via `Ctrl+,` (plus `Alt+,`, `F2`, and `/config` or `/settings`).
- Support keyboard navigation (`Up`/`Down` or `j`/`k`), value cycling (`Left`/`Right`, `h`/`l`, `Space`), inline text editing (`Enter` for URLs, numbers, custom strings, masked secrets), save (`s`), reset (`r`), and cancel (`Esc`/`q`).
- **Live preview with rollback**: Preview visual settings (like theme or bar position) live as the user cycles them; revert to the original values if the user closes without saving.
- **Hot-apply on save**: Saving writes `config.toml` atomically and updates live runtime state immediately without requiring a restart.

## 6. Auto-Updater with Confirmation Popup and Compact Changelog

Give users safe, predictable upgrades without surprising silent restarts:

1. **Release discovery**:
   - Query `https://api.github.com/repos/<owner>/<repo>/releases` asynchronously on startup (non-blocking) and periodically (every 2 hours) on a background timer.
   - Compare SemVer properly (handling `v` prefix and prerelease ordering like `0.1.0-alpha.4 < 0.1.0-alpha.5 < 0.1.0`).
   - Skip draft releases. Prefer static `x86_64-unknown-linux-musl` tarballs over `gnu` when both exist.
2. **Subtle notification + modal confirmation**:
   - When a newer version is found, show a subtle status-bar pill (for example `↑ v0.2.2 · Ctrl+U`). Never hijack focus mid-typing.
   - Pressing `Ctrl+U` (when input is empty) or running `/update` opens a centered confirmation modal showing `current -> latest`, a compact changelog, and `[ Update now ]` / `[ Later ]` buttons (`Enter` / `y` installs, `Esc` / `n` dismisses).
   - **Prevent button clipping**: Parse the GitHub release body into at most 5 to 6 concise single-line bullets truncated to the inner modal width (`truncate_end`), and calculate modal height from wrapped visual line counts so the action buttons can never be pushed below the bottom border. Unit-test this on long markdown bodies and narrow terminals (`80x24`).
3. **Verified atomic install**:
   - Download the tarball and `SHA256SUMS.txt` into a temp directory.
   - Verify SHA-256 digest (fail closed on mismatch) and verify ELF magic bytes (`\x7fELF`) on the extracted binary.
   - Copy to `<exe_dir>/.<app>.new.<pid>`, `chmod 0755`, and atomically `rename` over the live executable path (avoids Linux `ETXTBSY` on a running binary).
   - Also expose `<app> --update` (CLI one-shot) and `/update install` (direct in-TUI install).

## 7. Live Hot-Reload on Upgrade

After an update lands on disk, upgrade the running session cleanly:

- **In-app `exec()` hot-reload (single-process TUI like `itsy`)**:
  - Once the atomic binary swap succeeds, persist current session state (conversation history, active tabs, working directory), cleanly restore the terminal (drop the RAII guard so raw mode, alternate screen, and Kitty flags are popped), and replace the current process image via `CommandExt::exec` pointing at the newly installed binary with `--resume` (or a handoff snapshot path).
- **Client/server live hot-reload (multiplexer/daemon like `paneo`)**:
  - Serialize layout, session focus, and open PTY file descriptors (clearing `FD_CLOEXEC` only on handed-off PTY fds, keeping it set on everything else), `exec` the new server binary with the handoff snapshot path, and reconnect clients without killing running shells.
- **On-disk binary watcher**:
  - Record `(dev, ino, mtime)` of `std::env::current_exe()` at startup.
  - Poll every few seconds on the event loop; when the binary on disk changes (for example, the user ran `install.sh` or `cargo install` in another terminal), surface a reload prompt or trigger live hot-reload automatically.

## 8. Session Bug-Report Recorder and GitHub Issue Templates

Make bug reports immediately actionable instead of guessing from partial screenshots:

- **CLI subcommands**:
  - `<app> record [--output <path>] [--note <text>] [--no-content]`: launch the TUI with recording active and save a timestamped JSON report on exit to `~/.config/<app>/recordings/<app>-report-<ts>.json` (`0600`).
  - `<app> record list`: list saved recordings newest-first (`sort_by_key(|a| Reverse(mtime))`).
  - `<app> record inspect <file>`: print a concise human-readable summary + event timeline safe to paste into a GitHub issue.
- **In-TUI control**:
  - `/record [start|stop|note <text>|status|list]` slash command to toggle recording live or drop timestamped markers while reproducing a bug.
  - Render a bold red `● REC` badge in the footer whenever recording is active.
- **Report payload**:
  - Metadata: format version, app version, OS/arch, terminal env (`TERM`, `TERM_PROGRAM`, `COLORTERM`, `WAYLAND_DISPLAY`, `XDG_CURRENT_DESKTOP`, `TMUX`), duration, note.
  - Redacted config snapshot (strip API keys, URL credentials, bearer tokens via a central secret redactor).
  - Timestamped events (`t_ms`): `SessionStart`, `Resize`, `Key`, `Paste`, `Action`, domain events (for example `LlmTurn`, `ToolCall`, `PaneEvent`), `FrameSnapshot` (deduplicated/on-change plain-text buffer dump), and `Note`.
  - Respect `--no-content`: omit frame text, pasted text, and payload previews while keeping keys, dimensions, timings, and metadata.
- **GitHub Issue Templates**:
  - Add `.github/ISSUE_TEMPLATE/bug_report.yml`, `feature_request.yml`, and `config.yml` instructing reporters to capture a recording with `<app> record` and attach the JSON file or `inspect` summary. See [assets/bug_report.yml](assets/bug_report.yml).

## 9. Shell Completions (Optional)

For CLIs with rich subcommands or dynamic targets (sessions, profiles, models), wire `clap_complete` and expose:

```bash
<app> completions bash --install   # also zsh and fish
```

Write completions to the standard user paths (`~/.local/share/bash-completion/completions/`, `~/.zfunc/`, `~/.config/fish/completions/`) without requiring root.

## 10. Automated GitHub Releases and `install.sh`

Ship portable static Linux binaries so users on any distro install in one command without a Rust toolchain:

1. **Static Linux musl build (local via Podman)**:
   ```bash
   podman run --rm \
     -v "$PWD:/src:Z" -w /src \
     -v "$HOME/.cargo/registry:/usr/local/cargo/registry:Z" \
     docker.io/library/rust:alpine \
     sh -c 'apk add --no-cache musl-dev gcc && RUSTFLAGS="-C target-feature=+crt-static" cargo build --release --target x86_64-unknown-linux-musl'
   ```
2. **Release artifacts**:
   - Archive naming: `<app>-v<version>-<target>.tar.gz` containing `<app>` (chmod `0755`).
   - Checksum file: `SHA256SUMS.txt` generated with `sha256sum <tarball> > SHA256SUMS.txt`.
3. **Automated GitHub Actions workflow**:
   - Trigger on `v*` tag push (never on every commit to `main`), run tests + clippy, build static musl binaries inside `rust:alpine` via `docker run` on `ubuntu-latest` (so `actions/checkout@v4` runs natively with full `git`), verify static ELF linking via `readelf` (no `PT_INTERP` or `DT_NEEDED`), generate `SHA256SUMS.txt`, and publish via `gh release create --repo` (automatically marking prerelease tags containing `-` with `--prerelease`).
   - Ready-to-adapt template: [assets/release-workflow.yml](assets/release-workflow.yml).
4. **Installer script (`install.sh`)**:
   - Portable POSIX `sh` (`#!/usr/bin/env sh`, `set -eu`), requiring only `curl`, `tar`, `awk`, and `sha256sum` (or `shasum`).
   - Detects OS/arch, prefers `musl` with `gnu` fallback, checks `/releases/latest` before falling back to `/releases` (for pre-1.0 repos), fails closed on `SHA256SUMS.txt` download or digest verification, extracts in `mktemp -d` with `trap` cleanup, installs to `~/.local/bin/<app>` (overridable via `APP_INSTALL_DIR` / `<APP>_INSTALL_DIR`) via atomic `mv -f`, prints installed `--version`, and warns if `INSTALL_DIR` is not on `PATH`.
   - Ready-to-adapt template: [assets/install.sh](assets/install.sh).

## 11. Verification Checklist

Before tagging a release:

- [ ] `cargo test --workspace` and `cargo clippy --workspace --all-targets -- -D warnings` pass cleanly.
- [ ] Contrast unit test passes WCAG AA (`>= 4.5:1`) for all themes, including `adaptive`.
- [ ] Update modal layout test passes on `80x24` with long markdown release notes (buttons remain visible).
- [ ] `Ctrl+,` (plus `Alt+,` and `F2`), clean terminal restoration on exit/Ctrl+C, and zero stderr bleed-through in fullscreen mode are verified.
- [ ] `<app> record --help`, `<app> record list`, and `<app> record inspect` pass on a real recording (confirming secrets are redacted and file permissions are `0600`).
- [ ] Packaged static binary passes `readelf` checks (ELF executable with no `PT_INTERP` or `DT_NEEDED`), `--version` matches tag, and `sha256sum -c SHA256SUMS.txt` passes.
- [ ] After publishing the GitHub Release, wait ~10 seconds for GitHub API cache propagation, then test `<app> --update` (or `sh ./install.sh`) end-to-end against the live release.
