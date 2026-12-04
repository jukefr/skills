from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "readme-md" / "scripts" / "audit_readme.py"


def run_audit(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class TestAuditReadme(unittest.TestCase):
    def test_repo_readme_passes_strict_offline(self) -> None:
        proc = run_audit("--strict", "--json", str(REPO_ROOT))
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["counts"]["error"], 0)
        self.assertEqual(data["counts"]["warn"], 0)

    def test_non_directory_path_returns_exit_2(self) -> None:
        proc = run_audit(str(REPO_ROOT / "README.md"))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("not a directory", proc.stderr.lower())

    def test_clean_readme_and_docs_reachability_and_angle_bracket_anchor(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "LICENSE").write_text("GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "config.md").write_text(
                "# Config\n\n## Template (`<name>`)\n\nDetails.\n\nSee [Template](#template-name).\n",
                encoding="utf-8",
            )
            (root / "README.md").write_text(
                "# demo\n\n"
                "A small command-line utility for local demos.\n\n"
                "![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)\n"
                "[![License](https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square)](https://github.com/jukefr/demo/blob/main/LICENSE)\n"
                "[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white)](https://ko-fi.com/cmoswipe)\n\n"
                "## Docs\n\n"
                "- [Configuration](./docs/config.md)\n\n"
                "## License\n\n"
                "GPL-3.0-or-later. See [LICENSE](./LICENSE).\n",
                encoding="utf-8",
            )
            proc = run_audit("--strict", "--json", str(root))
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)

    def test_detects_eof_tree_orphan_doc_personal_path_stale_url_and_badge_errors(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "LICENSE").write_text("GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "orphan.md").write_text("# Orphan\n", encoding="utf-8")
            body_lines = [
                "# demo",
                "",
                "Seamlessly delve into a vibrant workflow — using https://code.juke.fr/demo and /home/user/local.",
                "",
                "[![Stars](https://img.shields.io/github/stars/jukefr/demo?style=flat-square)](https://github.com/jukefr/demo)",
                "[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square)](https://ko-fi.com/cmoswipe)",
                "[![License](https://img.shields.io/badge/License-MIT-blue)](https://github.com/jukefr/demo/blob/main/LICENSE)",
                "",
                "## Notes",
                "",
                *[f"- line {i}" for i in range(80)],
                "",
                "```text",
                "root/",
                "├── a/",
                "├── b/",
                "├── c/",
                "├── d/",
                "├── e/",
                "└── f/",
                "```",
            ]
            (root / "README.md").write_text("\n".join(body_lines), encoding="utf-8")
            proc = run_audit("--strict", "--json", str(root))
            self.assertEqual(proc.returncode, 1)
            codes = {f["code"] for f in json.loads(proc.stdout)["findings"]}
            self.assertTrue(
                {
                    "ORPHAN_DOC",
                    "AI_TELL",
                    "PROSE_DASH",
                    "STALE_URL",
                    "PERSONAL_PATH",
                    "VANITY_BADGE",
                    "KOFI_NOT_LAST",
                    "BADGE_STYLE",
                    "LICENSE_MISMATCH",
                    "TREE_IN_README",
                }.issubset(codes),
                msg=f"Got codes: {codes}",
            )

    def test_starter_templates_in_docs_architecture_have_valid_four_backtick_fences(self) -> None:
        doc = (REPO_ROOT / "readme-md" / "references" / "docs-architecture.md").read_text(encoding="utf-8")
        templates = re.findall(r"````markdown\n(.*?)\n````", doc, flags=re.DOTALL)
        self.assertEqual(len(templates), 3, msg="Expected 3 starter templates wrapped in 4-backtick fences")
        for idx, tmpl in enumerate(templates, start=1):
            self.assertIn("style=flat-square", tmpl, msg=f"Template {idx} missing flat-square badge")
            self.assertIn("https://ko-fi.com/cmoswipe", tmpl, msg=f"Template {idx} missing Ko-fi badge")
            self.assertIn("## License", tmpl, msg=f"Template {idx} missing License section")

    def test_inline_triple_backticks_and_multiple_paths_on_same_line(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "LICENSE").write_text("GNU GENERAL PUBLIC LICENSE\nVersion 3, 29 June 2007\n", encoding="utf-8")
            (root / "README.md").write_text(
                "# demo\n\n"
                "A small tool replacing `/home/alice/ok` with `/home/realperson/leak`.\n\n"
                "![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)\n"
                "[![License](https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square)](https://github.com/jukefr/demo/blob/main/LICENSE)\n"
                "[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white)](https://ko-fi.com/cmoswipe)\n\n"
                "```inline``` is inline code, not a fence.\n\n"
                "## Usage\n\n"
                "See [missing](./missing.md) for a seamless overview.\n\n"
                "## License\n\n"
                "GPL-3.0-or-later. See [LICENSE](./LICENSE).\n",
                encoding="utf-8",
            )
            proc = run_audit("--strict", "--json", str(root))
            self.assertEqual(proc.returncode, 1)
            data = json.loads(
                proc.stdout,
                parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"Non-RFC JSON: {c}")),
            )
            codes = {f["code"] for f in data["findings"]}
            self.assertIn("PERSONAL_PATH", codes)
            self.assertIn("BROKEN_LINK", codes)
            self.assertIn("AI_TELL", codes)
            self.assertNotIn("MISSING_LICENSE_SECTION", codes)


if __name__ == "__main__":
    unittest.main()
