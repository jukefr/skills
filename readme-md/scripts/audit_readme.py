#!/usr/bin/env python3
"""Audit README.md and docs/ for lean structure, flat-square badges, link hygiene, and prose tells.

Zero-dependency Python 3 script used by the `readme-md` skill.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path

STALE_URL_RE = re.compile(
    r"https?://(?:code\.juke\.fr|code\.eutychia\.org|codeberg\.org/juke|[A-Za-z0-9.-]+\.paas\.juke\.fr)\b",
    re.IGNORECASE,
)

PERSONAL_PATH_RE = re.compile(r"(?:^|[\s(`'\"])(/(?:Users|home)/[A-Za-z0-9._-]+/[^\s`'\" )]+)")

SECRET_PATTERNS = [
    ("GitHub personal access token", re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("AWS access key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Stripe live secret key", re.compile(r"\bsk_live_[A-Za-z0-9]{16,}\b")),
    ("OpenAI-style API key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
]

# Unambiguous AI filler words and chatbot/staging phrases for README prose.
# Avoid literal technical verbs like "unlock" (LUKS/locks) or "elevate" (sudo/privileges)
# unless used in marketing phrases.
AI_WORD_RE = re.compile(
    r"\b("
    r"delve|delving|tapestry|testament|vibrant|seamless|seamlessly|"
    r"cutting-edge|pivotal|meticulous|meticulously|bolstered|garner|interplay|"
    r"underscores|underscoring|showcasing|breathtaking|nestled|groundbreaking|"
    r"leverage|leveraging|deep dive"
    r")\b",
    re.IGNORECASE,
)

AI_PHRASE_RE = re.compile(
    r"\b("
    r"let['’]s dive in|here['’]s what you need to know|without further ado|"
    r"i hope this helps|the future looks bright|exciting times ahead|"
    r"stands as a testament|plays a (?:key|pivotal|crucial) role|"
    r"that is the real win|read that again|let that sink in|"
    r"elevat(?:e|es|ing)\s+your\b|unlock(?:s|ing)?\s+(?:the\s+)?(?:power|potential|full|new)\b"
    r")\b",
    re.IGNORECASE,
)

# Common decorative emojis used in headings/lists.
DECORATIVE_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F6FF"
    "\U0001F900-\U0001FAFF"
    "\U00002600-\U000027BF"
    "]"
)

BADGE_LINKED_RE = re.compile(
    r"\[!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)"
)
IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
MD_LINK_RE = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")

VANITY_BADGE_PATHS = (
    "/github/stars/",
    "/github/forks/",
    "/github/watchers/",
    "/github/repo-size/",
    "/github/code-size/",
    "/github/contributors/",
    "/github/commit-activity/",
)

DOCS_CANDIDATE_HEADINGS = (
    "architecture",
    "environment variables",
    "env vars",
    "configuration reference",
    "full configuration",
    "cli flags",
    "cli reference",
    "keybindings",
    "keyboard shortcuts",
    "slash commands",
    "benchmarks",
    "troubleshooting",
    "pre-push",
    "linting & pre-push",
    "staging",
    "project structure",
    "directory structure",
    "api reference",
)

SHIELDS_ERROR_TOKENS = (
    "invalid",
    "not found",
    "repo not found",
    "inaccessible",
    "no releases",
    "branch not found",
    "workflow not found",
    "package not found",
    "unparseable",
    "rate limit",
)

VIDEO_EXTS = {".mp4", ".webm", ".mov", ".mkv"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".avif"}
HEAVY_MEDIA_BYTES = 8 * 1024 * 1024  # 8 MiB
KOFI_URL = "https://ko-fi.com/cmoswipe"


@dataclass
class Finding:
    severity: str  # ERROR, WARN, INFO
    code: str
    file: str
    message: str
    line: int | None = None


@dataclass
class BadgeInfo:
    line: int
    alt: str
    img_url: str
    link_url: str | None
    is_shields: bool
    has_flat_square: bool
    is_kofi: bool
    is_license: bool


@dataclass
class ReadmeSummary:
    path: str
    lines: int
    words: int
    bytes: int
    badges: int
    docs_files: int
    orphan_docs: int


def rel_posix(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def run_git(args: list[str], cwd: Path) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def detect_default_branch(root: Path) -> str | None:
    ref = run_git(["symbolic-ref", "--short", "refs/remotes/origin/HEAD"], root)
    if ref and "/" in ref:
        return ref.split("/", 1)[1]
    branch = run_git(["symbolic-ref", "--short", "HEAD"], root)
    return branch or None


def _match_fence_open(line: str) -> tuple[str, int, str] | None:
    """Match CommonMark opening fence (<=3 leading spaces; backtick info strings cannot contain backticks)."""
    m = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
    if not m:
        return None
    marker, info = m.group(1), m.group(2)
    if marker[0] == "`" and "`" in info:
        return None
    lang_m = re.match(r"^\s*([A-Za-z0-9_+-]*)", info)
    lang = lang_m.group(1).lower() if lang_m else ""
    return marker[0], len(marker), lang


def _match_fence_close(line: str, fence_char: str, fence_len: int) -> bool:
    return bool(re.match(rf"^ {{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$", line))


def split_code_fences(lines: list[str]) -> list[tuple[int, str, bool, str]]:
    """Return (1-based line_no, text, in_fence, fence_lang) for each line."""
    result: list[tuple[int, str, bool, str]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    fence_lang = ""
    for idx, line in enumerate(lines, start=1):
        if not in_fence:
            opened = _match_fence_open(line)
            if opened is not None:
                in_fence = True
                fence_char, fence_len, fence_lang = opened
                result.append((idx, line, True, fence_lang))
                continue
            result.append((idx, line, False, ""))
        else:
            result.append((idx, line, True, fence_lang))
            if _match_fence_close(line, fence_char, fence_len):
                in_fence = False
                fence_char = ""
                fence_len = 0
                fence_lang = ""
    return result


def github_heading_slug(text: str) -> str:
    """Approximate GitHub Markdown heading anchor slug."""
    parts = re.split(r"(`[^`]*`)", text)
    cleaned_parts: list[str] = []
    for part in parts:
        if part.startswith("`") and part.endswith("`"):
            cleaned_parts.append(part[1:-1])
        else:
            part = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", part)
            part = re.sub(r"<[^>]+>", "", part)
            cleaned_parts.append(part)
    cleaned = "".join(cleaned_parts).strip().lower()
    out = []
    for ch in cleaned:
        if ch.isalnum() or ch in (" ", "-", "_"):
            out.append("-" if ch == " " else ch)
    slug = "".join(out)
    return slug


def collect_heading_slugs(lines: list[str]) -> set[str]:
    slugs: set[str] = set()
    counts: dict[str, int] = {}
    for _, line, in_fence, _ in split_code_fences(lines):
        if in_fence:
            continue
        m = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if not m:
            continue
        base = github_heading_slug(m.group(1))
        if not base:
            continue
        n = counts.get(base, 0)
        counts[base] = n + 1
        slugs.add(base if n == 0 else f"{base}-{n}")
    return slugs


def strip_markdown_code_and_urls(line: str) -> str:
    """Remove inline code spans and markdown link/image URLs before prose checks."""
    text = INLINE_CODE_RE.sub(" ", line)
    # Replace linked images [![alt](img)](url) -> alt
    text = BADGE_LINKED_RE.sub(lambda m: m.group(1), text)
    # Replace images ![alt](url) -> alt
    text = IMAGE_RE.sub(lambda m: m.group(1), text)
    # Replace links [label](url) -> label
    text = MD_LINK_RE.sub(lambda m: m.group(1), text)
    # Strip raw URLs
    text = re.sub(r"https?://\S+", " ", text)
    return text


def detect_license_id(root: Path) -> tuple[Path | None, str | None]:
    """Detect canonical license ID from root LICENSE file."""
    for name in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"):
        cand = root / name
        if cand.is_file():
            try:
                text = cand.read_text(encoding="utf-8", errors="replace")[:4000]
            except OSError:
                return cand, None
            lower = text.lower()
            if "gnu affero general public license" in lower:
                return cand, "AGPL-3.0"
            if "gnu general public license" in lower and "version 3" in lower:
                return cand, "GPL-3.0"
            if "gnu general public license" in lower and "version 2" in lower:
                return cand, "GPL-2.0"
            if "attribution-noncommercial-sharealike 4.0" in lower:
                return cand, "CC-BY-NC-SA-4.0"
            if "mit license" in lower or "permission is hereby granted, free of charge" in lower:
                return cand, "MIT"
            if "apache license" in lower and "version 2.0" in lower:
                return cand, "Apache-2.0"
            return cand, None
    return None, None


def extract_license_from_badge(img_url: str) -> str | None:
    decoded = urllib.parse.unquote(img_url).lower()
    if "agpl" in decoded:
        return "AGPL-3.0"
    if "gpl--3" in decoded or "gpl-3" in decoded or "gplv3" in decoded:
        return "GPL-3.0"
    if "gpl--2" in decoded or "gpl-2" in decoded or "gplv2" in decoded:
        return "GPL-2.0"
    if "by--nc--sa" in decoded or "by-nc-sa" in decoded:
        return "CC-BY-NC-SA-4.0"
    if re.search(r"(?:license|badge)[/-]mit\b", decoded):
        return "MIT"
    if "apache" in decoded:
        return "Apache-2.0"
    return None


def find_readme(root: Path) -> Path | None:
    exact = root / "README.md"
    if exact.is_file():
        return exact
    try:
        for entry in sorted(root.iterdir()):
            if entry.is_file() and entry.name.lower() == "readme.md":
                return entry
    except OSError:
        return None
    return None


def find_docs_files(root: Path) -> list[Path]:
    docs_dir = root / "docs"
    if not docs_dir.is_dir():
        return []
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(docs_dir, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for fname in sorted(filenames):
            if fname.lower().endswith(".md"):
                files.append(Path(dirpath) / fname)
    return files


def extract_hero_badges(parsed: list[tuple[int, str, bool, str]]) -> tuple[list[BadgeInfo], int | None]:
    """Extract badge images before the first H2 heading. Returns (badges, first_h2_line)."""
    badges: list[BadgeInfo] = []
    first_h2_line: int | None = None

    for ln_no, line, in_fence, _ in parsed:
        if in_fence:
            continue
        if re.match(r"^##\s+", line):
            first_h2_line = ln_no
            break

        # Find linked badges first, mask their spans, then find unlinked badge images.
        occupied: list[tuple[int, int]] = []
        for m in BADGE_LINKED_RE.finditer(line):
            alt, img_url, link_url = m.group(1), m.group(2), m.group(3)
            if is_badge_url(img_url):
                occupied.append(m.span())
                badges.append(make_badge_info(ln_no, alt, img_url, link_url))

        for m in IMAGE_RE.finditer(line):
            if any(start <= m.start() < end for start, end in occupied):
                continue
            alt, img_url = m.group(1), m.group(2)
            if is_badge_url(img_url):
                badges.append(make_badge_info(ln_no, alt, img_url, None))

    return badges, first_h2_line


def is_badge_url(url: str) -> bool:
    lower = url.lower()
    if "img.shields.io/" in lower or "badgen.net/" in lower:
        return True
    if "/actions/workflows/" in lower and lower.endswith("badge.svg"):
        return True
    return False


def make_badge_info(line: int, alt: str, img_url: str, link_url: str | None) -> BadgeInfo:
    parsed = urllib.parse.urlparse(img_url)
    qs = urllib.parse.parse_qs(parsed.query)
    is_shields = "img.shields.io" in parsed.netloc.lower()
    styles = [s.lower() for s in qs.get("style", [])]
    has_flat_square = "flat-square" in styles
    is_kofi = (link_url is not None and "ko-fi.com/cmoswipe" in link_url.lower()) or (
        "ko--fi" in img_url.lower() and link_url is not None and "ko-fi.com" in link_url.lower()
    )
    is_license = (
        "license" in alt.lower()
        or "/license" in img_url.lower()
        or "license-" in img_url.lower()
        or (link_url is not None and link_url.rstrip("/").endswith("/LICENSE"))
    )
    return BadgeInfo(
        line=line,
        alt=alt,
        img_url=img_url,
        link_url=link_url,
        is_shields=is_shields,
        has_flat_square=has_flat_square,
        is_kofi=is_kofi,
        is_license=is_license,
    )


def check_live_badge(badge: BadgeInfo, rel_file: str) -> list[Finding]:
    findings: list[Finding] = []
    req = urllib.request.Request(
        badge.img_url,
        headers={"User-Agent": "readme-md-auditor/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            status = getattr(resp, "status", 200)
            body = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        findings.append(
            Finding(
                "ERROR",
                "BADGE_HTTP_ERROR",
                rel_file,
                f"Badge URL returned HTTP {exc.code}: {badge.img_url}",
                badge.line,
            )
        )
        return findings
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        findings.append(
            Finding(
                "WARN",
                "BADGE_FETCH_FAILED",
                rel_file,
                f"Could not fetch badge URL ({exc}): {badge.img_url}",
                badge.line,
            )
        )
        return findings

    if status != 200:
        findings.append(
            Finding("ERROR", "BADGE_HTTP_ERROR", rel_file, f"Badge returned HTTP {status}: {badge.img_url}", badge.line)
        )
        return findings

    if "<svg" not in body.lower():
        findings.append(
            Finding("ERROR", "BADGE_NOT_SVG", rel_file, f"Badge response is not an SVG: {badge.img_url}", badge.line)
        )
        return findings

    # Check visible SVG <text> and <title> content for Shields error states.
    svg_labels = " ".join(re.findall(r"<(?:title|text)[^>]*>([^<]+)</(?:title|text)>", body, re.IGNORECASE)).lower()
    for err_tok in SHIELDS_ERROR_TOKENS:
        if err_tok in svg_labels:
            findings.append(
                Finding(
                    "ERROR",
                    "BADGE_SVG_ERROR",
                    rel_file,
                    f"Badge SVG contains error text ('{err_tok}'): {badge.img_url}",
                    badge.line,
                )
            )
            break

    # If logo= is specified on shields.io, verify an icon actually rendered inside the SVG.
    if badge.is_shields:
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(badge.img_url).query)
        if qs.get("logo"):
            if "<image" not in body.lower():
                findings.append(
                    Finding(
                        "ERROR",
                        "BADGE_LOGO_MISSING",
                        rel_file,
                        f"Badge requests logo='{qs['logo'][0]}' but Shields SVG rendered no icon: {badge.img_url}",
                        badge.line,
                    )
                )

    return findings


def audit_prose_and_links(
    file_path: Path,
    root: Path,
    slug_cache: dict[Path, set[str]],
    findings: list[Finding],
) -> list[Path]:
    """Audit links, images, and prose hygiene in one Markdown file. Returns linked local .md paths."""
    rel = rel_posix(file_path, root)
    try:
        content = file_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        findings.append(Finding("ERROR", "READ_ERROR", rel, f"Cannot read file: {exc}"))
        return []

    lines = content.splitlines()
    parsed = split_code_fences(lines)
    linked_md_files: list[Path] = []

    if file_path.resolve() not in slug_cache:
        slug_cache[file_path.resolve()] = collect_heading_slugs(lines)

    hr_lines: list[int] = []
    bold_bullet_run = 0
    bold_bullet_start = 0

    for ln_no, line, in_fence, _ in parsed:
        # Check secrets everywhere (even inside code fences).
        for label, pat in SECRET_PATTERNS:
            if pat.search(line):
                findings.append(Finding("ERROR", "SECRET_DETECTED", rel, f"Possible {label} found.", ln_no))

        # Check stale forge URLs everywhere.
        for stale in STALE_URL_RE.finditer(line):
            findings.append(
                Finding("ERROR", "STALE_URL", rel, f"Stale forge/PaaS URL found: {stale.group(0)}", ln_no)
            )

        # Check personal absolute paths (skip obvious examples like /home/alice or /Users/bob).
        for pm in PERSONAL_PATH_RE.finditer(line):
            p_val = pm.group(1)
            if not re.match(r"^/(?:home|Users)/(?:alice|bob|you|example|username|user_name|<[^>]+>)/", p_val):
                findings.append(
                    Finding("ERROR", "PERSONAL_PATH", rel, f"Personal local path leaked: {p_val}", ln_no)
                )

        if in_fence:
            bold_bullet_run = 0
            continue

        # Horizontal rules
        if re.match(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$", line):
            hr_lines.append(ln_no)

        # Heading checks
        hm = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if hm:
            heading_text = hm.group(2)
            if DECORATIVE_EMOJI_RE.search(heading_text):
                findings.append(
                    Finding("WARN", "EMOJI_HEADING", rel, f"Decorative emoji in heading: '{heading_text}'", ln_no)
                )

        # Consecutive **Bold label:** bullet lists
        if re.match(r"^\s*[-*]\s+\*\*[^*]+\*\*\s*:", line) or re.match(r"^\s*[-*]\s+\*\*[^*]+:\*\*\s+", line):
            if bold_bullet_run == 0:
                bold_bullet_start = ln_no
            bold_bullet_run += 1
        else:
            if bold_bullet_run >= 3:
                findings.append(
                    Finding(
                        "WARN",
                        "BOLD_LABEL_LIST",
                        rel,
                        f"{bold_bullet_run} consecutive bullets use '**Label:**' formatting; prefer plain sentences or unbolded bullets.",
                        bold_bullet_start,
                    )
                )
            bold_bullet_run = 0

        # Check links and images (strip inline code first so code examples don't trigger).
        line_no_code = INLINE_CODE_RE.sub(" ", line)

        # Track badge spans to avoid warning on badge images.
        badge_spans: list[tuple[int, int]] = []
        for bm in BADGE_LINKED_RE.finditer(line_no_code):
            if is_badge_url(bm.group(2)):
                badge_spans.append(bm.span())

        for im in IMAGE_RE.finditer(line_no_code):
            alt, target = im.group(1).strip(), im.group(2).strip()
            if is_badge_url(target):
                continue
            if not alt:
                findings.append(
                    Finding("WARN", "EMPTY_ALT_TEXT", rel, f"Image is missing descriptive alt text: {target}", ln_no)
                )
            check_local_target(target, file_path, root, slug_cache, findings, ln_no, is_image=True)

        for lm in MD_LINK_RE.finditer(line_no_code):
            if any(start <= lm.start() < end for start, end in badge_spans):
                continue
            target = lm.group(2).strip()
            resolved = check_local_target(target, file_path, root, slug_cache, findings, ln_no, is_image=False)
            if resolved is not None and resolved.is_file() and resolved.suffix.lower() == ".md":
                linked_md_files.append(resolved.resolve())

        # Prose-only humanizer checks.
        prose = strip_markdown_code_and_urls(line)

        if "—" in prose or "–" in prose or " -- " in prose:
            findings.append(
                Finding(
                    "WARN",
                    "PROSE_DASH",
                    rel,
                    "Em dash, en dash, or spaced double hyphen in prose; use commas, periods, colons, or parentheses.",
                    ln_no,
                )
            )

        if any(q in prose for q in ("“", "”", "‘", "’")):
            findings.append(
                Finding("WARN", "CURLY_QUOTE", rel, "Curly quotation mark in prose; use straight quotes.", ln_no)
            )

        ai_phrase = AI_PHRASE_RE.search(prose)
        if ai_phrase:
            findings.append(
                Finding(
                    "WARN",
                    "AI_TELL",
                    rel,
                    f"AI staging/filler phrase detected: '{ai_phrase.group(0)}'",
                    ln_no,
                )
            )
        else:
            ai_word = AI_WORD_RE.search(prose)
            if ai_word:
                findings.append(
                    Finding(
                        "WARN",
                        "AI_TELL",
                        rel,
                        f"Overused AI word detected: '{ai_word.group(0)}'",
                        ln_no,
                    )
                )

    if bold_bullet_run >= 3:
        findings.append(
            Finding(
                "WARN",
                "BOLD_LABEL_LIST",
                rel,
                f"{bold_bullet_run} consecutive bullets use '**Label:**' formatting; prefer plain sentences or unbolded bullets.",
                bold_bullet_start,
            )
        )

    if len(hr_lines) >= 2:
        findings.append(
            Finding(
                "WARN",
                "HORIZONTAL_RULES",
                rel,
                f"Found {len(hr_lines)} horizontal rules ('---') separating sections; skip decorative dividers.",
                hr_lines[0],
            )
        )

    return linked_md_files


def check_local_target(
    raw_target: str,
    src_file: Path,
    root: Path,
    slug_cache: dict[Path, set[str]],
    findings: list[Finding],
    line: int,
    is_image: bool,
) -> Path | None:
    rel = rel_posix(src_file, root)
    target = raw_target.strip("<>")
    if not target or target.startswith(("http://", "https://", "mailto:", "tel:", "data:")):
        return None

    path_part, anchor = (target.split("#", 1) + [""])[:2]
    path_part = path_part.split("?", 1)[0]
    path_part = urllib.parse.unquote(path_part)

    if not path_part:
        # Same-file anchor
        if anchor:
            slugs = slug_cache.get(src_file.resolve(), set())
            if anchor.lower() not in slugs:
                findings.append(
                    Finding("WARN", "BROKEN_ANCHOR", rel, f"Anchor '#{anchor}' does not match any heading.", line)
                )
        return src_file.resolve()

    cand = (root / path_part.lstrip("/")) if path_part.startswith("/") else (src_file.parent / path_part)
    if not cand.exists():
        code = "BROKEN_IMAGE" if is_image else "BROKEN_LINK"
        findings.append(Finding("ERROR", code, rel, f"Target does not exist: {raw_target}", line))
        return None

    ext = cand.suffix.lower()
    if ext in VIDEO_EXTS:
        findings.append(
            Finding(
                "WARN",
                "COMMITTED_VIDEO",
                rel,
                f"Relative video '{raw_target}' will not play inline on GitHub; use a GitHub user-attachment URL or thumbnail link.",
                line,
            )
        )
    elif is_image and cand.is_file() and ext in IMAGE_EXTS:
        try:
            size = cand.stat().st_size
            if size > HEAVY_MEDIA_BYTES:
                mb = size / (1024 * 1024)
                findings.append(
                    Finding(
                        "WARN",
                        "HEAVY_MEDIA",
                        rel,
                        f"Media file '{raw_target}' is {mb:.1f} MiB; optimize GIF/image size.",
                        line,
                    )
                )
        except OSError:
            pass

    if anchor and cand.is_file() and ext == ".md":
        resolved = cand.resolve()
        if resolved not in slug_cache:
            try:
                slug_cache[resolved] = collect_heading_slugs(
                    resolved.read_text(encoding="utf-8", errors="replace").splitlines()
                )
            except OSError:
                slug_cache[resolved] = set()
        if anchor.lower() not in slug_cache[resolved]:
            findings.append(
                Finding(
                    "WARN",
                    "BROKEN_ANCHOR",
                    rel,
                    f"Anchor '#{anchor}' not found in '{path_part}'.",
                    line,
                )
            )

    return cand.resolve()


def check_readme_bloat(parsed: list[tuple[int, str, bool, str]], rel: str, total_lines: int, findings: list[Finding]) -> None:
    """Flag large tables, ASCII trees, and deep-dive sections that belong in docs/."""
    # Large Markdown tables (> 10 data rows)
    table_start = 0
    table_rows = 0
    for ln_no, line, in_fence, _ in parsed:
        if in_fence:
            if table_rows > 12:
                findings.append(
                    Finding(
                        "WARN",
                        "LARGE_TABLE_IN_README",
                        rel,
                        f"Markdown table has {table_rows - 2} data rows; move exhaustive reference tables into docs/.",
                        table_start,
                    )
                )
            table_rows = 0
            continue
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|") and stripped.count("|") >= 2:
            if table_rows == 0:
                table_start = ln_no
            table_rows += 1
        else:
            if table_rows > 12:
                findings.append(
                    Finding(
                        "WARN",
                        "LARGE_TABLE_IN_README",
                        rel,
                        f"Markdown table has {table_rows - 2} data rows; move exhaustive reference tables into docs/.",
                        table_start,
                    )
                )
            table_rows = 0
    if table_rows > 12:
        findings.append(
            Finding(
                "WARN",
                "LARGE_TABLE_IN_README",
                rel,
                f"Markdown table has {table_rows - 2} data rows; move exhaustive reference tables into docs/.",
                table_start,
            )
        )

    # ASCII directory tree inside a code fence when README is non-tiny
    if total_lines > 85:
        fence_start = 0
        tree_lines = 0
        in_block = False
        fence_char = ""
        fence_len = 0
        for ln_no, line, in_fence, _ in parsed:
            if in_fence and not in_block:
                opened = _match_fence_open(line)
                in_block = True
                fence_start = ln_no
                tree_lines = 0
                fence_char = opened[0] if opened else "`"
                fence_len = opened[1] if opened else 3
            elif in_fence and in_block:
                if _match_fence_close(line, fence_char, fence_len):
                    if tree_lines >= 6:
                        findings.append(
                            Finding(
                                "WARN",
                                "TREE_IN_README",
                                rel,
                                f"ASCII directory tree ({tree_lines} branches) inside README; move architecture layout to docs/architecture.md.",
                                fence_start,
                            )
                        )
                    in_block = False
                    tree_lines = 0
                    fence_char = ""
                    fence_len = 0
                elif "├──" in line or "└──" in line or "│" in line:
                    tree_lines += 1
            elif not in_fence and in_block:
                if tree_lines >= 6:
                    findings.append(
                        Finding(
                            "WARN",
                            "TREE_IN_README",
                            rel,
                            f"ASCII directory tree ({tree_lines} branches) inside README; move architecture layout to docs/architecture.md.",
                            fence_start,
                        )
                    )
                in_block = False
                tree_lines = 0
        if in_block and tree_lines >= 6:
            findings.append(
                Finding(
                    "WARN",
                    "TREE_IN_README",
                    rel,
                    f"ASCII directory tree ({tree_lines} branches) inside README; move architecture layout to docs/architecture.md.",
                    fence_start,
                )
            )

    # Deep-dive H2 sections longer than 15 lines
    sections: list[tuple[int, str, int]] = []
    cur_start: int | None = None
    cur_title = ""
    for ln_no, line, in_fence, _ in parsed:
        if not in_fence:
            m = re.match(r"^##\s+(.+?)\s*$", line)
            if m:
                if cur_start is not None:
                    sections.append((cur_start, cur_title, ln_no - cur_start))
                cur_start = ln_no
                cur_title = m.group(1).strip()
    if cur_start is not None:
        sections.append((cur_start, cur_title, total_lines - cur_start + 1))

    if total_lines > 95:
        for start_ln, title, length in sections:
            lower_title = title.lower()
            if length > 15 and any(kw in lower_title for kw in DOCS_CANDIDATE_HEADINGS):
                findings.append(
                    Finding(
                        "WARN",
                        "DOCS_CANDIDATE_SECTION",
                        rel,
                        f"Section '## {title}' ({length} lines) looks like deep reference/dev material; consider moving it to docs/.",
                        start_ln,
                    )
                )


def audit_repo(
    root: Path,
    max_lines: int = 120,
    hard_max_lines: int = 220,
    check_badges: bool = False,
    require_kofi: bool = True,
    scan_docs: bool = True,
) -> tuple[ReadmeSummary | None, list[Finding]]:
    findings: list[Finding] = []
    root = root.resolve()

    readme = find_readme(root)
    if readme is None:
        findings.append(Finding("ERROR", "MISSING_README", ".", "No root README.md found."))
        return None, findings

    rel_readme = rel_posix(readme, root)
    if readme.name != "README.md":
        findings.append(
            Finding("WARN", "README_CASING", rel_readme, f"Rename '{readme.name}' to canonical 'README.md'.")
        )

    raw_bytes = readme.read_bytes()
    content = raw_bytes.decode("utf-8", errors="replace")
    lines = content.splitlines()
    total_lines = len(lines)
    words = len(content.split())
    parsed = split_code_fences(lines)

    # 1. Size budget
    if total_lines > hard_max_lines:
        findings.append(
            Finding(
                "ERROR",
                "README_BLOATED",
                rel_readme,
                f"README.md is {total_lines} lines (hard cap {hard_max_lines}); extract deep sections into docs/.",
            )
        )
    elif total_lines > max_lines:
        findings.append(
            Finding(
                "WARN",
                "README_LONG",
                rel_readme,
                f"README.md is {total_lines} lines (target <= {max_lines}); consider offloading reference sections to docs/.",
            )
        )

    # 2. Hero structure
    non_empty = [(ln_no, line) for ln_no, line, _, _ in parsed if line.strip()]
    h1_line: int | None = None
    if not non_empty or not re.match(r"^#\s+\S", non_empty[0][1]):
        findings.append(
            Finding("ERROR", "MISSING_H1", rel_readme, "README.md should start with a plain '# Project Name' heading.", 1)
        )
    else:
        h1_line, h1_text = non_empty[0]
        title_body = h1_text[1:].strip()
        if re.search(r"\[[^\]]+\]\([^)]+\)", title_body):
            findings.append(
                Finding("WARN", "LINKED_H1", rel_readme, "Keep '# Project Name' plain instead of linking it.", h1_line)
            )
        # Check for 1-line summary after H1
        summary_found = False
        for ln_no, line in non_empty[1:5]:
            if line.startswith("#"):
                break
            if BADGE_LINKED_RE.match(line.strip()) or IMAGE_RE.match(line.strip()):
                break
            if not line.lstrip().startswith(">"):
                summary_found = True
                break
        if not summary_found:
            findings.append(
                Finding(
                    "WARN",
                    "MISSING_SUMMARY",
                    rel_readme,
                    "Add a concise 1 to 2 sentence summary right below '# Project Name' before the badges.",
                    h1_line,
                )
            )

    # 3. Badges
    badges, _ = extract_hero_badges(parsed)
    if not badges:
        findings.append(
            Finding("WARN", "MISSING_BADGES", rel_readme, "No top flat-square badges found below the summary.")
        )
    else:
        if len(badges) > 5:
            findings.append(
                Finding(
                    "WARN",
                    "TOO_MANY_BADGES",
                    rel_readme,
                    f"Found {len(badges)} badges (target 3 to 5 on a single row).",
                    badges[0].line,
                )
            )
        elif len(badges) < (3 if require_kofi else 2):
            findings.append(
                Finding(
                    "INFO",
                    "FEW_BADGES",
                    rel_readme,
                    f"Found {len(badges)} badges (typical row has 3 to 5: stack/status, license, Ko-fi).",
                    badges[0].line,
                )
            )

        # Check badge row continuity (no blank lines splitting badge block)
        badge_lines = sorted({b.line for b in badges})
        for prev, nxt in zip(badge_lines, badge_lines[1:]):
            if nxt - prev > 1:
                findings.append(
                    Finding(
                        "WARN",
                        "BADGE_ROW_SPLIT",
                        rel_readme,
                        "Keep badges on consecutive lines without blank lines so they render as one clean row.",
                        nxt,
                    )
                )
                break

        for b in badges:
            if b.is_shields and not b.has_flat_square:
                findings.append(
                    Finding(
                        "ERROR",
                        "BADGE_STYLE",
                        rel_readme,
                        f"Shields badge is missing 'style=flat-square': {b.img_url}",
                        b.line,
                    )
                )
            lower_url = b.img_url.lower()
            if any(vp in lower_url for vp in VANITY_BADGE_PATHS):
                findings.append(
                    Finding(
                        "WARN",
                        "VANITY_BADGE",
                        rel_readme,
                        f"Skip vanity GitHub counter badges (stars/forks/size): {b.img_url}",
                        b.line,
                    )
                )

        kofi_indices = [i for i, b in enumerate(badges) if b.is_kofi]
        if require_kofi:
            if not kofi_indices:
                findings.append(
                    Finding(
                        "WARN",
                        "MISSING_KOFI_BADGE",
                        rel_readme,
                        f"Missing mandatory Ko-fi badge linking to {KOFI_URL} (place last).",
                        badges[-1].line,
                    )
                )
            elif kofi_indices[-1] != len(badges) - 1:
                findings.append(
                    Finding(
                        "WARN",
                        "KOFI_NOT_LAST",
                        rel_readme,
                        "Place the Ko-fi badge last in the badge row.",
                        badges[kofi_indices[-1]].line,
                    )
                )

    # 4. License consistency
    license_file, detected_lic = detect_license_id(root)
    default_branch = detect_default_branch(root)
    has_license_heading = any(
        (not in_fence) and re.match(r"^##\s+License\b", line, re.IGNORECASE)
        for _, line, in_fence, _ in parsed
    )
    if not has_license_heading:
        findings.append(
            Finding("WARN", "MISSING_LICENSE_SECTION", rel_readme, "Add a '## License' section linking to [LICENSE](./LICENSE).")
        )
    if license_file is None:
        findings.append(Finding("WARN", "MISSING_LICENSE_FILE", ".", "No root LICENSE file found."))

    for b in badges:
        if not b.is_license:
            continue
        badge_lic = extract_license_from_badge(b.img_url)
        if detected_lic and badge_lic and detected_lic != badge_lic:
            findings.append(
                Finding(
                    "ERROR",
                    "LICENSE_MISMATCH",
                    rel_readme,
                    f"License badge says '{badge_lic}' but {license_file.name if license_file else 'LICENSE'} is '{detected_lic}'.",
                    b.line,
                )
            )
        if b.link_url and default_branch:
            m = re.search(r"github\.com/[^/]+/[^/]+/blob/([^/]+)/LICENSE", b.link_url)
            if m and m.group(1) != default_branch:
                findings.append(
                    Finding(
                        "ERROR",
                        "LICENSE_BRANCH_MISMATCH",
                        rel_readme,
                        f"License badge links to branch '{m.group(1)}' but default branch is '{default_branch}'.",
                        b.line,
                    )
                )

    # 5. Optional live badge HTTP/SVG checks
    if check_badges and badges:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            futs = [pool.submit(check_live_badge, b, rel_readme) for b in badges]
            for fut in futs:
                findings.extend(fut.result())

    # 6. Bloat heuristics on README.md
    check_readme_bloat(parsed, rel_readme, total_lines, findings)

    # 7. Links, prose hygiene, and docs/ reachability
    slug_cache: dict[Path, set[str]] = {}
    root_links = audit_prose_and_links(readme, root, slug_cache, findings)

    docs_files = find_docs_files(root) if scan_docs else []
    docs_set = {p.resolve() for p in docs_files}
    doc_graph: dict[Path, list[Path]] = {readme.resolve(): root_links}

    for doc in docs_files:
        doc_graph[doc.resolve()] = audit_prose_and_links(doc, root, slug_cache, findings)

    # BFS reachability from README.md to find orphan docs/*.md files
    reachable: set[Path] = set()
    queue: deque[Path] = deque([readme.resolve()])
    while queue:
        cur = queue.popleft()
        if cur in reachable:
            continue
        reachable.add(cur)
        for nxt in doc_graph.get(cur, []):
            if nxt not in reachable:
                queue.append(nxt)

    orphan_docs = sorted(docs_set - reachable)
    for orphan in orphan_docs:
        findings.append(
            Finding(
                "WARN",
                "ORPHAN_DOC",
                rel_posix(orphan, root),
                "File in docs/ is not linked from README.md (or docs/README.md).",
            )
        )

    summary = ReadmeSummary(
        path=rel_readme,
        lines=total_lines,
        words=words,
        bytes=len(raw_bytes),
        badges=len(badges),
        docs_files=len(docs_files),
        orphan_docs=len(orphan_docs),
    )
    return summary, findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit README.md and docs/ for lean structure, flat-square badges, link integrity, and prose tells.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exit codes:\n"
            "  0  Clean (no errors; warnings allowed unless --strict)\n"
            "  1  Audit errors found (or warnings found with --strict)\n"
            "  2  Invalid CLI usage or target path is not a directory\n\n"
            "Examples:\n"
            "  python3 scripts/audit_readme.py .\n"
            "  python3 scripts/audit_readme.py --check-badges --strict --json /path/to/repo"
        ),
    )
    parser.add_argument("repo_path", nargs="?", default=".", help="Path to the repository root (default: .)")
    parser.add_argument("--max-lines", type=int, default=120, help="Soft README line ceiling for WARN (default: 120)")
    parser.add_argument("--hard-max-lines", type=int, default=220, help="Hard README line ceiling for ERROR (default: 220)")
    parser.add_argument(
        "--check-badges",
        action="store_true",
        help="Verify every badge URL over HTTP (200, valid SVG, no error text, rendered logo icon).",
    )
    parser.add_argument("--no-kofi", action="store_true", help="Do not require the personal Ko-fi badge.")
    parser.add_argument("--no-docs", action="store_true", help="Only audit root README.md; skip docs/ files.")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as ERROR.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    root = Path(args.repo_path)
    if not root.exists():
        print(f"Error: path does not exist: {root}", file=sys.stderr)
        return 2
    if not root.is_dir():
        print(f"Error: not a directory: {root}", file=sys.stderr)
        return 2

    summary, findings = audit_repo(
        root,
        max_lines=args.max_lines,
        hard_max_lines=args.hard_max_lines,
        check_badges=args.check_badges,
        require_kofi=not args.no_kofi,
        scan_docs=not args.no_docs,
    )

    errors = [f for f in findings if f.severity == "ERROR"]
    warns = [f for f in findings if f.severity == "WARN"]
    infos = [f for f in findings if f.severity == "INFO"]

    if args.json:
        payload = {
            "summary": asdict(summary) if summary else None,
            "counts": {"error": len(errors), "warn": len(warns), "info": len(infos)},
            "findings": [asdict(f) for f in findings],
        }
        print(json.dumps(payload, indent=2, allow_nan=False))
    else:
        if summary:
            print(
                f"{summary.path}: {summary.lines} lines, {summary.words} words, "
                f"{summary.badges} badges, {summary.docs_files} docs/ files "
                f"({summary.orphan_docs} orphan)"
            )
        if not findings:
            print("OK: zero findings.")
        else:
            for f in findings:
                loc = f"{f.file}:{f.line}" if f.line else f.file
                print(f"[{f.severity}] {f.code} {loc}: {f.message}")
            print(f"\nSummary: {len(errors)} error(s), {len(warns)} warning(s), {len(infos)} info(s)")

    if errors:
        return 1
    if args.strict and warns:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
