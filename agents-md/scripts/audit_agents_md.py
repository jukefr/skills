#!/usr/bin/env python3
"""Audit AGENTS.md (bare-minimum 25-line cap), sibling files, and project-local skills.

Zero-dependency Python 3 script used by the `agents-md` skill.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "target",
    "dist",
    "build",
    "out",
    "coverage",
    ".next",
    ".nuxt",
    ".svelte-kit",
    ".turbo",
    ".parcel-cache",
    ".cache",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".nox",
    "vendor",
    ".cargo",
    ".terraform",
    ".direnv",
    ".idea",
    ".vscode",
}

INSTRUCTION_NAMES_LOWER = {
    "agents.md",
    "agents.override.md",
    "claude.md",
    "claude.local.md",
    "gemini.md",
    ".cursorrules",
}

CANONICAL_NAMES = {
    "agents.md": "AGENTS.md",
    "agents.override.md": "AGENTS.override.md",
    "claude.md": "CLAUDE.md",
    "claude.local.md": "CLAUDE.local.md",
    "gemini.md": "GEMINI.md",
    ".cursorrules": ".cursorrules",
}

SKILL_ROOT_DIRS = (
    (".agents", "skills"),
    (".agent", "skills"),
    (".claude", "skills"),
)

EXTRACT_HEADING_KEYWORDS = (
    "deploy",
    "deployment",
    "release",
    "migration",
    "migrations",
    "database",
    "schema",
    "architecture",
    "overview",
    "directory",
    "structure",
    "layout",
    "debug",
    "debugging",
    "troubleshoot",
    "workflow",
    "workflows",
    "runbook",
    "playbook",
    "style guide",
    "coding style",
    "formatting",
    "conventions",
    "adding a",
    "creating a",
    "onboarding",
    "contributing",
    "frontend",
    "backend",
    "api design",
    "ui ",
    "styling",
    "authentication",
    "auth ",
    "billing",
    "observability",
    "monitoring",
    "security review",
    "pr review",
    "commit",
    "git workflow",
)

EPHEMERAL_PATH_PREFIXES = (
    ".env",
    "dist/",
    "build/",
    "target/",
    "out/",
    "coverage/",
    "node_modules/",
    ".venv/",
    "venv/",
    "__pycache__/",
    "tmp/",
    ".cache/",
)

PLACEHOLDER_PATH_PARTS = (
    "path/to/",
    "your-",
    "example/",
    "foo/",
    "bar/",
    "<",
    ">",
    "{",
    "}",
    "*",
    "?",
    "...",
)

COMMON_NON_PATHS = {
    "text/plain",
    "text/html",
    "text/css",
    "text/csv",
    "text/markdown",
    "application/json",
    "application/xml",
    "application/octet-stream",
    "application/x-www-form-urlencoded",
    "multipart/form-data",
    "image/png",
    "image/jpeg",
    "image/svg+xml",
    "image/webp",
    "image/gif",
    "audio/mpeg",
    "video/mp4",
    "utf-8/utf-16",
    "true/false",
    "yes/no",
    "on/off",
    "and/or",
    "read/write",
    "input/output",
    "client/server",
    "build/test",
    "lint/test",
    "dev/prod",
    "os/arch",
    "x86_64/arm64",
    "amd64/arm64",
    "linux/amd64",
    "linux/arm64",
    "ci/cd",
    "ui/ux",
    "a/b",
}

FILE_EXTENSIONS = {
    ".c",
    ".cc",
    ".cfg",
    ".cjs",
    ".cmake",
    ".conf",
    ".cpp",
    ".cs",
    ".css",
    ".dart",
    ".editorconfig",
    ".env",
    ".ex",
    ".exs",
    ".go",
    ".gql",
    ".gradle",
    ".graphql",
    ".h",
    ".hpp",
    ".html",
    ".ini",
    ".java",
    ".js",
    ".json",
    ".jsonc",
    ".jsx",
    ".kt",
    ".kts",
    ".lock",
    ".lua",
    ".md",
    ".mjs",
    ".nix",
    ".php",
    ".prisma",
    ".proto",
    ".py",
    ".qml",
    ".rb",
    ".rs",
    ".scss",
    ".sh",
    ".sql",
    ".svelte",
    ".swift",
    ".toml",
    ".ts",
    ".tsx",
    ".txt",
    ".vue",
    ".xml",
    ".yaml",
    ".yml",
    ".zig",
    ".zsh",
}

KNOWN_FILENAMES = {
    "Makefile",
    "GNUmakefile",
    "Dockerfile",
    "Containerfile",
    "Justfile",
    "justfile",
    ".justfile",
    "Taskfile.yml",
    "Taskfile.yaml",
    "Cargo.toml",
    "package.json",
    "pyproject.toml",
    "go.mod",
    "Gemfile",
    "Rakefile",
    "CMakeLists.txt",
    "flake.nix",
    "README.md",
    "CONTRIBUTING.md",
    "CHANGELOG.md",
    "LICENSE",
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
}

DRIFT_TRIGGER_BASENAMES = {
    "package.json",
    "pnpm-workspace.yaml",
    "pnpm-lock.yaml",
    "package-lock.json",
    "yarn.lock",
    "bun.lock",
    "bun.lockb",
    "Cargo.toml",
    "pyproject.toml",
    "setup.cfg",
    "setup.py",
    "uv.lock",
    "poetry.lock",
    "go.mod",
    "Gemfile",
    "composer.json",
    "mix.exs",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "settings.gradle",
    "settings.gradle.kts",
    "CMakeLists.txt",
    "Makefile",
    "GNUmakefile",
    "justfile",
    "Justfile",
    ".justfile",
    "Taskfile.yml",
    "Taskfile.yaml",
    "flake.nix",
    "mise.toml",
    ".tool-versions",
    "Dockerfile",
    "Containerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "compose.yml",
    "compose.yaml",
    "tsconfig.json",
    "biome.json",
    "biome.jsonc",
    "ruff.toml",
    ".ruff.toml",
    "rustfmt.toml",
    "clippy.toml",
    ".pre-commit-config.yaml",
    ".gitlab-ci.yml",
    "turbo.json",
    "nx.json",
}

DRIFT_TRIGGER_PREFIXES = (
    ".github/workflows/",
    ".circleci/",
)

SECRET_PATTERNS = [
    ("GitHub personal access token", re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("AWS access key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Stripe live secret key", re.compile(r"\bsk_live_[A-Za-z0-9]{16,}\b")),
    ("OpenAI-style API key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b")),
    ("Private key block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
]

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ALLOWED_SKILL_FIELDS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}
MAX_SKILL_NAME_LENGTH = 64
MAX_SKILL_DESCRIPTION_LENGTH = 1024
MAX_SKILL_COMPATIBILITY_LENGTH = 500
XML_TAG_RE = re.compile(r"<[A-Za-z/][^>]*>")
PERSONAL_PATH_RE = re.compile(r"(?:^|[\s(`'\"])(/(?:Users|home)/[A-Za-z0-9._-]+/[^\s`'\" )]+)")
CURL_PIPE_SH_RE = re.compile(r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z|da|k)?sh\b")
NO_VERIFY_RE = re.compile(r"\bgit\s+(?:commit|push)\b[^\n]*--no-verify\b")
UNFINISHED_MARKER_RE = re.compile(r"\b(?:TODO|FIXME|TBD)\s*:|\[\s*(?:TODO|FILL IN|INSERT HERE)\s*\]", re.IGNORECASE)
MD_LINK_RE = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
AT_INCLUDE_RE = re.compile(r"^\s*@([A-Za-z0-9_./-]+\.(?:md|txt|json|ya?ml|toml))\s*$")
AT_MD_INCLUDE_RE = re.compile(r"@\[[^\]]*\]\(([^)\s]+)\)")
NPM_RUN_RE = re.compile(r"\b(?:npm|pnpm|yarn|bun)\s+run\s+([A-Za-z0-9:._-]+)")
MAKE_CMD_RE = re.compile(r"(?:^|[;&|]\s*|\s)make(?:\s+-[A-Za-z0-9]+)*\s+([A-Za-z0-9_.-]+)")
JUST_CMD_RE = re.compile(r"(?:^|[;&|]\s*|\s)just(?:\s+-[A-Za-z0-9]+)*\s+([A-Za-z0-9_-]+)")


@dataclass
class Finding:
    severity: str  # ERROR, WARN, INFO
    code: str
    file: str
    message: str
    line: int | None = None


@dataclass
class DriftInfo:
    last_commit: str | None = None
    last_date: str | None = None
    last_subject: str | None = None
    commits_since: int = 0
    changed_manifests: list[str] = field(default_factory=list)
    uncommitted_manifests: list[str] = field(default_factory=list)


@dataclass
class FileReport:
    path: str
    kind: str
    is_symlink: bool = False
    symlink_target: str | None = None
    resolved_path: str | None = None
    lines: int = 0
    bytes: int = 0
    est_tokens: int = 0
    has_frontmatter: bool = False
    has_commands: bool = False
    drift: DriftInfo | None = None


@dataclass
class SkillReport:
    path: str
    dir_name: str
    name: str | None = None
    has_description: bool = False
    lines: int = 0
    bytes: int = 0
    is_symlink: bool = False
    symlink_target: str | None = None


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
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def discover_files(root: Path) -> tuple[list[Path], list[Path]]:
    """Return (instruction_files, local_skill_files)."""
    instructions: list[Path] = []
    local_skills: list[Path] = []
    allowed_dotdirs = {".github", ".agents", ".agent", ".claude"}

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        cur = Path(dirpath)
        rel_dir = cur.relative_to(root)
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS and not (d.startswith(".") and d not in allowed_dotdirs)
        )

        # Detect local skill directories: <scope>/.agents/skills/<skill>/SKILL.md
        parts = rel_dir.parts
        if len(parts) >= 3 and parts[-3:-1] in SKILL_ROOT_DIRS:
            for fname in sorted(filenames):
                if fname.lower() == "skill.md":
                    local_skills.append(cur / fname)
            continue

        # Detect broken `.claude/skills` or `.agents/skills` symlink itself
        if len(parts) >= 1 and parts[-1] in {".agents", ".agent", ".claude"}:
            skills_entry = cur / "skills"
            if skills_entry.is_symlink() and not skills_entry.exists():
                local_skills.append(skills_entry / "SKILL.md")

        # Also catch symlinked skill directories (including broken ones) inside .agents/skills or .claude/skills
        if len(parts) >= 2 and parts[-2:] in SKILL_ROOT_DIRS:
            for entry in sorted(cur.iterdir()):
                if entry.is_symlink():
                    cand = entry / "SKILL.md"
                    if not entry.exists() or cand.exists():
                        local_skills.append(cand)

        for fname in sorted(filenames):
            lower = fname.lower()
            full = cur / fname
            if lower in INSTRUCTION_NAMES_LOWER:
                instructions.append(full)
            elif rel_dir == Path(".github") and lower == "copilot-instructions.md":
                instructions.append(full)

    # Deduplicate while preserving deterministic order
    seen_skills: set[Path] = set()
    unique_skills: list[Path] = []
    for sp in sorted(local_skills):
        if sp not in seen_skills:
            seen_skills.add(sp)
            unique_skills.append(sp)

    return instructions, unique_skills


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


def parse_yaml_frontmatter(raw_lines: list[str]) -> tuple[dict[str, str] | None, int]:
    """Parse minimal key/value YAML frontmatter (name, description). Returns (fields, end_line)."""
    if not raw_lines or raw_lines[0].strip() != "---":
        return None, 0
    end_idx = None
    for i in range(1, min(len(raw_lines), 80)):
        if raw_lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None, 0

    fields: dict[str, str] = {}
    current_key: str | None = None
    current_vals: list[str] = []

    def flush() -> None:
        nonlocal current_key, current_vals
        if current_key is not None:
            fields[current_key] = " ".join(v.strip() for v in current_vals if v.strip()).strip()
        current_key = None
        current_vals = []

    for line in raw_lines[1:end_idx]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] not in (" ", "\t") and ":" in line:
            flush()
            key, val = line.split(":", 1)
            current_key = key.strip()
            val = val.strip()
            if val in {">", ">-", ">+", "|", "|-", "|+"}:
                current_vals = []
            else:
                if len(val) >= 2 and (
                    (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'"))
                ):
                    val = val[1:-1]
                current_vals = [val]
        elif current_key is not None:
            current_vals.append(line.strip())
    flush()
    return fields, end_idx + 1


def is_import_shim(content: str, target_name: str = "AGENTS.md") -> bool:
    non_empty = [ln.strip() for ln in content.splitlines() if ln.strip()]
    if not non_empty or len(non_empty) > 6:
        return False
    joined = "\n".join(non_empty)
    return bool(
        re.search(rf"@{re.escape(target_name)}\b", joined)
        or re.search(rf"@\[[^\]]*\]\(\.?/?{re.escape(target_name)}\)", joined)
        or (len(non_empty) <= 3 and target_name in joined and ("see " in joined.lower() or "read " in joined.lower()))
    )


def strip_line_range(token: str) -> str:
    return re.sub(r":\d+(?:-\d+)?$", "", token)


def looks_like_repo_path(token: str, top_dirs: set[str]) -> bool:
    cleaned = strip_line_range(token.strip())
    if not cleaned or len(cleaned) > 160:
        return False
    if any(ch in cleaned for ch in (" ", "\t", "|", "&", ";", "$", "=", "(", ")", "'", '"', ",", "~", ":")):
        return False
    if "://" in cleaned or cleaned.startswith(("/", "-", "@")):
        return False
    lower = cleaned.lower()
    if lower in COMMON_NON_PATHS:
        return False
    if any(part in lower for part in PLACEHOLDER_PATH_PARTS):
        return False
    if any(lower.startswith(prefix) for prefix in EPHEMERAL_PATH_PREFIXES):
        return False
    if cleaned.startswith(("./", "../")):
        return True
    if cleaned in KNOWN_FILENAMES:
        return True
    if "/" in cleaned:
        first = cleaned.split("/", 1)[0]
        if first in top_dirs:
            return True
        if cleaned.endswith("/") and first in {
            "src",
            "lib",
            "app",
            "apps",
            "packages",
            "crates",
            "cmd",
            "internal",
            "pkg",
            "tests",
            "test",
            "docs",
            "scripts",
            ".github",
            ".agents",
            "config",
            "services",
            "modules",
            "migrations",
            "prisma",
            "assets",
            "references",
        }:
            return True
        ext = Path(cleaned.rstrip("/")).suffix.lower()
        if ext in FILE_EXTENSIONS and not cleaned.startswith("."):
            return True
    return False


def line_mentions_uncreated_output(line: str, token: str) -> bool:
    lower = line.lower()
    cues = (
        "never commit",
        "do not commit",
        "don't commit",
        "gitignored",
        "generated at runtime",
        "generated by",
        "generated with",
        "regenerate",
        "codegen",
        "created at runtime",
        "output to",
        "writes to",
        "saved to",
        "example:",
        "e.g.",
        "for example",
    )
    if any(cue in lower for cue in cues):
        return True
    if re.search(rf"(?:touch|mkdir|cp|mv|rm|cat|echo)\s+.*{re.escape(token)}", line):
        return True
    return False


def resolve_reference(raw: str, file_dir: Path, root: Path) -> bool:
    cleaned = strip_line_range(raw.split("#", 1)[0].split("?", 1)[0].strip())
    if not cleaned:
        return True
    for cand in (file_dir / cleaned, root / cleaned):
        try:
            if cand.exists():
                return True
        except OSError:
            continue
    return False


def load_package_scripts(directory: Path) -> set[str] | None:
    pkg = directory / "package.json"
    if not pkg.is_file():
        return None
    try:
        data = json.loads(pkg.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    scripts = data.get("scripts")
    if isinstance(scripts, dict):
        return {str(k) for k in scripts.keys()}
    return set()


def load_make_targets(directory: Path) -> set[str] | None:
    for name in ("Makefile", "GNUmakefile"):
        mf = directory / name
        if mf.is_file():
            try:
                text = mf.read_text(encoding="utf-8", errors="replace")
            except OSError:
                return None
            targets: set[str] = set()
            for line in text.splitlines():
                m = re.match(r"^([A-Za-z0-9_.-]+(?:\s+[A-Za-z0-9_.-]+)*)\s*:(?![:=])", line)
                if m and not line.startswith("."):
                    for t in m.group(1).split():
                        if "%" not in t:
                            targets.add(t)
            return targets
    return None


def load_just_recipes(directory: Path) -> set[str] | None:
    for name in ("justfile", "Justfile", ".justfile"):
        jf = directory / name
        if jf.is_file():
            try:
                text = jf.read_text(encoding="utf-8", errors="replace")
            except OSError:
                return None
            recipes: set[str] = set()
            for line in text.splitlines():
                if line.startswith((" ", "\t", "#")):
                    continue
                m = re.match(r"^@?([A-Za-z0-9_-]+)(?:\s+[^:=]*)?:(?!=)", line)
                if m:
                    name_candidate = m.group(1)
                    if name_candidate not in {"set", "alias", "export", "import", "mod"}:
                        recipes.add(name_candidate)
                alias_m = re.match(r"^alias\s+([A-Za-z0-9_-]+)\s*:=", line)
                if alias_m:
                    recipes.add(alias_m.group(1))
            return recipes
    return None


def is_drift_trigger(rel_path: str) -> bool:
    base = Path(rel_path).name
    if base in DRIFT_TRIGGER_BASENAMES:
        return True
    return any(rel_path.startswith(prefix) for prefix in DRIFT_TRIGGER_PREFIXES)


def compute_git_drift(file_path: Path, root: Path) -> DriftInfo | None:
    git_top_str = run_git(["rev-parse", "--show-toplevel"], root)
    git_top = Path(git_top_str).resolve() if git_top_str else root
    rel_git = rel_posix(file_path.resolve(), git_top)
    last_meta = run_git(["log", "-n", "1", "--format=%H\t%cs\t%s", "--", rel_git], git_top)
    if not last_meta:
        return None
    parts = last_meta.split("\t", 2)
    commit_hash = parts[0]
    commit_date = parts[1] if len(parts) > 1 else None
    commit_subject = parts[2] if len(parts) > 2 else None

    scope_dir = rel_posix(file_path.resolve().parent, git_top)
    scope_args = ["--", "."] if scope_dir in {"", "."} else ["--", scope_dir]

    count_out = run_git(["rev-list", "--count", f"{commit_hash}..HEAD", *scope_args], git_top)
    commits_since = int(count_out) if count_out and count_out.isdigit() else 0

    changed_manifests: set[str] = set()
    if commits_since > 0:
        diff_out = run_git(["diff", "--name-only", f"{commit_hash}..HEAD", *scope_args], git_top)
        if diff_out:
            for changed in diff_out.splitlines():
                changed = changed.strip()
                if changed and is_drift_trigger(changed):
                    changed_manifests.add(changed)

    uncommitted_manifests: set[str] = set()
    status_out = run_git(["status", "--porcelain", "-uall", *scope_args], git_top)
    if status_out:
        agents_modified = False
        candidate_dirty: set[str] = set()
        for line in status_out.splitlines():
            if len(line) < 4:
                continue
            path_part = line[3:].strip()
            if " -> " in path_part:
                path_part = path_part.split(" -> ", 1)[1].strip()
            if path_part == rel_git:
                agents_modified = True
            elif is_drift_trigger(path_part):
                candidate_dirty.add(path_part)
        if not agents_modified:
            uncommitted_manifests = candidate_dirty

    return DriftInfo(
        last_commit=commit_hash[:10],
        last_date=commit_date,
        last_subject=commit_subject,
        commits_since=commits_since,
        changed_manifests=sorted(changed_manifests),
        uncommitted_manifests=sorted(uncommitted_manifests),
    )


def detect_skill_extraction_candidates(
    rel: str,
    parsed: list[tuple[int, str, bool, str]],
    has_local_skills: bool,
    findings: list[Finding],
) -> None:
    """Flag sections inside AGENTS.md that belong in project-local skills instead."""
    sections: list[tuple[int, str, list[tuple[int, str]]]] = []
    cur_start: int | None = None
    cur_heading = ""
    cur_lines: list[tuple[int, str]] = []

    for ln_no, text, in_fence, _ in parsed:
        if not in_fence:
            hm = re.match(r"^(#{2,3})\s+(.+?)\s*$", text)
            if hm:
                if cur_start is not None:
                    sections.append((cur_start, cur_heading, cur_lines))
                cur_start = ln_no
                cur_heading = hm.group(2).strip()
                cur_lines = []
                continue
        if cur_start is not None:
            cur_lines.append((ln_no, text))

    if cur_start is not None:
        sections.append((cur_start, cur_heading, cur_lines))

    for start_ln, heading, body in sections:
        h_lower = heading.lower()
        non_empty_body = [ln for _, ln in body if ln.strip()]
        numbered_steps = [ln for _, ln in body if re.match(r"^\s*\d+\.\s+", ln)]

        if has_local_skills and ("skill" in h_lower or ".agents/skills" in "\n".join(non_empty_body)):
            findings.append(
                Finding(
                    "INFO",
                    "REDUNDANT_SKILL_CATALOG",
                    rel,
                    f"Section `{heading}` catalogs local skills; `.agents/skills/` is auto-discovered by frontmatter and does not need lines in AGENTS.md.",
                    line=start_ln,
                )
            )
            continue

        matched_kw = next((kw for kw in EXTRACT_HEADING_KEYWORDS if kw in h_lower), None)
        if matched_kw and len(non_empty_body) >= 3:
            findings.append(
                Finding(
                    "WARN",
                    "EXTRACT_TO_LOCAL_SKILL",
                    rel,
                    f"Section `{heading}` ({len(non_empty_body)} lines) looks outside bare-minimum scope; consider extracting to `.agents/skills/<name>/SKILL.md`.",
                    line=start_ln,
                )
            )
        elif len(numbered_steps) >= 5 or len(non_empty_body) > 12:
            findings.append(
                Finding(
                    "WARN",
                    "EXTRACT_TO_LOCAL_SKILL",
                    rel,
                    f"Section `{heading}` ({len(non_empty_body)} lines, {len(numbered_steps)} numbered steps) is heavy for AGENTS.md; consider moving into a project-local skill.",
                    line=start_ln,
                )
            )


def check_shared_references_and_hygiene(
    file_path: Path,
    root: Path,
    rel: str,
    parsed: list[tuple[int, str, bool, str]],
    top_dirs: set[str],
    check_manifest_dir: Path,
    findings: list[Finding],
    check_long_code_limit: int = 12,
    skip_lines_le: int = 0,
) -> bool:
    """Shared path, command, secret, and hygiene checks. Returns True if runnable commands found."""
    pkg_scripts = load_package_scripts(check_manifest_dir)
    make_targets = load_make_targets(check_manifest_dir)
    just_recipes = load_just_recipes(check_manifest_dir)

    seen_broken_paths: set[str] = set()
    seen_missing_scripts: set[tuple[str, str]] = set()
    has_commands = False

    shell_langs = {"", "sh", "bash", "zsh", "shell", "console", "fish"}
    cmd_verbs = (
        "npm ",
        "pnpm ",
        "yarn ",
        "bun ",
        "cargo ",
        "pytest",
        "uv ",
        "python",
        "go ",
        "make ",
        "just ",
        "ruff ",
        "eslint",
        "biome",
        "tsc",
        "vitest",
        "jest",
        "nix ",
        "cmake ",
        "ctest",
        "gradle",
        "mvn ",
        "dotnet ",
        "mix ",
        "bundle ",
        "docker ",
        "podman ",
        "./",
    )

    fence_start: int | None = None
    fence_lines_count = 0
    fence_char = ""
    fence_len = 0

    for ln_no, text, in_fence, lang in parsed:
        if ln_no <= skip_lines_le:
            continue

        if in_fence:
            if fence_start is None:
                opened = _match_fence_open(text)
                fence_start = ln_no
                fence_lines_count = 0
                fence_char = opened[0] if opened else "`"
                fence_len = opened[1] if opened else 3
            elif _match_fence_close(text, fence_char, fence_len):
                if check_long_code_limit > 0 and fence_lines_count > check_long_code_limit:
                    findings.append(
                        Finding(
                            "WARN",
                            "LONG_CODE_BLOCK",
                            rel,
                            f"Fenced code block is {fence_lines_count} lines; point to a canonical file or move to a local skill/reference.",
                            line=fence_start,
                        )
                    )
                fence_start = None
                fence_lines_count = 0
                fence_char = ""
                fence_len = 0
            else:
                fence_lines_count += 1
        elif fence_start is not None:
            if check_long_code_limit > 0 and fence_lines_count > check_long_code_limit:
                findings.append(
                    Finding(
                        "WARN",
                        "LONG_CODE_BLOCK",
                        rel,
                        f"Fenced code block is {fence_lines_count} lines; point to a canonical file or move to a local skill/reference.",
                        line=fence_start,
                    )
                )
            fence_start = None
            fence_lines_count = 0
            fence_char = ""
            fence_len = 0

        for label, pat in SECRET_PATTERNS:
            if pat.search(text):
                findings.append(
                    Finding("ERROR", "POSSIBLE_SECRET", rel, f"Possible {label} found in file.", line=ln_no)
                )

        for pm in PERSONAL_PATH_RE.finditer(text):
            matched_path = pm.group(1)
            if not re.match(r"^/(?:Users|home)/(?:alice|bob|you|example|username|user_name|<[^>]+>)/", matched_path):
                findings.append(
                    Finding(
                        "WARN",
                        "PERSONAL_ABSOLUTE_PATH",
                        rel,
                        f"Hardcoded user path `{matched_path}` is not portable across machines; use repo-relative paths or `~/`.",
                        line=ln_no,
                    )
                )

        if CURL_PIPE_SH_RE.search(text):
            findings.append(
                Finding("WARN", "PIPE_TO_SHELL", rel, "Contains `curl/wget | sh` pattern; verify safety and prefer pinned/local commands.", line=ln_no)
            )
        if NO_VERIFY_RE.search(text) and "never" not in text.lower() and "do not" not in text.lower() and "don't" not in text.lower():
            findings.append(
                Finding("WARN", "NO_VERIFY_HOOK_BYPASS", rel, "Mentions `--no-verify` without prohibiting it; avoid instructing agents to bypass git hooks.", line=ln_no)
            )

        if not in_fence and UNFINISHED_MARKER_RE.search(text):
            findings.append(
                Finding("WARN", "UNFINISHED_PLACEHOLDER", rel, "Unfinished TODO/FIXME/TBD marker left in file.", line=ln_no)
            )

        cmd_candidates: list[str] = []
        if in_fence and lang in shell_langs:
            stripped = text.strip()
            if stripped and not stripped.startswith(("#", "```", "~~~")):
                cmd_candidates.append(stripped)
        elif not in_fence:
            for code_span in INLINE_CODE_RE.findall(text):
                cmd_candidates.append(code_span.strip())

        for cmd in cmd_candidates:
            lower_cmd = cmd.lower()
            if any(lower_cmd.startswith(v) for v in cmd_verbs):
                has_commands = True

            has_filter = bool(re.search(r"(?:--filter|-F|--workspace|-w|--prefix|-C)\s", cmd))
            if pkg_scripts is not None and not has_filter:
                for m in NPM_RUN_RE.finditer(cmd):
                    script = m.group(1)
                    if script not in pkg_scripts and ("npm", script) not in seen_missing_scripts:
                        seen_missing_scripts.add(("npm", script))
                        findings.append(
                            Finding(
                                "ERROR",
                                "MISSING_PACKAGE_SCRIPT",
                                rel,
                                f"Command references `{m.group(0)}`, but `{script}` is not in {rel_posix(check_manifest_dir / 'package.json', root)}.",
                                line=ln_no,
                            )
                        )

            if make_targets is not None and not re.search(r"\bmake\s+.*(?:-C|-f)\s", cmd):
                for m in MAKE_CMD_RE.finditer(cmd):
                    target = m.group(1)
                    if "=" in target or target.startswith("-"):
                        continue
                    if target not in make_targets and ("make", target) not in seen_missing_scripts:
                        seen_missing_scripts.add(("make", target))
                        findings.append(
                            Finding(
                                "ERROR",
                                "MISSING_MAKE_TARGET",
                                rel,
                                f"Command references `make {target}`, but target `{target}` was not found in Makefile.",
                                line=ln_no,
                            )
                        )

            if just_recipes is not None and not re.search(r"\bjust\s+.*(?:-d|--working-directory|-f|--justfile)\s", cmd):
                for m in JUST_CMD_RE.finditer(cmd):
                    recipe = m.group(1)
                    if recipe.startswith("-") or recipe in {"--list", "--summary"}:
                        continue
                    if recipe not in just_recipes and ("just", recipe) not in seen_missing_scripts:
                        seen_missing_scripts.add(("just", recipe))
                        findings.append(
                            Finding(
                                "ERROR",
                                "MISSING_JUST_RECIPE",
                                rel,
                                f"Command references `just {recipe}`, but recipe `{recipe}` was not found in justfile.",
                                line=ln_no,
                            )
                        )

        if in_fence:
            continue

        file_dir = file_path.parent
        text_no_inline_code = INLINE_CODE_RE.sub(" ", text)
        for _, target in MD_LINK_RE.findall(text_no_inline_code):
            if target.startswith(("http://", "https://", "mailto:", "#", "data:")):
                continue
            if not resolve_reference(target, file_dir, root):
                if target not in seen_broken_paths:
                    seen_broken_paths.add(target)
                    findings.append(
                        Finding("ERROR", "BROKEN_LINK", rel, f"Markdown link target `{target}` does not exist.", line=ln_no)
                    )

        am = AT_INCLUDE_RE.match(text)
        if am:
            inc = am.group(1)
            if not resolve_reference(inc, file_dir, root) and inc not in seen_broken_paths:
                seen_broken_paths.add(inc)
                findings.append(
                    Finding("ERROR", "BROKEN_INCLUDE", rel, f"Include target `@{inc}` does not exist.", line=ln_no)
                )
        for inc in AT_MD_INCLUDE_RE.findall(text):
            if not resolve_reference(inc, file_dir, root) and inc not in seen_broken_paths:
                seen_broken_paths.add(inc)
                findings.append(
                    Finding("ERROR", "BROKEN_INCLUDE", rel, f"Include target `{inc}` does not exist.", line=ln_no)
                )

        for token in INLINE_CODE_RE.findall(text):
            if not looks_like_repo_path(token, top_dirs):
                continue
            if line_mentions_uncreated_output(text, token):
                continue
            if not resolve_reference(token, file_dir, root):
                cleaned = strip_line_range(token)
                if cleaned not in seen_broken_paths:
                    seen_broken_paths.add(cleaned)
                    findings.append(
                        Finding("ERROR", "BROKEN_PATH_REF", rel, f"Referenced path `{token}` does not exist.", line=ln_no)
                    )

    if fence_start is not None and check_long_code_limit > 0 and fence_lines_count > check_long_code_limit:
        findings.append(
            Finding(
                "WARN",
                "LONG_CODE_BLOCK",
                rel,
                f"Fenced code block is {fence_lines_count} lines; point to a canonical file or move to a local skill/reference.",
                line=fence_start,
            )
        )

    return has_commands


def audit_instruction_content(
    file_path: Path,
    root: Path,
    content: str,
    report: FileReport,
    top_dirs: set[str],
    warn_lines: int,
    max_lines: int,
    max_bytes: int,
    has_local_skills: bool,
    findings: list[Finding],
) -> None:
    rel = report.path
    raw_lines = content.splitlines()
    report.lines = len(raw_lines)
    report.bytes = len(content.encode("utf-8"))
    report.est_tokens = max(1, round(report.bytes / 4)) if report.bytes else 0

    non_empty = [ln for ln in raw_lines if ln.strip()]
    if len(non_empty) < 3:
        findings.append(
            Finding("WARN", "EMPTY_OR_STUB", rel, f"Only {len(non_empty)} non-empty line(s); add core commands/invariants or remove stub.")
        )

    if report.bytes > max_bytes:
        findings.append(
            Finding(
                "ERROR",
                "BYTES_OVER_LIMIT",
                rel,
                f"{report.bytes:,} bytes exceeds {max_bytes:,}-byte truncation cap (Antigravity truncates at 24,000 bytes).",
            )
        )

    if report.lines > max_lines:
        findings.append(
            Finding(
                "ERROR",
                "LINES_OVER_LIMIT",
                rel,
                f"{report.lines} lines exceeds bare-minimum cap ({max_lines}); trim discoverable facts and move task/subsystem workflows into `.agents/skills/<name>/SKILL.md`.",
            )
        )
    elif report.lines > warn_lines:
        findings.append(
            Finding(
                "INFO",
                "LINES_APPROACHING_LIMIT",
                rel,
                f"{report.lines}/{max_lines} lines used; keep AGENTS.md bare minimum and offload new procedures to `.agents/skills/`.",
            )
        )

    fm, _ = parse_yaml_frontmatter(raw_lines)
    if fm is not None:
        report.has_frontmatter = True
        findings.append(
            Finding(
                "INFO",
                "YAML_FRONTMATTER",
                rel,
                "YAML frontmatter is non-standard in AGENTS.md and wastes lines of the 25-line budget; keep plain Markdown.",
                line=1,
            )
        )

    parsed = split_code_fences(raw_lines)

    tree_lines = [ln_no for ln_no, text, _, _ in parsed if ("├──" in text or "└──" in text)]
    if len(tree_lines) >= 3:
        findings.append(
            Finding(
                "WARN",
                "DIRECTORY_TREE_DUMP",
                rel,
                f"Detected ASCII directory tree ({len(tree_lines)} lines); trees rot quickly and agents can inspect files directly.",
                line=tree_lines[0],
            )
        )

    detect_skill_extraction_candidates(rel, parsed, has_local_skills, findings)

    has_commands = check_shared_references_and_hygiene(
        file_path=file_path,
        root=root,
        rel=rel,
        parsed=parsed,
        top_dirs=top_dirs,
        check_manifest_dir=file_path.parent,
        findings=findings,
        check_long_code_limit=10,
    )
    report.has_commands = has_commands
    if report.kind == "AGENTS.md" and file_path.parent == root and not has_commands:
        findings.append(
            Finding(
                "WARN",
                "NO_COMMANDS_FOUND",
                rel,
                "Root AGENTS.md has no recognized build/test/lint commands; front-load fast verification commands.",
            )
        )


def audit_local_skills(
    root: Path,
    skill_files: list[Path],
    top_dirs: set[str],
    findings: list[Finding],
) -> list[SkillReport]:
    reports: list[SkillReport] = []
    canonical_by_scope_and_name: dict[tuple[Path, str], Path] = {}

    for sp in skill_files:
        rel = rel_posix(sp, root)
        skill_dir = sp.parent
        dir_name = skill_dir.name
        # Scope root is the parent of `.agents` / `.claude`
        scope_root = skill_dir.parent.parent.parent
        tool_folder = skill_dir.parent.parent.name

        is_sym = skill_dir.is_symlink() or sp.is_symlink()
        sym_target = os.readlink(skill_dir) if skill_dir.is_symlink() else (os.readlink(sp) if sp.is_symlink() else None)

        srep = SkillReport(
            path=rel,
            dir_name=dir_name,
            is_symlink=is_sym,
            symlink_target=sym_target,
        )

        if is_sym and not sp.exists():
            findings.append(
                Finding("ERROR", "BROKEN_SYMLINK", rel, f"Skill symlink points to missing target `{sym_target}`.")
            )
            reports.append(srep)
            continue

        if tool_folder == ".agents":
            canonical_by_scope_and_name[(scope_root, dir_name)] = sp.resolve()
        elif tool_folder == ".claude":
            canon = canonical_by_scope_and_name.get((scope_root, dir_name))
            if canon is not None:
                if sp.resolve() == canon:
                    reports.append(srep)
                    continue
                findings.append(
                    Finding(
                        "WARN",
                        "DUPLICATE_LOCAL_SKILL",
                        rel,
                        f"Duplicate `.claude/skills/{dir_name}` alongside `.agents/skills/{dir_name}`; keep `.agents/skills/` canonical and symlink if needed.",
                    )
                )

        if sp.name != "SKILL.md":
            findings.append(
                Finding("WARN", "WRONG_SKILL_FILENAME_CASE", rel, f"Skill file `{sp.name}` should be named `SKILL.md`.")
            )

        try:
            content = sp.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            findings.append(Finding("ERROR", "UNREADABLE_FILE", rel, f"Could not read skill file: {exc}"))
            reports.append(srep)
            continue

        raw_lines = content.splitlines()
        srep.lines = len(raw_lines)
        srep.bytes = len(content.encode("utf-8"))

        fm, fm_end = parse_yaml_frontmatter(raw_lines)
        if fm is None:
            findings.append(
                Finding("ERROR", "SKILL_MISSING_FRONTMATTER", rel, "Project-local SKILL.md is missing YAML frontmatter (`name` and `description`).", line=1)
            )
        else:
            extra_fields = sorted(set(fm.keys()) - ALLOWED_SKILL_FIELDS)
            if extra_fields:
                findings.append(
                    Finding(
                        "WARN",
                        "SKILL_UNEXPECTED_FRONTMATTER_FIELD",
                        rel,
                        f"Unexpected frontmatter field(s): {', '.join(extra_fields)}. Standard fields are {', '.join(sorted(ALLOWED_SKILL_FIELDS))}.",
                        line=1,
                    )
                )

            name = fm.get("name", "").strip()
            desc = fm.get("description", "").strip()
            compat = fm.get("compatibility", "").strip()
            srep.name = name or None
            srep.has_description = bool(desc)
            if not name:
                findings.append(Finding("ERROR", "SKILL_MISSING_NAME", rel, "SKILL.md frontmatter is missing `name`.", line=1))
            else:
                if len(name) > MAX_SKILL_NAME_LENGTH:
                    findings.append(
                        Finding(
                            "ERROR",
                            "SKILL_NAME_TOO_LONG",
                            rel,
                            f"Skill name `{name}` is {len(name)} chars (spec max {MAX_SKILL_NAME_LENGTH}).",
                            line=2,
                        )
                    )
                if not SKILL_NAME_RE.match(name):
                    findings.append(
                        Finding("WARN", "SKILL_INVALID_NAME", rel, f"Skill name `{name}` should be lowercase and hyphenated.", line=2)
                    )
                if name != dir_name:
                    findings.append(
                        Finding("WARN", "SKILL_NAME_MISMATCH", rel, f"Frontmatter `name: {name}` does not match folder `{dir_name}`.", line=2)
                    )
            if not desc:
                findings.append(
                    Finding("ERROR", "SKILL_MISSING_DESCRIPTION", rel, "SKILL.md frontmatter is missing `description` (needed for progressive disclosure triggers).", line=1)
                )
            else:
                if len(desc) > MAX_SKILL_DESCRIPTION_LENGTH:
                    findings.append(
                        Finding(
                            "ERROR",
                            "SKILL_DESCRIPTION_TOO_LONG",
                            rel,
                            f"SKILL.md `description` is {len(desc)} chars (spec max {MAX_SKILL_DESCRIPTION_LENGTH}).",
                            line=1,
                        )
                    )
                elif len(desc) < 25:
                    findings.append(
                        Finding("WARN", "SKILL_VAGUE_DESCRIPTION", rel, "SKILL.md `description` is very short; clearly state what it covers and when to activate it.", line=1)
                    )
                if XML_TAG_RE.search(desc):
                    findings.append(
                        Finding("WARN", "SKILL_XML_IN_DESCRIPTION", rel, "Avoid XML tags in frontmatter `description`.", line=1)
                    )
                fm_block = "\n".join(raw_lines[1 : max(1, fm_end - 1)])
                if re.search(r"^description:\s*[>|][-+]?\s*$", fm_block, re.MULTILINE):
                    findings.append(
                        Finding(
                            "INFO",
                            "SKILL_MULTILINE_DESCRIPTION",
                            rel,
                            "Multiline YAML block scalar (`>-`/`|`) in `description` can fail in strict CLI skill parsers; prefer a single line.",
                            line=1,
                        )
                    )
            if compat and len(compat) > MAX_SKILL_COMPATIBILITY_LENGTH:
                findings.append(
                    Finding(
                        "ERROR",
                        "SKILL_COMPATIBILITY_TOO_LONG",
                        rel,
                        f"SKILL.md `compatibility` is {len(compat)} chars (spec max {MAX_SKILL_COMPATIBILITY_LENGTH}).",
                        line=1,
                    )
                )

        if srep.lines > 220:
            findings.append(
                Finding(
                    "WARN",
                    "SKILL_TOO_LONG",
                    rel,
                    f"Local SKILL.md is {srep.lines} lines; move bulky templates/docs into `{rel_posix(skill_dir / 'references', root)}/`.",
                )
            )

        parsed = split_code_fences(raw_lines)
        check_shared_references_and_hygiene(
            file_path=sp,
            root=root,
            rel=rel,
            parsed=parsed,
            top_dirs=top_dirs,
            check_manifest_dir=scope_root,
            findings=findings,
            check_long_code_limit=30,
            skip_lines_le=fm_end,
        )

        reports.append(srep)

    return reports


def check_directory_siblings(
    root: Path,
    by_dir: dict[Path, list[Path]],
    findings: list[Finding],
) -> None:
    for _, paths in sorted(by_dir.items()):
        by_lower = {p.name.lower(): p for p in paths}
        agents = by_lower.get("agents.md")
        for sibling_key in ("claude.md", "gemini.md"):
            sib = by_lower.get(sibling_key)
            if not sib or not agents:
                continue
            if sib.is_symlink():
                try:
                    if sib.resolve() == agents.resolve():
                        continue
                except OSError:
                    pass
            try:
                sib_text = sib.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if is_import_shim(sib_text, agents.name):
                continue
            findings.append(
                Finding(
                    "WARN",
                    "DUPLICATE_SIBLING_FILE",
                    rel_posix(sib, root),
                    f"Separate `{sib.name}` alongside `{agents.name}` in same directory risks drift; symlink `{sib.name} -> {agents.name}` or use an `@{agents.name}` shim.",
                )
            )


def audit_repo(
    root: Path,
    warn_lines: int = 20,
    max_lines: int = 25,
    max_bytes: int = 24000,
    use_git: bool = True,
) -> dict:
    files, skill_files = discover_files(root)
    findings: list[Finding] = []
    reports: list[FileReport] = []

    top_dirs = {p.name for p in root.iterdir() if p.is_dir() and p.name not in SKIP_DIRS}
    is_git_repo = use_git and (run_git(["rev-parse", "--is-inside-work-tree"], root) == "true")

    by_dir: dict[Path, list[Path]] = {}
    for p in files:
        by_dir.setdefault(p.parent, []).append(p)

    if not any(p.name.lower() == "agents.md" for p in files):
        findings.append(Finding("INFO", "NO_AGENTS_MD", ".", "No AGENTS.md found in repository."))

    check_directory_siblings(root, by_dir, findings)

    audited_realpaths: set[Path] = set()
    total_agents_tokens = 0
    has_local_skills = len(skill_files) > 0

    for p in files:
        rel = rel_posix(p, root)
        lower = p.name.lower()
        canonical = CANONICAL_NAMES.get(lower, p.name)
        report = FileReport(path=rel, kind=canonical)

        if lower in CANONICAL_NAMES and p.name != canonical:
            findings.append(
                Finding(
                    "WARN",
                    "WRONG_FILENAME_CASE",
                    rel,
                    f"Filename `{p.name}` should be `{canonical}` for case-sensitive filesystems and tool discovery.",
                )
            )

        if p.is_symlink():
            report.is_symlink = True
            report.symlink_target = os.readlink(p)
            if not p.exists():
                findings.append(
                    Finding("ERROR", "BROKEN_SYMLINK", rel, f"Symlink points to missing target `{report.symlink_target}`.")
                )
                reports.append(report)
                continue
            resolved = p.resolve()
            report.resolved_path = rel_posix(resolved, root)
            if resolved in audited_realpaths:
                reports.append(report)
                continue
            audited_realpaths.add(resolved)
        else:
            resolved = p.resolve()
            report.resolved_path = rel_posix(resolved, root)
            audited_realpaths.add(resolved)

        if lower in {"agents.override.md", "claude.local.md"} and is_git_repo:
            tracked = run_git(["ls-files", "--error-unmatch", rel], root)
            if tracked is not None:
                findings.append(
                    Finding(
                        "WARN",
                        "LOCAL_OVERRIDE_TRACKED",
                        rel,
                        f"`{p.name}` is tracked in git; local override files are usually gitignored.",
                    )
                )

        try:
            content = p.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            findings.append(Finding("ERROR", "UNREADABLE_FILE", rel, f"Could not read file: {exc}"))
            reports.append(report)
            continue

        if lower in {"claude.md", "gemini.md"} and is_import_shim(content):
            report.lines = len(content.splitlines())
            report.bytes = len(content.encode("utf-8"))
            report.est_tokens = max(1, round(report.bytes / 4)) if report.bytes else 0
            reports.append(report)
            continue

        audit_instruction_content(
            p, root, content, report, top_dirs, warn_lines, max_lines, max_bytes, has_local_skills, findings
        )

        if canonical == "AGENTS.md":
            total_agents_tokens += report.est_tokens
            if is_git_repo:
                drift = compute_git_drift(p, root)
                report.drift = drift
                if drift:
                    if drift.changed_manifests:
                        shown = ", ".join(drift.changed_manifests[:6])
                        extra = f" (+{len(drift.changed_manifests) - 6} more)" if len(drift.changed_manifests) > 6 else ""
                        findings.append(
                            Finding(
                                "WARN",
                                "POTENTIAL_DRIFT_COMMITS",
                                rel,
                                f"Build/CI/config files changed in {drift.commits_since} commit(s) since last update ({drift.last_date}): {shown}{extra}.",
                            )
                        )
                    if drift.uncommitted_manifests:
                        shown = ", ".join(drift.uncommitted_manifests[:6])
                        findings.append(
                            Finding(
                                "WARN",
                                "POTENTIAL_DRIFT_UNCOMMITTED",
                                rel,
                                f"Uncommitted changes to build/CI/config files without AGENTS.md update: {shown}.",
                            )
                        )

        reports.append(report)

    skill_reports = audit_local_skills(root, skill_files, top_dirs, findings)

    if total_agents_tokens > 4000:
        findings.append(
            Finding(
                "WARN",
                "HIGH_AGGREGATE_TOKEN_BUDGET",
                ".",
                f"Total AGENTS.md files sum to ~{total_agents_tokens:,} tokens; trim always-on rules and move task workflows to `.agents/skills/`.",
            )
        )

    counts = {
        "ERROR": sum(1 for f in findings if f.severity == "ERROR"),
        "WARN": sum(1 for f in findings if f.severity == "WARN"),
        "INFO": sum(1 for f in findings if f.severity == "INFO"),
    }

    return {
        "repo": str(root),
        "git_detected": is_git_repo,
        "limits": {
            "warn_lines": warn_lines,
            "max_lines": max_lines,
            "max_bytes": max_bytes,
        },
        "summary": {
            "instruction_files": len(reports),
            "local_skills": len(skill_reports),
            "total_agents_tokens_est": total_agents_tokens,
            "errors": counts["ERROR"],
            "warnings": counts["WARN"],
            "info": counts["INFO"],
        },
        "files": [asdict(r) for r in reports],
        "local_skills": [asdict(s) for s in skill_reports],
        "findings": [asdict(f) for f in findings],
    }


def format_human(result: dict) -> str:
    lines: list[str] = []
    summary = result["summary"]
    limits = result["limits"]
    lines.append(f"AGENTS.md Audit: {result['repo']} (cap: {limits['max_lines']} lines)")
    lines.append(
        f"Instruction files: {summary['instruction_files']} | Local skills: {summary['local_skills']} | "
        f"Est. AGENTS.md tokens: ~{summary['total_agents_tokens_est']:,} | "
        f"Errors: {summary['errors']} | Warnings: {summary['warnings']} | Info: {summary['info']}"
    )

    if result["files"]:
        lines.append("\nDiscovered instruction files:")
        for f in result["files"]:
            meta = f"{f['lines']}/{limits['max_lines']} lines, {f['bytes']:,} bytes (~{f['est_tokens']:,} tok)"
            if f["is_symlink"]:
                meta = f"symlink -> {f['symlink_target']}"
            drift_str = ""
            if f.get("drift"):
                d = f["drift"]
                drift_str = f" | last updated {d['last_date']} ({d['last_commit']}, {d['commits_since']} commits since)"
            lines.append(f"  - {f['path']} [{meta}]{drift_str}")

    if result["local_skills"]:
        lines.append("\nProject-local skills:")
        for s in result["local_skills"]:
            if s["is_symlink"]:
                lines.append(f"  - {s['path']} [symlink -> {s['symlink_target']}]")
            else:
                name_str = s["name"] or "<missing name>"
                lines.append(f"  - {s['path']} [name: {name_str}, {s['lines']} lines]")

    if result["findings"]:
        lines.append("\nFindings:")
        order = {"ERROR": 0, "WARN": 1, "INFO": 2}
        sorted_findings = sorted(result["findings"], key=lambda x: (order.get(x["severity"], 9), x["file"], x["line"] or 0))
        for item in sorted_findings:
            loc = f"{item['file']}:{item['line']}" if item.get("line") else item["file"]
            lines.append(f"  [{item['severity']}] {item['code']} ({loc}): {item['message']}")
    else:
        lines.append("\nNo issues found.")

    return "\n".join(lines)


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit AGENTS.md (bare-minimum 25-line cap), sibling files, and project-local skills.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exit codes:\n"
            "  0  Clean (no errors; warnings allowed unless --strict)\n"
            "  1  Audit errors found (or warnings found with --strict)\n"
            "  2  Invalid CLI usage or target path is not a directory\n\n"
            "Examples:\n"
            "  python3 scripts/audit_agents_md.py .\n"
            "  python3 scripts/audit_agents_md.py --strict --json /path/to/repo"
        ),
    )
    parser.add_argument("repo", nargs="?", default=".", help="Repository path to audit (default: current directory)")
    parser.add_argument("--warn-lines", type=int, default=20, help="Info threshold for AGENTS.md line count (default: 20)")
    parser.add_argument("--max-lines", type=int, default=25, help="Hard line cap for AGENTS.md (default: 25)")
    parser.add_argument("--max-bytes", type=int, default=24000, help="Error ceiling for byte size (default: 24000)")
    parser.add_argument("--no-git", action="store_true", help="Skip git-based drift checks")
    parser.add_argument("--json", action="store_true", help="Print structured JSON output")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 on warnings as well as errors")
    args = parser.parse_args(list(argv) if argv is not None else None)

    root = Path(args.repo).resolve()
    if not root.is_dir():
        print(f"Error: not a directory: {root}", file=sys.stderr)
        return 2

    result = audit_repo(
        root=root,
        warn_lines=args.warn_lines,
        max_lines=args.max_lines,
        max_bytes=args.max_bytes,
        use_git=not args.no_git,
    )

    if args.json:
        print(json.dumps(result, indent=2, allow_nan=False))
    else:
        print(format_human(result))

    if result["summary"]["errors"] > 0:
        return 1
    if args.strict and result["summary"]["warnings"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
