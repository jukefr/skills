from __future__ import annotations

import ast
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VALIDATOR = REPO_ROOT / "scripts" / "validate_skills.py"


def run_validator(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(VALIDATOR), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def write_skill(
    parent: Path,
    folder: str,
    frontmatter: str,
    body: str = "# Skill\n\nInstructions.\n",
) -> Path:
    sdir = parent / folder
    sdir.mkdir(parents=True, exist_ok=True)
    (sdir / "SKILL.md").write_text(f"---\n{frontmatter.strip()}\n---\n\n{body}", encoding="utf-8")
    return sdir


class TestValidateSkills(unittest.TestCase):
    def test_repo_skills_pass_strict_and_strict_json(self) -> None:
        proc = run_validator("--strict", "--json", str(REPO_ROOT))
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        data = json.loads(
            proc.stdout,
            parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"Non-RFC JSON: {c}")),
        )
        self.assertEqual(len(data["skills"]), 5)
        self.assertEqual(data["counts"]["error"], 0)
        self.assertEqual(data["counts"]["warn"], 0)

    def test_validator_works_without_pyyaml_installed(self) -> None:
        code = (
            "import importlib.util, sys\n"
            "sys.modules['yaml'] = None\n"
            f"spec = importlib.util.spec_from_file_location('vs', {str(VALIDATOR)!r})\n"
            "mod = importlib.util.module_from_spec(spec)\n"
            "sys.modules['vs'] = mod\n"
            "spec.loader.exec_module(mod)\n"
            f"raise SystemExit(mod.main(['--strict', {str(REPO_ROOT)!r}]))\n"
        )
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)

    def test_repo_frontmatters_parse_cleanly_with_pyyaml(self) -> None:
        try:
            import yaml  # type: ignore
        except ImportError:
            self.skipTest("PyYAML not installed")
        for skill_md in sorted(REPO_ROOT.glob("*/SKILL.md")):
            parts = skill_md.read_text(encoding="utf-8").split("---", 2)
            self.assertEqual(len(parts), 3, msg=f"Bad frontmatter in {skill_md}")
            meta = yaml.safe_load(parts[1])
            self.assertIsInstance(meta, dict)
            self.assertEqual(meta["name"], skill_md.parent.name)
            self.assertIsInstance(meta["description"], str)
            self.assertLessEqual(len(meta["description"]), 1024)
            self.assertNotIn("\n", meta["description"].strip())

    def test_invalid_names_and_dir_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # Name mismatch
            s1 = write_skill(root, "good-name", "name: other-name\ndescription: Valid description explaining what and when to use.")
            proc = run_validator("--json", str(s1))
            self.assertEqual(proc.returncode, 1)
            codes = {f["code"] for f in json.loads(proc.stdout)["findings"]}
            self.assertIn("NAME_DIR_MISMATCH", codes)

            # Consecutive hyphens + uppercase + >64 chars
            long_bad = "Bad--" + "a" * 65
            s2 = write_skill(root, long_bad, f"name: {long_bad}\ndescription: Valid description explaining what and when to use.")
            proc = run_validator("--json", str(s2))
            self.assertEqual(proc.returncode, 1)
            codes = {f["code"] for f in json.loads(proc.stdout)["findings"]}
            self.assertTrue({"NAME_TOO_LONG", "NAME_NOT_LOWERCASE", "NAME_CONSECUTIVE_HYPHENS"}.issubset(codes))

    def test_frontmatter_constraints_and_multiline_warning(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            desc_long = "x" * 1025
            s1 = write_skill(
                root,
                "bad-fm",
                f"name: bad-fm\ndescription: {desc_long}\ncompatibility: {'c' * 501}\nextra_key: nope",
            )
            proc = run_validator("--json", str(s1))
            self.assertEqual(proc.returncode, 1)
            codes = {f["code"] for f in json.loads(proc.stdout)["findings"]}
            self.assertTrue(
                {"DESCRIPTION_TOO_LONG", "COMPATIBILITY_TOO_LONG", "UNEXPECTED_FRONTMATTER_FIELD"}.issubset(codes)
            )

            # Multiline block scalar + XML in description
            s2 = write_skill(
                root,
                "multi-desc",
                "name: multi-desc\ndescription: >-\n  Does <xml> things when the user asks for something specific.",
            )
            proc = run_validator("--strict", "--json", str(s2))
            self.assertEqual(proc.returncode, 1)
            codes = {f["code"] for f in json.loads(proc.stdout)["findings"]}
            self.assertIn("MULTILINE_DESCRIPTION", codes)
            self.assertIn("XML_IN_DESCRIPTION", codes)

    def test_hygiene_links_toc_and_executable_script(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sdir = write_skill(
                root,
                "hygiene-skill",
                "name: hygiene-skill\ndescription: Checks hygiene rules and references when auditing skill directories.",
                body=(
                    "# Hygiene\n\n"
                    "See [guide](references/guide.md) and [missing](references/missing.md).\n"
                    "Avoid /home/user/secret/file.txt and `<skill_dir>/scripts/run.py`.\n"
                    "Bad slash references\\guide.md and bad [anchor](#nope).\n"
                ),
            )
            refs = sdir / "references"
            refs.mkdir()
            # >100 lines without TOC + unclosed fence
            (refs / "guide.md").write_text("# Guide\n\n" + ("line\n" * 105) + "```bash\necho hi\n", encoding="utf-8")
            (refs / "orphan.md").write_text("# Orphan\n", encoding="utf-8")
            scripts = sdir / "scripts"
            scripts.mkdir()
            sc = scripts / "run.py"
            sc.write_text("#!/usr/bin/env python3\nprint('ok')\n", encoding="utf-8")
            os.chmod(sc, stat.S_IRUSR | stat.S_IWUSR)

            proc = run_validator("--strict", "--json", str(sdir))
            self.assertEqual(proc.returncode, 1)
            codes = {f["code"] for f in json.loads(proc.stdout)["findings"]}
            self.assertTrue(
                {
                    "BROKEN_LINK",
                    "PERSONAL_ABSOLUTE_PATH",
                    "NONSTANDARD_SKILL_DIR_PLACEHOLDER",
                    "WINDOWS_BACKSLASH_PATH",
                    "BROKEN_ANCHOR",
                    "MISSING_REFERENCE_TOC",
                    "UNCLOSED_CODE_FENCE",
                    "UNREFERENCED_RESOURCE",
                    "SCRIPT_NOT_EXECUTABLE",
                }.issubset(codes),
                msg=f"Got codes: {codes}",
            )

    def test_pycache_ignored_script_hygiene_checked_and_multiple_paths_caught(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # 1. __pycache__ inside scripts/ must not trigger UNREFERENCED_RESOURCE; inline ```code``` is not a fence.
            clean = write_skill(
                root,
                "clean-script",
                "name: clean-script\ndescription: Runs scripts/run.py cleanly and explains inline backtick spans.",
                body="# Clean\n\n```inline``` is inline code.\n\nRun `scripts/run.py`.\n",
            )
            (clean / "scripts" / "__pycache__").mkdir(parents=True)
            sc = clean / "scripts" / "run.py"
            sc.write_text("#!/usr/bin/env python3\nprint('ok')\n", encoding="utf-8")
            os.chmod(sc, 0o755)
            (clean / "scripts" / "__pycache__" / "run.cpython-314.pyc").write_bytes(b"\x00\x00")

            proc_clean = run_validator("--strict", "--json", str(clean), str(clean))
            self.assertEqual(proc_clean.returncode, 0, msg=proc_clean.stdout + proc_clean.stderr)
            data_clean = json.loads(proc_clean.stdout)
            # Duplicate CLI path arguments must be deduplicated.
            self.assertEqual(len(data_clean["skills"]), 1)

            # 2. Secrets/paths in scripts/ and second path after whitelisted path on same line must be caught.
            leaky = write_skill(
                root,
                "leaky-script",
                "name: leaky-script\ndescription: Checks script hygiene and multiple paths on the same line.",
                body="# Leaky\n\nReplace `/home/alice/ok` with `/home/realperson/leak`.\nRun `scripts/leak.py`.\n",
            )
            (leaky / "scripts").mkdir()
            lsc = leaky / "scripts" / "leak.py"
            lsc.write_text(
                "#!/usr/bin/env python3\nP = '/home/otherperson/key'\nT = 'ghp_1234567890abcdefghij123456'\n",
                encoding="utf-8",
            )
            os.chmod(lsc, 0o755)
            proc_leaky = run_validator("--strict", "--json", str(leaky))
            self.assertEqual(proc_leaky.returncode, 1)
            findings = json.loads(proc_leaky.stdout)["findings"]
            self.assertTrue(any(f["file"] == "SKILL.md" and f["code"] == "PERSONAL_ABSOLUTE_PATH" for f in findings))
            self.assertTrue(any(f["file"] == "scripts/leak.py" and f["code"] == "PERSONAL_ABSOLUTE_PATH" for f in findings))
            self.assertTrue(any(f["file"] == "scripts/leak.py" and f["code"] == "SECRET_DETECTED" for f in findings))

    def test_frontmatter_edge_cases_match_with_and_without_pyyaml(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # Multiline plain scalar + empty metadata: (null)
            s_empty_meta = write_skill(
                root,
                "empty-meta",
                'name: empty-meta\ndescription: "Handles \\"quoted\\" text: safely."\nmetadata:\n',
            )
            s_unclosed = write_skill(
                root,
                "unclosed-q",
                'name: unclosed-q\ndescription: "\n',
            )
            s_plain_multi = write_skill(
                root,
                "plain-multi",
                "name: plain-multi\ndescription: First line of plain scalar\n  continued on second line cleanly.\n",
            )

            # Test with PyYAML (default subprocess)
            p_em = run_validator("--json", str(s_empty_meta))
            self.assertEqual(p_em.returncode, 1)
            self.assertIn("INVALID_METADATA", {f["code"] for f in json.loads(p_em.stdout)["findings"]})

            p_pm = run_validator("--strict", "--json", str(s_plain_multi))
            self.assertEqual(p_pm.returncode, 0, msg=p_pm.stdout + p_pm.stderr)

            # Test stdlib fallback (PyYAML disabled)
            code = f"""
import importlib.util, json, sys
from pathlib import Path
sys.modules['yaml'] = None
spec = importlib.util.spec_from_file_location('vs', {str(VALIDATOR)!r})
mod = importlib.util.module_from_spec(spec)
sys.modules['vs'] = mod
spec.loader.exec_module(mod)

_, f_em = mod.validate_skill(Path({str(s_empty_meta)!r}))
_, f_uq = mod.validate_skill(Path({str(s_unclosed)!r}))
_, f_pm = mod.validate_skill(Path({str(s_plain_multi)!r}))
meta, _, _, errs = mod.parse_frontmatter((Path({str(s_empty_meta)!r}) / 'SKILL.md').read_text())
print(json.dumps({{
    'em_codes': [f.code for f in f_em],
    'em_desc': meta.get('description'),
    'uq_codes': [f.code for f in f_uq],
    'pm_codes': [f.code for f in f_pm],
}}))
"""
            proc_fb = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
            self.assertEqual(proc_fb.returncode, 0, msg=proc_fb.stderr)
            res = json.loads(proc_fb.stdout)
            self.assertIn("INVALID_METADATA", res["em_codes"])
            self.assertEqual(res["em_desc"], 'Handles "quoted" text: safely.')
            self.assertIn("INVALID_FRONTMATTER", res["uq_codes"])
            self.assertEqual(res["pm_codes"], [])

    @staticmethod
    def _find_unused_imports(source: str, filename: str) -> list[str]:
        tree = ast.parse(source, filename=filename)
        issues: list[str] = []

        def dotted_attr_chain(node: ast.AST) -> str | None:
            parts: list[str] = []
            cur: ast.AST = node
            while isinstance(cur, ast.Attribute):
                parts.append(cur.attr)
                cur = cur.value
            if isinstance(cur, ast.Name) and isinstance(cur.ctx, ast.Load):
                parts.append(cur.id)
                return ".".join(reversed(parts))
            return None

        def analyze_scope(
            nodes: list[ast.AST],
            initial_locals: set[str] | None = None,
        ) -> tuple[set[str], set[str]]:
            """Return (free_names_loaded, free_dotted_chains_loaded) escaping this lexical scope."""
            local_imports: list[tuple[int, str, str, bool]] = []  # (lineno, bound, full_name, is_dotted_import)
            local_bindings: set[str] = set(initial_locals or ())
            loaded_names: set[str] = set()
            loaded_chains: set[str] = set()

            def visit(node: ast.AST) -> None:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    local_bindings.add(node.name)
                    for dec in node.decorator_list:
                        visit(dec)
                    for d in node.args.defaults:
                        visit(d)
                    for d in node.args.kw_defaults:
                        if d is not None:
                            visit(d)
                    for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
                        if a.annotation is not None:
                            visit(a.annotation)
                    if node.args.vararg and node.args.vararg.annotation is not None:
                        visit(node.args.vararg.annotation)
                    if node.args.kwarg and node.args.kwarg.annotation is not None:
                        visit(node.args.kwarg.annotation)
                    if node.returns is not None:
                        visit(node.returns)
                    fn_params = {a.arg for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs}
                    if node.args.vararg:
                        fn_params.add(node.args.vararg.arg)
                    if node.args.kwarg:
                        fn_params.add(node.args.kwarg.arg)
                    child_names, child_chains = analyze_scope(list(node.body), fn_params)
                    loaded_names.update(child_names)
                    loaded_chains.update(child_chains)
                    return

                if isinstance(node, ast.Lambda):
                    for d in node.args.defaults:
                        visit(d)
                    for d in node.args.kw_defaults:
                        if d is not None:
                            visit(d)
                    fn_params = {a.arg for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs}
                    if node.args.vararg:
                        fn_params.add(node.args.vararg.arg)
                    if node.args.kwarg:
                        fn_params.add(node.args.kwarg.arg)
                    child_names, child_chains = analyze_scope([node.body], fn_params)
                    loaded_names.update(child_names)
                    loaded_chains.update(child_chains)
                    return

                if isinstance(node, ast.ClassDef):
                    local_bindings.add(node.name)
                    for dec in node.decorator_list:
                        visit(dec)
                    for base in node.bases:
                        visit(base)
                    for kw in node.keywords:
                        visit(kw.value)
                    child_names, child_chains = analyze_scope(list(node.body))
                    loaded_names.update(child_names)
                    loaded_chains.update(child_chains)
                    return

                if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
                    # First generator iterable is evaluated in the enclosing scope; rest inside comprehension scope.
                    visit(node.generators[0].iter)
                    comp_nodes: list[ast.AST] = []
                    comp_nodes.append(node.generators[0].target)
                    comp_nodes.extend(node.generators[0].ifs)
                    for gen in node.generators[1:]:
                        comp_nodes.append(gen.iter)
                        comp_nodes.append(gen.target)
                        comp_nodes.extend(gen.ifs)
                    if isinstance(node, ast.DictComp):
                        comp_nodes.append(node.key)
                        comp_nodes.append(node.value)
                    else:
                        comp_nodes.append(node.elt)
                    child_names, child_chains = analyze_scope(comp_nodes)
                    loaded_names.update(child_names)
                    loaded_chains.update(child_chains)
                    return

                if isinstance(node, ast.Import):
                    for alias in node.names:
                        bound = alias.asname or alias.name.split(".")[0]
                        is_dotted = alias.asname is None and "." in alias.name
                        local_imports.append((node.lineno, bound, alias.name, is_dotted))
                        local_bindings.add(bound)
                    return

                if isinstance(node, ast.ImportFrom):
                    if node.module == "__future__":
                        return
                    for alias in node.names:
                        if alias.name == "*":
                            continue
                        bound = alias.asname or alias.name
                        local_imports.append((node.lineno, bound, f"{node.module}.{alias.name}", False))
                        local_bindings.add(bound)
                    return

                if isinstance(node, ast.Attribute):
                    chain = dotted_attr_chain(node)
                    if chain is not None:
                        parts = chain.split(".")
                        for i in range(2, len(parts) + 1):
                            loaded_chains.add(".".join(parts[:i]))
                    visit(node.value)
                    return

                if isinstance(node, ast.Name):
                    if isinstance(node.ctx, ast.Load):
                        loaded_names.add(node.id)
                    elif isinstance(node.ctx, ast.Store):
                        local_bindings.add(node.id)
                    return

                if isinstance(node, ast.ExceptHandler):
                    if node.name:
                        local_bindings.add(node.name)

                for child in ast.iter_child_nodes(node):
                    visit(child)

            for item in nodes:
                visit(item)

            seen_keys: set[tuple[str, str]] = set()
            for lineno, bound, full_name, is_dotted in local_imports:
                key = (bound, full_name)
                if key in seen_keys:
                    issues.append(f"{filename}:{lineno}: duplicate import {bound} ({full_name})")
                seen_keys.add(key)
                if is_dotted:
                    used = full_name in loaded_chains
                else:
                    used = bound in loaded_names
                if not used:
                    issues.append(f"{filename}:{lineno}: unused import {bound} ({full_name})")

            free_names = loaded_names - local_bindings
            free_chains = {c for c in loaded_chains if c.split(".", 1)[0] not in local_bindings}
            return free_names, free_chains

        analyze_scope(list(tree.body))
        return issues

    def test_unused_import_checker_catches_store_shadowing_and_submodules(self) -> None:
        sample = (
            "from __future__ import annotations\n"
            "import os\n"
            "import sys\n"
            "import urllib.error\n"
            "import urllib.parse\n"
            "from dataclasses import field\n"
            "from typing import Iterable\n\n"
            "def shadowed(field: Iterable[str]) -> str:\n"
            "    os = 'local-shadow'\n"
            "    return os + urllib.parse.quote(sys.executable) + next(iter(field))\n"
        )
        found = self._find_unused_imports(sample, "sample.py")
        joined = "\n".join(found)
        self.assertIn("unused import os (os)", joined)
        self.assertIn("unused import field (dataclasses.field)", joined)
        self.assertIn("unused import urllib (urllib.error)", joined)
        self.assertNotIn("sys", joined)
        self.assertNotIn("urllib.parse", joined)
        self.assertNotIn("Iterable", joined)

    def test_repo_python_files_have_no_unused_imports(self) -> None:
        unused: list[str] = []
        for path in sorted(REPO_ROOT.rglob("*.py")):
            if ".git" in path.parts or "__pycache__" in path.parts:
                continue
            rel = path.relative_to(REPO_ROOT).as_posix()
            unused.extend(self._find_unused_imports(path.read_text(encoding="utf-8"), rel))
        self.assertEqual(unused, [], msg="\n".join(unused))


if __name__ == "__main__":
    unittest.main()
