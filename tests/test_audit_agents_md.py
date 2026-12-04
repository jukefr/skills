from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "agents-md" / "scripts" / "audit_agents_md.py"


def run_audit(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class TestAuditAgentsMd(unittest.TestCase):
    def test_repo_agents_md_passes_strict(self) -> None:
        proc = run_audit("--strict", "--no-git", "--json", str(REPO_ROOT))
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["summary"]["errors"], 0)
        self.assertEqual(data["summary"]["warnings"], 0)

    def test_clean_repo_with_symlink_and_local_skill(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "package.json").write_text('{"scripts": {"test": "vitest", "lint": "eslint ."}}', encoding="utf-8")
            (root / "AGENTS.md").write_text(
                "# AGENTS.md\n\n## Commands\n- Test: `pnpm run test`\n- Lint: `pnpm run lint`\n",
                encoding="utf-8",
            )
            (root / "CLAUDE.md").symlink_to("AGENTS.md")
            skill_dir = root / ".agents" / "skills" / "db-migrations"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\n"
                "name: db-migrations\n"
                "description: Create and verify schema migrations. Use when modifying database tables or SQL files.\n"
                "---\n\n"
                "# DB Migrations\n\nRun `pnpm run test`.\n",
                encoding="utf-8",
            )

            proc = run_audit("--strict", "--no-git", "--json", str(root))
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
            data = json.loads(proc.stdout)
            self.assertEqual(data["summary"]["local_skills"], 1)
            self.assertEqual(data["summary"]["errors"], 0)
            self.assertEqual(data["summary"]["warnings"], 0)

    def test_catches_over_limit_broken_scripts_personal_path_and_eof_long_fence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "package.json").write_text('{"scripts": {"build": "tsc"}}', encoding="utf-8")
            (root / "Makefile").write_text("test:\n\t@echo ok\n", encoding="utf-8")
            lines = [
                "# AGENTS.md",
                "Run `npm run nope` and `make missing`.",
                "See [missing](./does-not-exist.md).",
                "Do not hardcode `/home/user/private/token.txt`.",
                "```sh",
                *[f"echo line {i}" for i in range(12)],
                "```",
            ]
            # Pad past 25 lines -> actually keep fence at EOF to specifically test EOF LONG_CODE_BLOCK!
            lines = ["# AGENTS.md", *[f"- rule {i}" for i in range(12)], *lines[1:]]
            (root / "AGENTS.md").write_text("\n".join(lines), encoding="utf-8")

            proc = run_audit("--strict", "--no-git", "--json", str(root))
            self.assertEqual(proc.returncode, 1)
            codes = {f["code"] for f in json.loads(proc.stdout)["findings"]}
            self.assertTrue(
                {
                    "LINES_OVER_LIMIT",
                    "MISSING_PACKAGE_SCRIPT",
                    "MISSING_MAKE_TARGET",
                    "BROKEN_LINK",
                    "PERSONAL_ABSOLUTE_PATH",
                    "LONG_CODE_BLOCK",
                }.issubset(codes),
                msg=f"Got codes: {codes}",
            )

    def test_local_skill_spec_checks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "AGENTS.md").write_text("# AGENTS.md\n\n- Check: `python3 -m unittest`\n", encoding="utf-8")
            skill_dir = root / ".agents" / "skills" / "bad-skill"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\n"
                f"name: {'a' * 65}\n"
                f"description: >-\n  {'d' * 1025} <tag>\n"
                f"compatibility: {'c' * 501}\n"
                "unknown_key: bad\n"
                "---\n\n# Body\n",
                encoding="utf-8",
            )
            proc = run_audit("--strict", "--no-git", "--json", str(root))
            self.assertEqual(proc.returncode, 1)
            codes = {f["code"] for f in json.loads(proc.stdout)["findings"]}
            self.assertTrue(
                {
                    "SKILL_UNEXPECTED_FRONTMATTER_FIELD",
                    "SKILL_NAME_TOO_LONG",
                    "SKILL_DESCRIPTION_TOO_LONG",
                    "SKILL_COMPATIBILITY_TOO_LONG",
                    "SKILL_XML_IN_DESCRIPTION",
                    "SKILL_MULTILINE_DESCRIPTION",
                }.issubset(codes),
                msg=f"Got codes: {codes}",
            )

    def test_inline_backticks_multiple_paths_and_block_scalar_plus(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "AGENTS.md").write_text(
                "# AGENTS.md\n\n"
                "- Test: `python3 -m unittest`\n"
                "- Example syntax `[label](not-a-real-file.md)` inside backticks.\n"
                "```inline``` is inline code, not a fence.\n"
                "- Replace `/home/alice/ok` with `/home/realperson/secret.txt`.\n",
                encoding="utf-8",
            )
            skill_dir = root / ".agents" / "skills" / "plus-scalar"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\n"
                "name: plus-scalar\n"
                "description: >+\n"
                "  short\n"
                "---\n\n# Plus Scalar\n\nRun `python3 -m unittest`.\n",
                encoding="utf-8",
            )

            proc = run_audit("--strict", "--no-git", "--json", str(root))
            self.assertEqual(proc.returncode, 1)
            data = json.loads(
                proc.stdout,
                parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"Non-RFC JSON: {c}")),
            )
            codes = {f["code"] for f in data["findings"]}
            self.assertIn("PERSONAL_ABSOLUTE_PATH", codes)
            self.assertNotIn("BROKEN_LINK", codes)
            # `>+` must be stripped so `short` triggers SKILL_VAGUE_DESCRIPTION instead of `>+ short` masking length.
            self.assertIn("SKILL_VAGUE_DESCRIPTION", codes)
            self.assertIn("SKILL_MULTILINE_DESCRIPTION", codes)


if __name__ == "__main__":
    unittest.main()
