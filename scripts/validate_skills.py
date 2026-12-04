#!/usr/bin/env python3
"""Validate Agent Skills directories against the agentskills.io specification and best practices.

Zero-dependency Python 3 validator (optionally cross-checks YAML with PyYAML when installed).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

ALLOWED_FIELDS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}
RESERVED_NAME_SUBSTRINGS = ("anthropic", "claude")
MAX_NAME_LEN = 64
MAX_DESCRIPTION_LEN = 1024
MAX_COMPATIBILITY_LEN = 500
MAX_SKILL_BODY_LINES = 500
REF_TOC_LINE_THRESHOLD = 100

MD_LINK_RE = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
XML_TAG_RE = re.compile(r"<[A-Za-z/][^>]*>")
PERSONAL_PATH_RE = re.compile(r"(?:^|[\s(`'\"])(/(?:Users|home)/[A-Za-z0-9._-]+/[^\s`'\" )]+)")
WINDOWS_REL_PATH_RE = re.compile(r"\b(?:references|scripts|assets)\\[A-Za-z0-9_.-]+")
SECRET_PATTERNS = [
    ("GitHub personal access token", re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("AWS access key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Stripe live secret key", re.compile(r"\bsk_live_[A-Za-z0-9]{16,}\b")),
    ("OpenAI-style API key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
]


@dataclass
class Finding:
    severity: str  # ERROR, WARN, INFO
    code: str
    skill: str
    file: str
    message: str
    line: int | None = None


@dataclass
class SkillSummary:
    skill: str
    path: str
    name: str | None
    description_chars: int
    skill_md_lines: int
    skill_md_est_tokens: int
    references: int
    assets: int
    scripts: int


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
    out: list[str] = []
    for ch in cleaned:
        if ch.isalnum() or ch in (" ", "-", "_"):
            out.append("-" if ch == " " else ch)
    return "".join(out)


def collect_heading_slugs(lines: list[str]) -> set[str]:
    slugs: set[str] = set()
    counts: dict[str, int] = {}
    for _, line, in_fence in split_code_fences(lines):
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


def _match_fence_open(line: str) -> tuple[str, int] | None:
    """Match a CommonMark opening code fence (<=3 leading spaces; backtick info strings cannot contain backticks)."""
    m = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
    if not m:
        return None
    marker, info = m.group(1), m.group(2)
    if marker[0] == "`" and "`" in info:
        return None
    return marker[0], len(marker)


def _match_fence_close(line: str, fence_char: str, fence_len: int) -> bool:
    return bool(re.match(rf"^ {{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$", line))


def _is_ignored_artifact(path: Path) -> bool:
    if any(part == "__pycache__" for part in path.parts):
        return True
    if path.name == ".DS_Store" or path.suffix.lower() in {".pyc", ".pyo", ".pyd"}:
        return True
    return False


def split_code_fences(lines: list[str]) -> list[tuple[int, str, bool]]:
    result: list[tuple[int, str, bool]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for idx, line in enumerate(lines, start=1):
        if not in_fence:
            opened = _match_fence_open(line)
            if opened is not None:
                in_fence = True
                fence_char, fence_len = opened
                result.append((idx, line, True))
                continue
            result.append((idx, line, False))
        else:
            result.append((idx, line, True))
            if _match_fence_close(line, fence_char, fence_len):
                in_fence = False
                fence_char = ""
                fence_len = 0
    return result


def has_unclosed_code_fence(lines: list[str]) -> int | None:
    """Return opening 1-based line number of an unclosed code fence, or None."""
    in_fence = False
    open_line: int | None = None
    fence_char = ""
    fence_len = 0
    for idx, line in enumerate(lines, start=1):
        if not in_fence:
            opened = _match_fence_open(line)
            if opened is not None:
                in_fence = True
                open_line = idx
                fence_char, fence_len = opened
        elif _match_fence_close(line, fence_char, fence_len):
            in_fence = False
            open_line = None
            fence_char = ""
            fence_len = 0
    return open_line if in_fence else None


def _parse_yaml_scalar(val: str, line_no: int, key: str, errors: list[str]) -> Any:
    """Parse a single-line YAML scalar in the zero-dependency fallback parser."""
    if val == "{}":
        return {}
    if val.startswith('"'):
        if len(val) < 2 or not val.endswith('"'):
            errors.append(f"Line {line_no}: unterminated double-quoted string for `{key}`.")
            return ""
        inner = val[1:-1]
        # Unescape common YAML double-quoted escapes.
        out: list[str] = []
        i = 0
        while i < len(inner):
            ch = inner[i]
            if ch == "\\" and i + 1 < len(inner):
                nxt = inner[i + 1]
                escapes = {'"': '"', "\\": "\\", "n": "\n", "t": "\t", "r": "\r"}
                if nxt in escapes:
                    out.append(escapes[nxt])
                    i += 2
                    continue
            out.append(ch)
            i += 1
        return "".join(out)
    if val.startswith("'"):
        if len(val) < 2 or not val.endswith("'"):
            errors.append(f"Line {line_no}: unterminated single-quoted string for `{key}`.")
            return ""
        return val[1:-1].replace("''", "'")
    if ": " in val:
        errors.append(
            f"Line {line_no}: unquoted `{key}` value contains `: ` which breaks YAML parsers; quote the string or rephrase."
        )
    return val


def parse_frontmatter(content: str) -> tuple[dict[str, Any] | None, str, dict[str, str], list[str]]:
    """Parse YAML frontmatter using PyYAML when installed, or a strict stdlib fallback parser.

    Returns (metadata, body, raw_single_line_values, parse_errors).
    """
    errors: list[str] = []
    raw_lines = content.splitlines()
    if not raw_lines or raw_lines[0].strip() != "---":
        return None, content, {}, ["SKILL.md must start with YAML frontmatter (`---`) on line 1."]

    end_idx: int | None = None
    for i in range(1, len(raw_lines)):
        if raw_lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None, content, {}, ["SKILL.md frontmatter is not closed with `---`."]

    fm_lines = raw_lines[1:end_idx]
    fm_str = "\n".join(fm_lines)
    body = "\n".join(raw_lines[end_idx + 1 :])

    raw_first_line: dict[str, str] = {}
    for line in fm_lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] not in (" ", "\t") and ":" in line:
            k, v = line.split(":", 1)
            raw_first_line[k.strip()] = v.strip()

    try:
        import yaml  # type: ignore
    except ImportError:
        yaml = None

    if yaml is not None:
        try:
            loaded = yaml.safe_load(fm_str)
            if not isinstance(loaded, dict):
                return None, body, raw_first_line, ["Frontmatter must be a YAML mapping (key: value)."]
            return loaded, body, raw_first_line, []
        except Exception as exc:
            return None, body, raw_first_line, [f"PyYAML failed to parse frontmatter: {exc}"]

    parsed: dict[str, Any] = {}
    current_key: str | None = None
    current_mode: str | None = None  # "scalar", "block", "map"
    block_vals: list[str] = []
    map_vals: dict[str, Any] = {}

    def flush() -> None:
        nonlocal current_key, current_mode, block_vals, map_vals
        if current_key is None:
            return
        if current_mode == "block":
            parsed[current_key] = " ".join(v.strip() for v in block_vals if v.strip()).strip()
        elif current_mode == "map":
            parsed[current_key] = dict(map_vals) if map_vals else None
        current_key = None
        current_mode = None
        block_vals = []
        map_vals = {}

    for offset, line in enumerate(fm_lines, start=2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] not in (" ", "\t"):
            flush()
            if ":" not in line:
                errors.append(f"Line {offset}: invalid YAML mapping entry `{line}`.")
                continue
            key, val = line.split(":", 1)
            key = key.strip()
            val_stripped = val.strip()
            if val_stripped in (">", ">-", ">+", "|", "|-", "|+"):
                current_key = key
                current_mode = "block"
                block_vals = []
            elif val_stripped == "":
                current_key = key
                current_mode = "map"
                map_vals = {}
            else:
                parsed[key] = _parse_yaml_scalar(val_stripped, offset, key, errors)
                if not isinstance(parsed[key], dict):
                    current_key = key
                    current_mode = "scalar"
        else:
            if current_key is None:
                errors.append(f"Line {offset}: unexpected indentation in frontmatter.")
                continue
            stripped = line.strip()
            if current_mode == "map":
                if ":" not in stripped:
                    errors.append(f"Line {offset}: expected `key: value` inside `{current_key}` mapping.")
                    continue
                sk, sv = stripped.split(":", 1)
                sv_parsed = _parse_yaml_scalar(sv.strip(), offset, sk.strip(), errors)
                map_vals[sk.strip()] = sv_parsed
            elif current_mode == "block":
                block_vals.append(stripped)
            elif current_mode == "scalar":
                prev = str(parsed.get(current_key, ""))
                parsed[current_key] = f"{prev} {stripped}".strip()
    flush()

    return parsed, body, raw_first_line, errors


def check_text_hygiene(
    file_path: Path,
    skill_dir: Path,
    skill_name: str,
    findings: list[Finding],
    *,
    check_skill_dir_placeholder: bool = True,
) -> None:
    rel = file_path.relative_to(skill_dir).as_posix()
    text = file_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    for ln_no, line in enumerate(lines, start=1):
        for label, pat in SECRET_PATTERNS:
            if pat.search(line):
                findings.append(Finding("ERROR", "SECRET_DETECTED", skill_name, rel, f"Possible {label} detected.", ln_no))

        for pm in PERSONAL_PATH_RE.finditer(line):
            matched = pm.group(1)
            if not re.match(r"^/(?:Users|home)/(?:alice|bob|you|example|username|user_name|<[^>]+>)/", matched):
                findings.append(
                    Finding(
                        "ERROR",
                        "PERSONAL_ABSOLUTE_PATH",
                        skill_name,
                        rel,
                        f"Hardcoded machine-specific path `{matched}`; use `~/` or a relative skill path.",
                        ln_no,
                    )
                )

        if check_skill_dir_placeholder and "<skill_dir>" in line:
            findings.append(
                Finding(
                    "WARN",
                    "NONSTANDARD_SKILL_DIR_PLACEHOLDER",
                    skill_name,
                    rel,
                    "Uses `<skill_dir>` placeholder instead of relative paths from the skill root (`scripts/...`).",
                    ln_no,
                )
            )

        if WINDOWS_REL_PATH_RE.search(line):
            findings.append(
                Finding(
                    "WARN",
                    "WINDOWS_BACKSLASH_PATH",
                    skill_name,
                    rel,
                    "Use forward slashes (`/`) instead of backslashes (`\\`) in skill file paths.",
                    ln_no,
                )
            )


def check_markdown_links(
    md_path: Path,
    skill_dir: Path,
    skill_name: str,
    findings: list[Finding],
) -> set[Path]:
    rel = md_path.relative_to(skill_dir).as_posix()
    lines = md_path.read_text(encoding="utf-8", errors="replace").splitlines()
    referenced: set[Path] = set()

    unclosed = has_unclosed_code_fence(lines)
    if unclosed is not None:
        findings.append(
            Finding(
                "ERROR",
                "UNCLOSED_CODE_FENCE",
                skill_name,
                rel,
                f"Code fence opened at line {unclosed} is never closed (or nested triple backticks broke outer fence).",
                unclosed,
            )
        )

    own_slugs = collect_heading_slugs(lines)

    for ln_no, line, in_fence in split_code_fences(lines):
        if in_fence:
            continue
        cleaned = INLINE_CODE_RE.sub(" ", line)
        for _, target in MD_LINK_RE.findall(cleaned):
            if target.startswith(("http://", "https://", "mailto:", "tel:", "data:")):
                continue
            path_part, anchor = (target.split("#", 1) + [""])[:2]
            path_part = path_part.split("?", 1)[0]
            if not path_part:
                if anchor and anchor.lower() not in own_slugs:
                    findings.append(
                        Finding(
                            "WARN",
                            "BROKEN_ANCHOR",
                            skill_name,
                            rel,
                            f"Anchor `#{anchor}` does not match any heading in `{rel}`.",
                            ln_no,
                        )
                    )
                continue
            resolved = (md_path.parent / path_part).resolve()
            if not resolved.exists():
                findings.append(
                    Finding("ERROR", "BROKEN_LINK", skill_name, rel, f"Relative link `{target}` does not exist.", ln_no)
                )
                continue
            referenced.add(resolved)
            if anchor and resolved.is_file() and resolved.suffix.lower() == ".md":
                target_slugs = collect_heading_slugs(resolved.read_text(encoding="utf-8", errors="replace").splitlines())
                if anchor.lower() not in target_slugs:
                    findings.append(
                        Finding(
                            "WARN",
                            "BROKEN_ANCHOR",
                            skill_name,
                            rel,
                            f"Anchor `#{anchor}` not found in `{path_part}`.",
                            ln_no,
                        )
                    )
            try:
                rel_in_skill = resolved.relative_to(skill_dir.resolve())
                if len(rel_in_skill.parts) > 2:
                    findings.append(
                        Finding(
                            "WARN",
                            "DEEP_FILE_NESTING",
                            skill_name,
                            rel,
                            f"Linked file `{rel_in_skill.as_posix()}` is nested deeper than one level below skill root.",
                            ln_no,
                        )
                    )
            except ValueError:
                findings.append(
                    Finding(
                        "WARN",
                        "LINK_ESCAPES_SKILL_DIR",
                        skill_name,
                        rel,
                        f"Link `{target}` points outside the skill directory.",
                        ln_no,
                    )
                )

    return referenced


def validate_skill(skill_dir: Path) -> tuple[SkillSummary, list[Finding]]:
    skill_dir = skill_dir.resolve()
    dir_name = skill_dir.name
    findings: list[Finding] = []

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        lower_md = skill_dir / "skill.md"
        if lower_md.is_file():
            findings.append(Finding("WARN", "SKILL_MD_CASING", dir_name, "skill.md", "Rename `skill.md` to canonical `SKILL.md`."))
            skill_md = lower_md
        else:
            findings.append(Finding("ERROR", "MISSING_SKILL_MD", dir_name, ".", "Missing required `SKILL.md` file."))
            return SkillSummary(dir_name, str(skill_dir), None, 0, 0, 0, 0, 0, 0), findings

    content = skill_md.read_text(encoding="utf-8", errors="replace")
    all_lines = content.splitlines()
    est_tokens = max(1, round(len(content.encode("utf-8")) / 4)) if content else 0

    meta, body, raw_first, parse_errors = parse_frontmatter(content)
    for err in parse_errors:
        findings.append(Finding("ERROR", "INVALID_FRONTMATTER", dir_name, "SKILL.md", err, 1))

    parsed_name: str | None = None
    desc_len = 0

    if meta is not None:
        extra_fields = sorted(set(meta.keys()) - ALLOWED_FIELDS)
        if extra_fields:
            findings.append(
                Finding(
                    "ERROR",
                    "UNEXPECTED_FRONTMATTER_FIELD",
                    dir_name,
                    "SKILL.md",
                    f"Unexpected frontmatter field(s): {', '.join(extra_fields)}. Allowed: {', '.join(sorted(ALLOWED_FIELDS))}.",
                    1,
                )
            )

        # Validate `name`
        raw_name = meta.get("name")
        if not isinstance(raw_name, str) or not raw_name.strip():
            findings.append(Finding("ERROR", "MISSING_NAME", dir_name, "SKILL.md", "Frontmatter requires a non-empty string `name`.", 1))
        else:
            name = unicodedata.normalize("NFKC", raw_name.strip())
            parsed_name = name
            if len(name) > MAX_NAME_LEN:
                findings.append(
                    Finding("ERROR", "NAME_TOO_LONG", dir_name, "SKILL.md", f"`name` is {len(name)} chars (max {MAX_NAME_LEN}).", 2)
                )
            if name != name.lower():
                findings.append(Finding("ERROR", "NAME_NOT_LOWERCASE", dir_name, "SKILL.md", f"`name` `{name}` must be lowercase.", 2))
            if name.startswith("-") or name.endswith("-"):
                findings.append(
                    Finding("ERROR", "NAME_EDGE_HYPHEN", dir_name, "SKILL.md", f"`name` `{name}` cannot start or end with `-`.", 2)
                )
            if "--" in name:
                findings.append(
                    Finding("ERROR", "NAME_CONSECUTIVE_HYPHENS", dir_name, "SKILL.md", f"`name` `{name}` cannot contain `--`.", 2)
                )
            if not all(c.isalnum() or c == "-" for c in name):
                findings.append(
                    Finding(
                        "ERROR",
                        "NAME_INVALID_CHARS",
                        dir_name,
                        "SKILL.md",
                        f"`name` `{name}` may only contain lowercase alphanumeric characters and hyphens.",
                        2,
                    )
                )
            if unicodedata.normalize("NFKC", dir_name) != name:
                findings.append(
                    Finding(
                        "ERROR",
                        "NAME_DIR_MISMATCH",
                        dir_name,
                        "SKILL.md",
                        f"Frontmatter `name` (`{name}`) must match parent directory (`{dir_name}`).",
                        2,
                    )
                )
            for reserved in RESERVED_NAME_SUBSTRINGS:
                if reserved in name:
                    findings.append(
                        Finding(
                            "WARN",
                            "RESERVED_NAME_SUBSTRING",
                            dir_name,
                            "SKILL.md",
                            f"`name` `{name}` contains reserved substring `{reserved}`.",
                            2,
                        )
                    )

        # Validate `description`
        raw_desc = meta.get("description")
        if not isinstance(raw_desc, str) or not raw_desc.strip():
            findings.append(
                Finding("ERROR", "MISSING_DESCRIPTION", dir_name, "SKILL.md", "Frontmatter requires a non-empty string `description`.", 1)
            )
        else:
            desc = raw_desc.strip()
            desc_len = len(desc)
            if desc_len > MAX_DESCRIPTION_LEN:
                findings.append(
                    Finding(
                        "ERROR",
                        "DESCRIPTION_TOO_LONG",
                        dir_name,
                        "SKILL.md",
                        f"`description` is {desc_len} chars (spec max {MAX_DESCRIPTION_LEN}).",
                        1,
                    )
                )
            elif desc_len < 25:
                findings.append(
                    Finding(
                        "WARN",
                        "DESCRIPTION_TOO_SHORT",
                        dir_name,
                        "SKILL.md",
                        f"`description` is only {desc_len} chars; explain both what the skill does and when to trigger it.",
                        1,
                    )
                )
            if raw_first.get("description") in (">", ">-", ">+", "|", "|-", "|+"):
                findings.append(
                    Finding(
                        "WARN",
                        "MULTILINE_DESCRIPTION",
                        dir_name,
                        "SKILL.md",
                        "Multiline YAML block scalar (`>-`/`|`) in `description` can break strict CLI parsers; keep on a single line.",
                        1,
                    )
                )
            if XML_TAG_RE.search(desc):
                findings.append(
                    Finding("WARN", "XML_IN_DESCRIPTION", dir_name, "SKILL.md", "Avoid XML tags in frontmatter `description`.", 1)
                )

        # Validate optional `compatibility`
        if "compatibility" in meta:
            compat = meta["compatibility"]
            if not isinstance(compat, str) or not compat.strip():
                findings.append(
                    Finding("ERROR", "INVALID_COMPATIBILITY", dir_name, "SKILL.md", "`compatibility` must be a non-empty string.", 1)
                )
            elif len(compat.strip()) > MAX_COMPATIBILITY_LEN:
                findings.append(
                    Finding(
                        "ERROR",
                        "COMPATIBILITY_TOO_LONG",
                        dir_name,
                        "SKILL.md",
                        f"`compatibility` is {len(compat.strip())} chars (spec max {MAX_COMPATIBILITY_LEN}).",
                        1,
                    )
                )

        # Validate optional `license` and `allowed-tools`
        if "license" in meta:
            lic = meta["license"]
            if not isinstance(lic, str) or not lic.strip():
                findings.append(
                    Finding("ERROR", "INVALID_LICENSE", dir_name, "SKILL.md", "`license` must be a non-empty string.", 1)
                )

        if "allowed-tools" in meta:
            at = meta["allowed-tools"]
            if not isinstance(at, str) or not at.strip():
                findings.append(
                    Finding(
                        "ERROR",
                        "INVALID_ALLOWED_TOOLS",
                        dir_name,
                        "SKILL.md",
                        "`allowed-tools` must be a non-empty space-separated string.",
                        1,
                    )
                )

        # Validate optional `metadata`
        if "metadata" in meta:
            md_map = meta["metadata"]
            if not isinstance(md_map, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in md_map.items()):
                findings.append(
                    Finding("ERROR", "INVALID_METADATA", dir_name, "SKILL.md", "`metadata` must be a string-to-string mapping.", 1)
                )

    # Size & progressive disclosure checks
    if len(all_lines) > MAX_SKILL_BODY_LINES:
        findings.append(
            Finding(
                "WARN",
                "SKILL_MD_TOO_LONG",
                dir_name,
                "SKILL.md",
                f"`SKILL.md` is {len(all_lines)} lines (recommended <= {MAX_SKILL_BODY_LINES}); move details to `references/`.",
            )
        )
    if est_tokens > 5000:
        findings.append(
            Finding(
                "WARN",
                "SKILL_MD_HIGH_TOKENS",
                dir_name,
                "SKILL.md",
                f"`SKILL.md` is ~{est_tokens:,} tokens (recommended < 5,000).",
            )
        )

    # Hygiene and link checks on SKILL.md
    check_text_hygiene(skill_md, skill_dir, dir_name, findings)
    referenced_paths = check_markdown_links(skill_md, skill_dir, dir_name, findings)

    # Also treat plain relative text mentions (`scripts/foo.py`, `references/bar.md`, `assets/baz`) in SKILL.md as referenced.
    skill_text = content
    refs_dir = skill_dir / "references"
    assets_dir = skill_dir / "assets"
    scripts_dir = skill_dir / "scripts"

    ref_files = sorted(p for p in refs_dir.rglob("*") if p.is_file() and not _is_ignored_artifact(p)) if refs_dir.is_dir() else []
    asset_files = sorted(p for p in assets_dir.rglob("*") if p.is_file() and not _is_ignored_artifact(p)) if assets_dir.is_dir() else []
    script_files = sorted(p for p in scripts_dir.rglob("*") if p.is_file() and not _is_ignored_artifact(p)) if scripts_dir.is_dir() else []

    for rf in ref_files:
        rel = rf.relative_to(skill_dir).as_posix()
        if rf.resolve() not in referenced_paths and rel not in skill_text:
            findings.append(
                Finding("WARN", "UNREFERENCED_RESOURCE", dir_name, rel, f"`{rel}` is not referenced from `SKILL.md`.")
            )
        if rf.suffix.lower() == ".md":
            check_text_hygiene(rf, skill_dir, dir_name, findings)
            check_markdown_links(rf, skill_dir, dir_name, findings)
            rf_lines = rf.read_text(encoding="utf-8", errors="replace").splitlines()
            if len(rf_lines) > REF_TOC_LINE_THRESHOLD:
                head = "\n".join(rf_lines[:30])
                if not re.search(r"^##\s+(?:Contents|Table of Contents)\b", head, re.IGNORECASE | re.MULTILINE):
                    findings.append(
                        Finding(
                            "WARN",
                            "MISSING_REFERENCE_TOC",
                            dir_name,
                            rel,
                            f"Reference doc has {len(rf_lines)} lines (>{REF_TOC_LINE_THRESHOLD}) without a `## Contents` TOC near the top.",
                        )
                    )

    for af in asset_files:
        rel = af.relative_to(skill_dir).as_posix()
        if af.resolve() not in referenced_paths and rel not in skill_text:
            findings.append(
                Finding("WARN", "UNREFERENCED_RESOURCE", dir_name, rel, f"`{rel}` is not referenced from `SKILL.md`.")
            )
        if af.suffix.lower() in {".md", ".yml", ".yaml", ".sh", ".json", ".toml", ".txt"}:
            check_text_hygiene(af, skill_dir, dir_name, findings, check_skill_dir_placeholder=False)

    for sf in script_files:
        rel = sf.relative_to(skill_dir).as_posix()
        if sf.resolve() not in referenced_paths and rel not in skill_text:
            findings.append(
                Finding("WARN", "UNREFERENCED_RESOURCE", dir_name, rel, f"`{rel}` is not referenced from `SKILL.md`.")
            )
        if sf.suffix.lower() in {".py", ".sh"} and not os.access(sf, os.X_OK):
            findings.append(
                Finding("WARN", "SCRIPT_NOT_EXECUTABLE", dir_name, rel, f"Bundled script `{rel}` is missing executable permission (+x).")
            )
        if sf.suffix.lower() in {".py", ".sh", ".bash", ".js", ".ts", ".rb"}:
            check_text_hygiene(sf, skill_dir, dir_name, findings, check_skill_dir_placeholder=False)

    summary = SkillSummary(
        skill=dir_name,
        path=str(skill_dir),
        name=parsed_name,
        description_chars=desc_len,
        skill_md_lines=len(all_lines),
        skill_md_est_tokens=est_tokens,
        references=len(ref_files),
        assets=len(asset_files),
        scripts=len(script_files),
    )
    return summary, findings


def discover_skill_dirs(targets: list[Path]) -> list[Path]:
    dirs: list[Path] = []
    seen: set[Path] = set()

    def add(candidate: Path) -> None:
        resolved = candidate.resolve()
        if resolved not in seen:
            seen.add(resolved)
            dirs.append(resolved)

    for t in targets:
        t = t.resolve()
        if (t / "SKILL.md").is_file() or (t / "skill.md").is_file():
            add(t)
        elif t.is_dir():
            for child in sorted(t.iterdir()):
                if child.is_dir() and not child.name.startswith("."):
                    if (child / "SKILL.md").is_file() or (child / "skill.md").is_file():
                        add(child)
    return dirs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate Agent Skills directories against the agentskills.io specification and best practices.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exit codes:\n"
            "  0  All skills valid (no errors; warnings allowed unless --strict)\n"
            "  1  Validation errors found (or warnings found with --strict)\n"
            "  2  Invalid CLI usage or no skill directories found\n\n"
            "Examples:\n"
            "  python3 scripts/validate_skills.py .\n"
            "  python3 scripts/validate_skills.py --strict .\n"
            "  python3 scripts/validate_skills.py --json agents-md cli-app"
        ),
    )
    parser.add_argument(
        "paths",
        nargs="*",
        default=["."],
        help="Repository root or specific skill directory paths (default: .)",
    )
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 on warnings as well as errors")
    parser.add_argument("--json", action="store_true", help="Emit strict JSON output")
    args = parser.parse_args(argv)

    raw_paths = [Path(p) for p in args.paths]
    for p in raw_paths:
        if not p.exists():
            print(f"Error: path does not exist: {p}", file=sys.stderr)
            return 2

    skill_dirs = discover_skill_dirs(raw_paths)
    if not skill_dirs:
        print("Error: no skill directories containing SKILL.md found.", file=sys.stderr)
        return 2

    summaries: list[SkillSummary] = []
    all_findings: list[Finding] = []
    for sd in skill_dirs:
        s, f = validate_skill(sd)
        summaries.append(s)
        all_findings.extend(f)

    errors = [f for f in all_findings if f.severity == "ERROR"]
    warns = [f for f in all_findings if f.severity == "WARN"]
    infos = [f for f in all_findings if f.severity == "INFO"]

    if args.json:
        payload = {
            "skills": [asdict(s) for s in summaries],
            "counts": {"error": len(errors), "warn": len(warns), "info": len(infos)},
            "findings": [asdict(f) for f in all_findings],
        }
        print(json.dumps(payload, indent=2, allow_nan=False))
    else:
        print(f"Validated {len(summaries)} skill(s):")
        for s in summaries:
            print(
                f"  - {s.skill}: {s.skill_md_lines} lines (~{s.skill_md_est_tokens:,} tok), "
                f"desc {s.description_chars} chars, "
                f"{s.references} ref(s), {s.assets} asset(s), {s.scripts} script(s)"
            )
        if not all_findings:
            print("\nOK: zero findings.")
        else:
            print("\nFindings:")
            for f in all_findings:
                loc = f"{f.skill}/{f.file}:{f.line}" if f.line else f"{f.skill}/{f.file}"
                print(f"  [{f.severity}] {f.code} ({loc}): {f.message}")
            print(f"\nSummary: {len(errors)} error(s), {len(warns)} warning(s), {len(infos)} info(s)")

    if errors:
        return 1
    if args.strict and warns:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
