from __future__ import annotations

import hashlib
import json
import os
import shutil
import stat
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ROOT_INSTALL = REPO_ROOT / "install.sh"
CLI_INSTALL = REPO_ROOT / "cli-app" / "assets" / "install.sh"


class TestInstallScripts(unittest.TestCase):
    def test_shell_syntax_checks(self) -> None:
        p1 = subprocess.run(["bash", "-n", str(ROOT_INSTALL)], capture_output=True, text=True, check=False)
        self.assertEqual(p1.returncode, 0, msg=p1.stderr)
        p2 = subprocess.run(["sh", "-n", str(CLI_INSTALL)], capture_output=True, text=True, check=False)
        self.assertEqual(p2.returncode, 0, msg=p2.stderr)

    def test_root_install_links_skips_real_dir_and_prunes_stale_repo_links(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            fake_home = Path(td)
            agents_dir = fake_home / ".agents" / "skills"
            agents_dir.mkdir(parents=True)
            # Pre-existing real directory should be skipped, not overwritten.
            (agents_dir / "repo-standards").mkdir()
            # Stale broken symlink pointing into this repo should be pruned.
            stale_repo_link = agents_dir / "deleted-skill"
            stale_repo_link.symlink_to(REPO_ROOT / "deleted-skill")
            # Unrelated broken symlink should NOT be touched.
            external_broken = agents_dir / "external-skill"
            external_broken.symlink_to("/tmp/definitely-unrelated-missing-skill-xyz")

            env = {**os.environ, "HOME": str(fake_home)}
            proc = subprocess.run([str(ROOT_INSTALL)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
            self.assertIn("SKIP", proc.stderr)
            self.assertIn("PRUNE", proc.stdout)
            self.assertFalse(stale_repo_link.is_symlink())
            self.assertTrue(external_broken.is_symlink())
            self.assertTrue((agents_dir / "repo-standards").is_dir())
            self.assertFalse((agents_dir / "repo-standards").is_symlink())
            for name in ("agents-md", "cli-app", "market-research", "readme-md"):
                link = agents_dir / name
                self.assertTrue(link.is_symlink(), msg=f"Missing symlink for {name}")
                self.assertEqual(link.resolve(), (REPO_ROOT / name).resolve())
            # Second target (~/.gemini/config/skills) should have all 5.
            gemini_dir = fake_home / ".gemini" / "config" / "skills"
            for name in ("agents-md", "cli-app", "market-research", "readme-md", "repo-standards"):
                self.assertTrue((gemini_dir / name).is_symlink())

    def test_root_install_help_flag(self) -> None:
        proc = subprocess.run([str(ROOT_INSTALL), "--help"], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("Usage:", proc.stdout)

    def test_root_install_rejects_unknown_argument(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            fake_home = Path(td)
            env = {**os.environ, "HOME": str(fake_home)}
            proc = subprocess.run([str(ROOT_INSTALL), "--bogus"], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("unknown argument", proc.stderr.lower())
            self.assertFalse((fake_home / ".agents").exists())

    def _run_cli_installer_scenario(
        self,
        *,
        latest_ok: bool = True,
        sums_mode: str = "valid",
        repo_name: str = "mycli",
        include_body_decoy_url: bool = False,
        sig_only_asset: bool = False,
        install_dir_name: str = "installed_bin",
    ) -> tuple[subprocess.CompletedProcess[str], Path]:
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        base = Path(td.name)

        # Build a tiny executable dummy binary and tarball.
        app_bin = base / repo_name
        app_bin.write_text(f"#!/usr/bin/env sh\necho '{repo_name} 1.2.3'\n", encoding="utf-8")
        os.chmod(app_bin, stat.S_IRWXU)

        tarball_name = f"{repo_name}-v1.2.3-x86_64-unknown-linux-musl.tar.gz"
        tarball_path = base / tarball_name
        with tarfile.open(tarball_path, "w:gz") as tf:
            tf.add(app_bin, arcname=repo_name)
        real_sha = hashlib.sha256(tarball_path.read_bytes()).hexdigest()

        sums_path = base / "SHA256SUMS.txt"
        if sums_mode == "valid":
            sums_path.write_text(f"{real_sha}  {tarball_name}\n", encoding="utf-8")
        elif sums_mode == "star_prefix":
            sums_path.write_text(f"{real_sha} *{tarball_name}\n", encoding="utf-8")
        elif sums_mode == "crlf":
            sums_path.write_bytes(f"{real_sha.upper()}  ./{tarball_name}\r\n".encode("utf-8"))
        elif sums_mode == "bad_hash":
            sums_path.write_text(f"{'0' * 64}  {tarball_name}\n", encoding="utf-8")
        elif sums_mode == "malformed_hash":
            sums_path.write_text(f"not-a-sha256  {tarball_name}\n", encoding="utf-8")
        elif sums_mode == "missing_entry":
            sums_path.write_text(f"{real_sha}  other-file.tar.gz\n", encoding="utf-8")

        # Adapt template for `repo_name`.
        adapted = base / "install_mycli.sh"
        adapted.write_text(
            CLI_INSTALL.read_text(encoding="utf-8").replace("APP_NAME", repo_name),
            encoding="utf-8",
        )
        os.chmod(adapted, stat.S_IRWXU)

        # Create a mock `curl` and `uname` in a shim bin dir.
        shim_bin = base / "shim_bin"
        shim_bin.mkdir()
        asset_url = f"https://github.com/jukefr/{repo_name}/releases/download/v1.2.3/{tarball_name}"
        assets_list = f'[{{"browser_download_url":"{asset_url}.sig"}}]' if sig_only_asset else f'[{{"browser_download_url":"{asset_url}.sig"}},{{"browser_download_url":"{asset_url}"}}]'
        body_field = (
            f'"body":"Migrated from https://github.com/jukefr/{repo_name}/releases/download/v0.1.0/{repo_name}-v0.1.0-x86_64-unknown-linux-musl.tar.gz",'
            if include_body_decoy_url
            else ""
        )
        release_json = f'{{{body_field}"assets":{assets_list}}}'

        mock_curl = shim_bin / "curl"
        mock_curl.write_text(
            "#!/usr/bin/env sh\n"
            "set -eu\n"
            "out=''\n"
            "url=''\n"
            "while [ $# -gt 0 ]; do\n"
            "  case \"$1\" in\n"
            "    -o) out=\"$2\"; shift 2 ;;\n"
            "    -H) shift 2 ;;\n"
            "    -*) shift ;;\n"
            "    *) url=\"$1\"; shift ;;\n"
            "  esac\n"
            "done\n"
            "case \"$url\" in\n"
            f"  */releases/latest) {'printf %s ' + repr(release_json) if latest_ok else 'exit 22'} ;;\n"
            f"  */releases) printf '%s' {release_json!r} ;;\n"
            f"  *v1.2.3/SHA256SUMS.txt) {'exit 22' if sums_mode == 'http_404' else f'cp {str(sums_path)!r} \"$out\"'} ;;\n"
            f"  *v1.2.3/*.tar.gz) cp {str(tarball_path)!r} \"$out\" ;;\n"
            "  *) echo \"unexpected url: $url\" >&2; exit 22 ;;\n"
            "esac\n",
            encoding="utf-8",
        )
        os.chmod(mock_curl, stat.S_IRWXU)

        mock_uname = shim_bin / "uname"
        mock_uname.write_text(
            "#!/usr/bin/env sh\n"
            "if [ \"${1:-}\" = '-m' ]; then echo x86_64; else echo Linux; fi\n",
            encoding="utf-8",
        )
        os.chmod(mock_uname, stat.S_IRWXU)

        install_dir = base / install_dir_name
        env = {
            **os.environ,
            "PATH": f"{shim_bin}:{os.environ.get('PATH', '')}",
            "APP_INSTALL_DIR": str(install_dir),
        }
        proc = subprocess.run(["sh", str(adapted)], env=env, capture_output=True, text=True, check=False)
        return proc, install_dir

    def test_cli_installer_happy_path_and_star_prefix_and_prerelease_fallback(self) -> None:
        proc, install_dir = self._run_cli_installer_scenario(latest_ok=True, sums_mode="valid")
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        self.assertIn("Installed mycli 1.2.3", proc.stdout)
        self.assertTrue((install_dir / "mycli").is_file())

        # Star prefix `*filename` in SHA256SUMS.txt + fallback from /releases/latest 404 to /releases
        proc2, install_dir2 = self._run_cli_installer_scenario(latest_ok=False, sums_mode="star_prefix")
        self.assertEqual(proc2.returncode, 0, msg=proc2.stdout + proc2.stderr)
        self.assertTrue((install_dir2 / "mycli").is_file())

        # CRLF SHA256SUMS.txt + release body decoy URL + dotted repo name + spaces in INSTALL_DIR
        proc3, install_dir3 = self._run_cli_installer_scenario(
            latest_ok=True,
            sums_mode="crlf",
            repo_name="my.cli",
            include_body_decoy_url=True,
            install_dir_name="bin with spaces",
        )
        self.assertEqual(proc3.returncode, 0, msg=proc3.stdout + proc3.stderr)
        self.assertIn("Installed my.cli 1.2.3", proc3.stdout)
        self.assertTrue((install_dir3 / "my.cli").is_file())

    def test_cli_installer_fails_closed_on_checksum_and_asset_errors(self) -> None:
        for mode, expected_err in (
            ("http_404", "failed to download SHA256SUMS.txt"),
            ("missing_entry", "not found in SHA256SUMS.txt"),
            ("bad_hash", "checksum mismatch"),
            ("malformed_hash", "invalid SHA-256 digest"),
        ):
            proc, install_dir = self._run_cli_installer_scenario(sums_mode=mode)
            self.assertNotEqual(proc.returncode, 0, msg=f"Mode {mode} must fail closed")
            self.assertIn(expected_err, proc.stderr)
            self.assertFalse((install_dir / "mycli").exists(), msg=f"Binary must not be installed in mode {mode}")

        # A `.tar.gz.sig` asset must not falsely match `.tar.gz`.
        proc_sig, install_dir_sig = self._run_cli_installer_scenario(sig_only_asset=True)
        self.assertNotEqual(proc_sig.returncode, 0)
        self.assertIn("could not find a prebuilt release asset", proc_sig.stderr)
        self.assertFalse((install_dir_sig / "mycli").exists())

    def test_cli_installer_prefers_newer_release_over_older_musl_on_releases_fallback(self) -> None:
        scenarios = [
            # (label, latest_payload, releases_payload, expected_tag, expected_target, pretty_json, use_posix_gawk)
            (
                "newer_gnu_only_beats_older_musl",
                None,
                [
                    ("v0.3.0-alpha.1", ["x86_64-unknown-linux-gnu"]),
                    ("v0.2.0-alpha.1", ["x86_64-unknown-linux-musl", "x86_64-unknown-linux-gnu"]),
                ],
                "v0.3.0-alpha.1",
                "x86_64-unknown-linux-gnu",
                False,
                False,
            ),
            (
                "same_release_prefers_musl_even_after_gnu_multiline_posix_awk",
                None,
                [
                    ("v0.3.0-alpha.1", ["x86_64-unknown-linux-gnu", "x86_64-unknown-linux-musl"]),
                    ("v0.2.0-alpha.1", ["x86_64-unknown-linux-musl"]),
                ],
                "v0.3.0-alpha.1",
                "x86_64-unknown-linux-musl",
                True,
                True,
            ),
            (
                "skips_newer_release_without_host_arch_and_picks_next_gnu_over_older_musl",
                None,
                [
                    ("v0.4.0-alpha.1", ["aarch64-unknown-linux-musl"]),
                    ("v0.3.0-alpha.1", ["x86_64-unknown-linux-gnu"]),
                    ("v0.2.0-alpha.1", ["x86_64-unknown-linux-musl"]),
                ],
                "v0.3.0-alpha.1",
                "x86_64-unknown-linux-gnu",
                True,
                False,
            ),
            (
                "latest_prefers_musl_listed_after_gnu",
                ("v1.5.0", ["x86_64-unknown-linux-gnu", "x86_64-unknown-linux-musl"]),
                [],
                "v1.5.0",
                "x86_64-unknown-linux-musl",
                False,
                True,
            ),
        ]

        gawk_bin = shutil.which("gawk")
        for label, latest_spec, releases_spec, expected_tag, expected_target, pretty_json, use_posix_gawk in scenarios:
            with self.subTest(scenario=label):
                with tempfile.TemporaryDirectory() as td:
                    base = Path(td)
                    repo_name = "mycli"
                    artifacts_dir = base / "artifacts"
                    artifacts_dir.mkdir()

                    def build_release_obj(tag: str, targets: list[str]) -> dict[str, object]:
                        tag_dir = artifacts_dir / tag
                        tag_dir.mkdir(parents=True, exist_ok=True)
                        sums_lines: list[str] = []
                        assets: list[dict[str, str]] = []
                        for target in targets:
                            ver = tag.lstrip("v")
                            bin_path = tag_dir / f"{repo_name}-{target}"
                            bin_path.write_text(
                                f"#!/usr/bin/env sh\necho '{repo_name} {ver} ({target})'\n",
                                encoding="utf-8",
                            )
                            os.chmod(bin_path, stat.S_IRWXU)
                            tb_name = f"{repo_name}-{tag}-{target}.tar.gz"
                            tb_path = tag_dir / tb_name
                            with tarfile.open(tb_path, "w:gz") as tf:
                                tf.add(bin_path, arcname=repo_name)
                            digest = hashlib.sha256(tb_path.read_bytes()).hexdigest()
                            sums_lines.append(f"{digest}  {tb_name}")
                            assets.append(
                                {
                                    "browser_download_url": (
                                        f"https://github.com/jukefr/{repo_name}/releases/download/{tag}/{tb_name}"
                                    )
                                }
                            )
                        (tag_dir / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")
                        assets.append(
                            {
                                "browser_download_url": (
                                    f"https://github.com/jukefr/{repo_name}/releases/download/{tag}/SHA256SUMS.txt"
                                )
                            }
                        )
                        return {"tag_name": tag, "assets": assets}

                    indent = 2 if pretty_json else None
                    latest_json_file = base / "latest.json"
                    if latest_spec is not None:
                        latest_json_file.write_text(
                            json.dumps(build_release_obj(*latest_spec), indent=indent),
                            encoding="utf-8",
                        )
                    releases_json_file = base / "releases.json"
                    releases_json_file.write_text(
                        json.dumps([build_release_obj(t, tgts) for t, tgts in releases_spec], indent=indent),
                        encoding="utf-8",
                    )

                    adapted = base / "install_mycli.sh"
                    adapted.write_text(
                        CLI_INSTALL.read_text(encoding="utf-8").replace("APP_NAME", repo_name),
                        encoding="utf-8",
                    )
                    os.chmod(adapted, stat.S_IRWXU)

                    shim_bin = base / "shim_bin"
                    shim_bin.mkdir()
                    mock_curl = shim_bin / "curl"
                    latest_branch = (
                        f"cat {str(latest_json_file)!r}" if latest_spec is not None else "exit 22"
                    )
                    mock_curl.write_text(
                        "#!/usr/bin/env sh\n"
                        "set -eu\n"
                        "out=''\n"
                        "url=''\n"
                        "while [ $# -gt 0 ]; do\n"
                        "  case \"$1\" in\n"
                        "    -o) out=\"$2\"; shift 2 ;;\n"
                        "    -H) shift 2 ;;\n"
                        "    -*) shift ;;\n"
                        "    *) url=\"$1\"; shift ;;\n"
                        "  esac\n"
                        "done\n"
                        "case \"$url\" in\n"
                        f"  */releases/latest) {latest_branch} ;;\n"
                        f"  */releases) cat {str(releases_json_file)!r} ;;\n"
                        "  */releases/download/*/*)\n"
                        "    rel=\"${url#*/releases/download/}\"\n"
                        f"    cp {str(artifacts_dir)!r}/\"$rel\" \"$out\"\n"
                        "    ;;\n"
                        "  *) echo \"unexpected url: $url\" >&2; exit 22 ;;\n"
                        "esac\n",
                        encoding="utf-8",
                    )
                    os.chmod(mock_curl, stat.S_IRWXU)

                    mock_uname = shim_bin / "uname"
                    mock_uname.write_text(
                        "#!/usr/bin/env sh\n"
                        "if [ \"${1:-}\" = '-m' ]; then echo x86_64; else echo Linux; fi\n",
                        encoding="utf-8",
                    )
                    os.chmod(mock_uname, stat.S_IRWXU)

                    if use_posix_gawk and gawk_bin:
                        posix_awk = shim_bin / "awk"
                        posix_awk.write_text(
                            f"#!/usr/bin/env sh\nexec {gawk_bin!r} --posix --lint=fatal \"$@\"\n",
                            encoding="utf-8",
                        )
                        os.chmod(posix_awk, stat.S_IRWXU)

                    install_dir = base / "installed_bin"
                    env = {
                        **os.environ,
                        "PATH": f"{shim_bin}:{os.environ.get('PATH', '')}",
                        "APP_INSTALL_DIR": str(install_dir),
                    }
                    proc = subprocess.run(["sh", str(adapted)], env=env, capture_output=True, text=True, check=False)
                    self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
                    expected_ver = expected_tag.lstrip("v")
                    self.assertIn(f"Installed {repo_name} {expected_ver} ({expected_target})", proc.stdout)
                    self.assertTrue((install_dir / repo_name).is_file())

    def test_cli_installer_asset_ranking_url_encoded_tag_and_signal_cleanup(self) -> None:
        gawk_bin = shutil.which("gawk")

        # 1. Sibling / debug archives before canonical `${APP}-${TAG}-${TARGET}.tar.gz` and URL-encoded tags.
        ranking_cases = [
            (
                "prefers_canonical_over_debug_and_other_tool",
                "v0.5.0",
                [
                    ("other-v0.5.0-x86_64-unknown-linux-musl.tar.gz", "other"),
                    ("mycli-debug-v0.5.0-x86_64-unknown-linux-musl.tar.gz", "mycli-debug"),
                    ("mycli-v0.5.0-x86_64-unknown-linux-musl.tar.gz", "mycli"),
                ],
                "mycli 0.5.0 (canonical)",
            ),
            (
                "prefers_app_gnu_over_unrelated_tool_musl",
                "v0.6.0",
                [
                    ("other-v0.6.0-x86_64-unknown-linux-musl.tar.gz", "other"),
                    ("mycli-v0.6.0-x86_64-unknown-linux-gnu.tar.gz", "mycli"),
                ],
                "mycli 0.6.0 (canonical)",
            ),
            (
                "url_encoded_plus_tag_matches_app_tarball",
                "v1.0.0%2Bbuild.1",
                [
                    ("mycli-v1.0.0.build.1-x86_64-unknown-linux-musl.tar.gz", "mycli"),
                ],
                "mycli 1.0.0+build.1 (canonical)",
            ),
        ]

        for label, tag, asset_specs, expected_ver_out in ranking_cases:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as td:
                    base = Path(td)
                    repo_name = "mycli"
                    tag_dir = base / "artifacts" / tag
                    tag_dir.mkdir(parents=True)
                    sums_lines: list[str] = []
                    assets: list[dict[str, str]] = []
                    for tb_name, bin_name in asset_specs:
                        bin_path = tag_dir / f"{tb_name}.bin"
                        bin_path.write_text(
                            f"#!/usr/bin/env sh\necho '{expected_ver_out}'\n",
                            encoding="utf-8",
                        )
                        os.chmod(bin_path, stat.S_IRWXU)
                        tb_path = tag_dir / tb_name
                        with tarfile.open(tb_path, "w:gz") as tf:
                            tf.add(bin_path, arcname=bin_name)
                        digest = hashlib.sha256(tb_path.read_bytes()).hexdigest()
                        sums_lines.append(f"{digest}  {tb_name}")
                        assets.append(
                            {
                                "browser_download_url": (
                                    f"https://github.com/jukefr/{repo_name}/releases/download/{tag}/{tb_name}"
                                )
                            }
                        )
                    (tag_dir / "SHA256SUMS.txt").write_text("\n" + "\n".join(sums_lines) + "\n\n", encoding="utf-8")
                    # Prepend malformed boundary URLs (empty tag/file) to exercise awk substr bounds under --lint=fatal.
                    assets = [
                        {"browser_download_url": f"https://github.com/jukefr/{repo_name}/releases/download/"},
                        {"browser_download_url": f"https://github.com/jukefr/{repo_name}/releases/download/{tag}/"},
                        *assets,
                    ]
                    latest_json_file = base / "latest.json"
                    latest_json_file.write_text(
                        json.dumps({"tag_name": tag, "assets": assets}, indent=2, allow_nan=False),
                        encoding="utf-8",
                    )

                    adapted = base / "install_mycli.sh"
                    adapted.write_text(
                        CLI_INSTALL.read_text(encoding="utf-8").replace("APP_NAME", repo_name),
                        encoding="utf-8",
                    )
                    os.chmod(adapted, stat.S_IRWXU)

                    shim_bin = base / "shim_bin"
                    shim_bin.mkdir()
                    mock_curl = shim_bin / "curl"
                    mock_curl.write_text(
                        "#!/usr/bin/env sh\n"
                        "set -eu\n"
                        "out=''\n"
                        "url=''\n"
                        "while [ $# -gt 0 ]; do\n"
                        "  case \"$1\" in\n"
                        "    -o) out=\"$2\"; shift 2 ;;\n"
                        "    -H) shift 2 ;;\n"
                        "    -*) shift ;;\n"
                        "    *) url=\"$1\"; shift ;;\n"
                        "  esac\n"
                        "done\n"
                        "case \"$url\" in\n"
                        f"  */releases/latest) cat {str(latest_json_file)!r} ;;\n"
                        "  */releases/download/*/*)\n"
                        "    rel=\"${url#*/releases/download/}\"\n"
                        f"    cp {str(base / 'artifacts')!r}/\"$rel\" \"$out\"\n"
                        "    ;;\n"
                        "  *) echo \"unexpected url: $url\" >&2; exit 22 ;;\n"
                        "esac\n",
                        encoding="utf-8",
                    )
                    os.chmod(mock_curl, stat.S_IRWXU)
                    mock_uname = shim_bin / "uname"
                    mock_uname.write_text(
                        "#!/usr/bin/env sh\nif [ \"${1:-}\" = '-m' ]; then echo x86_64; else echo Linux; fi\n",
                        encoding="utf-8",
                    )
                    os.chmod(mock_uname, stat.S_IRWXU)
                    if gawk_bin:
                        posix_awk = shim_bin / "awk"
                        posix_awk.write_text(
                            f"#!/usr/bin/env sh\nexec {gawk_bin!r} --posix --lint=fatal \"$@\"\n",
                            encoding="utf-8",
                        )
                        os.chmod(posix_awk, stat.S_IRWXU)

                    install_dir = base / "installed_bin"
                    env = {
                        **os.environ,
                        "PATH": f"{shim_bin}:{os.environ.get('PATH', '')}",
                        "APP_INSTALL_DIR": str(install_dir),
                    }
                    proc = subprocess.run(["sh", str(adapted)], env=env, capture_output=True, text=True, check=False)
                    self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
                    self.assertIn(f"Installed {expected_ver_out}", proc.stdout)

        # 2. SIGINT during download must exit with 130 (never continue) and remove temp dir.
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            tmp_parent = base / "tmp_parent"
            tmp_parent.mkdir()
            adapted = base / "install_mycli.sh"
            adapted.write_text(
                CLI_INSTALL.read_text(encoding="utf-8").replace("APP_NAME", "mycli"),
                encoding="utf-8",
            )
            os.chmod(adapted, stat.S_IRWXU)
            shim_bin = base / "shim_bin"
            shim_bin.mkdir()
            asset_url = "https://github.com/jukefr/mycli/releases/download/v1.0.0/mycli-v1.0.0-x86_64-unknown-linux-musl.tar.gz"
            mock_curl = shim_bin / "curl"
            mock_curl.write_text(
                "#!/usr/bin/env sh\n"
                "set -eu\n"
                "url=''\n"
                "while [ $# -gt 0 ]; do\n"
                "  case \"$1\" in\n"
                "    -o|-H) shift 2 ;;\n"
                "    -*) shift ;;\n"
                "    *) url=\"$1\"; shift ;;\n"
                "  esac\n"
                "done\n"
                "case \"$url\" in\n"
                f"  */releases/latest) printf '%s' '{{\"assets\":[{{\"browser_download_url\":\"{asset_url}\"}}]}}' ;;\n"
                "  *.tar.gz) kill -INT \"$PPID\"; exit 0 ;;\n"
                "  *) exit 22 ;;\n"
                "esac\n",
                encoding="utf-8",
            )
            os.chmod(mock_curl, stat.S_IRWXU)
            mock_uname = shim_bin / "uname"
            mock_uname.write_text(
                "#!/usr/bin/env sh\nif [ \"${1:-}\" = '-m' ]; then echo x86_64; else echo Linux; fi\n",
                encoding="utf-8",
            )
            os.chmod(mock_uname, stat.S_IRWXU)
            env = {
                **os.environ,
                "TMPDIR": str(tmp_parent),
                "PATH": f"{shim_bin}:{os.environ.get('PATH', '')}",
                "APP_INSTALL_DIR": str(base / "installed_bin"),
            }
            proc = subprocess.run(["sh", str(adapted)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 130, msg=proc.stdout + proc.stderr)
            self.assertEqual(list(tmp_parent.iterdir()), [], msg="Temp directory must be cleaned up on SIGINT")

    def test_cli_app_yaml_assets_are_valid_and_follow_ci_hardening(self) -> None:
        try:
            import yaml  # type: ignore
        except ImportError:
            self.skipTest("PyYAML not installed")

        bug_report = yaml.safe_load((REPO_ROOT / "cli-app" / "assets" / "bug_report.yml").read_text(encoding="utf-8"))
        self.assertIsInstance(bug_report, dict)
        self.assertIn("body", bug_report)
        self.assertGreater(len(bug_report["body"]), 0)

        workflow = yaml.safe_load((REPO_ROOT / "cli-app" / "assets" / "release-workflow.yml").read_text(encoding="utf-8"))
        self.assertIsInstance(workflow, dict)
        self.assertEqual(workflow.get("permissions"), {"contents": "read"})
        jobs = workflow["jobs"]
        self.assertNotIn("container", jobs["build-linux-musl"])
        self.assertEqual(jobs["publish"].get("permissions"), {"contents": "write"})
        publish_runs = "\n".join(step.get("run", "") for step in jobs["publish"]["steps"])
        self.assertIn("--prerelease", publish_runs)
        self.assertIn("--repo", publish_runs)
        publish_envs = {
            k: v
            for step in jobs["publish"]["steps"]
            for k, v in (step.get("env") or {}).items()
        }
        self.assertIn("GH_REPO", publish_envs)

        # Every shell `run:` step in the workflow must pass `bash -n`.
        for job_name, job in jobs.items():
            for idx, step in enumerate(job.get("steps", [])):
                run_body = step.get("run")
                if not run_body:
                    continue
                chk = subprocess.run(
                    ["bash", "-n"],
                    input=run_body,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(chk.returncode, 0, msg=f"Syntax error in {job_name} step {idx}: {chk.stderr}")

    def test_release_workflow_static_binary_check_fails_closed_and_packages_static_elf(self) -> None:
        try:
            import yaml  # type: ignore
        except ImportError:
            self.skipTest("PyYAML not installed")
        if not shutil.which("readelf"):
            self.skipTest("readelf not installed")

        workflow = yaml.safe_load((REPO_ROOT / "cli-app" / "assets" / "release-workflow.yml").read_text(encoding="utf-8"))
        verify_steps = [
            step["run"]
            for step in workflow["jobs"]["build-linux-musl"]["steps"]
            if step.get("name") == "Verify static binary, package archive, and checksum"
        ]
        self.assertEqual(len(verify_steps), 1)
        verify_script = verify_steps[0]

        gawk_bin = shutil.which("gawk")
        gcc_bin = shutil.which("gcc")
        compiled_cache: dict[str, Path] = {}
        compile_td = tempfile.TemporaryDirectory()
        self.addCleanup(compile_td.cleanup)
        if gcc_bin:
            cdir = Path(compile_td.name)
            src = cdir / "main.c"
            src.write_text("int main(void) { return 0; }\n", encoding="utf-8")
            compile_specs = {
                "relocatable_o": [gcc_bin, "-c", str(src), "-o", str(cdir / "main.o")],
                "shared_so": [gcc_bin, "-shared", "-fPIC", str(src), "-o", str(cdir / "libmain.so")],
                "shared_nostdlib_so": [gcc_bin, "-shared", "-fPIC", "-nostdlib", str(src), "-o", str(cdir / "libnostd.so")],
                "shared_with_entry_needed": [
                    gcc_bin,
                    "-shared",
                    "-fPIC",
                    "-Wl,-e,main",
                    str(src),
                    "-o",
                    str(cdir / "libentry.so"),
                ],
                "dynamic_glibc": [gcc_bin, str(src), "-o", str(cdir / "dyn_glibc")],
                "dynamic_musl_interp_only": [
                    gcc_bin,
                    "-nostdlib",
                    "-e",
                    "main",
                    str(src),
                    "-Wl,--dynamic-linker=/lib/ld-musl-x86_64.so.1",
                    "-o",
                    str(cdir / "dyn_musl_interp"),
                ],
                "static_non_pie": [gcc_bin, "-static", str(src), "-o", str(cdir / "static_nopie")],
                "static_pie": [gcc_bin, "-static-pie", str(src), "-o", str(cdir / "static_pie")],
            }
            for key, cmd in compile_specs.items():
                res = subprocess.run(cmd, capture_output=True, text=True, check=False)
                if res.returncode == 0:
                    compiled_cache[key] = Path(cmd[-1])

        def run_verify(setup_binary: str) -> tuple[subprocess.CompletedProcess[str], Path]:
            td = tempfile.TemporaryDirectory()
            self.addCleanup(td.cleanup)
            work = Path(td.name)
            dist = work / "dist"
            dist.mkdir()
            binary = dist / "mycli"

            if setup_binary == "missing":
                pass
            elif setup_binary == "directory":
                binary.mkdir()
            elif setup_binary == "non_exec_elf":
                if "static_non_pie" in compiled_cache:
                    shutil.copy2(compiled_cache["static_non_pie"], binary)
                else:
                    binary.write_bytes(b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 56)
                os.chmod(binary, 0o644)
            elif setup_binary == "shell_script":
                binary.write_text("#!/usr/bin/env sh\necho hi\n", encoding="utf-8")
                os.chmod(binary, 0o755)
            elif setup_binary == "truncated_4byte_elf":
                binary.write_bytes(b"\x7fELF")
                os.chmod(binary, 0o755)
            elif setup_binary == "dummy_64byte_elf":
                binary.write_bytes(b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 56)
                os.chmod(binary, 0o755)
            elif setup_binary == "real_dynamic_ls":
                shutil.copy2("/bin/ls", binary)
                os.chmod(binary, 0o755)
            elif setup_binary in compiled_cache:
                shutil.copy2(compiled_cache[setup_binary], binary)
                os.chmod(binary, 0o755)
            else:
                raise AssertionError(f"Unknown or unavailable fixture: {setup_binary}")

            env = {
                **os.environ,
                "APP_NAME": "mycli",
                "TAG": "v1.0.0",
                "TARGET": "x86_64-unknown-linux-musl",
            }
            if gawk_bin:
                shim = work / "shim"
                shim.mkdir()
                posix_awk = shim / "awk"
                posix_awk.write_text(
                    f"#!/usr/bin/env sh\nexec {gawk_bin!r} --posix --lint=fatal \"$@\"\n",
                    encoding="utf-8",
                )
                os.chmod(posix_awk, 0o755)
                env["PATH"] = f"{shim}:{os.environ.get('PATH', '')}"

            proc = subprocess.run(
                ["bash", "-eo", "pipefail", "-c", verify_script],
                cwd=str(work),
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            return proc, dist

        # Fail-closed non-compiled cases (including truncated 4-byte \x7fELF and 64-byte dummy header that fooled ldd).
        fail_cases: list[tuple[str, str]] = [
            ("missing", "expected executable binary"),
            ("directory", "expected executable binary"),
            ("non_exec_elf", "expected executable binary"),
            ("shell_script", "not a valid ELF binary"),
            ("truncated_4byte_elf", "not a valid ELF binary"),
            ("dummy_64byte_elf", "not an ELF executable"),
        ]
        if Path("/bin/ls").is_file():
            fail_cases.append(("real_dynamic_ls", "dynamically linked"))
        for key, expected_err in (
            ("relocatable_o", "not an ELF executable"),
            ("shared_so", "not an ELF executable"),
            ("shared_nostdlib_so", "not an ELF executable"),
            ("shared_with_entry_needed", "dynamic shared library dependencies"),
            ("dynamic_glibc", "dynamically linked"),
            # Regresses the ldd false-pass where PT_INTERP without DT_NEEDED printed `statically linked`.
            ("dynamic_musl_interp_only", "dynamically linked"),
        ):
            if key in compiled_cache:
                fail_cases.append((key, expected_err))

        for setup_mode, expected_err in fail_cases:
            with self.subTest(fail_case=setup_mode):
                proc, dist = run_verify(setup_mode)
                self.assertNotEqual(proc.returncode, 0, msg=f"{setup_mode} must fail closed")
                self.assertIn(expected_err, proc.stderr)
                self.assertEqual(list(dist.glob("*.tar.gz")), [])

        # Passing cases: real static non-PIE and real static-PIE executables.
        pass_modes = [m for m in ("static_non_pie", "static_pie") if m in compiled_cache]
        self.assertTrue(pass_modes, msg="Expected gcc to build at least one real static ELF fixture")
        for setup_mode in pass_modes:
            with self.subTest(pass_case=setup_mode):
                proc, dist = run_verify(setup_mode)
                self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
                tb = dist / "mycli-v1.0.0-x86_64-unknown-linux-musl.tar.gz"
                sums = dist / "SHA256SUMS-x86_64-unknown-linux-musl.txt"
                self.assertTrue(tb.is_file())
                self.assertTrue(sums.is_file())
                chk = subprocess.run(
                    ["sha256sum", "-c", sums.name],
                    cwd=str(dist),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(chk.returncode, 0, msg=chk.stdout + chk.stderr)

    def test_release_workflow_publish_steps_merge_checksums_and_pass_repo_flag(self) -> None:
        try:
            import yaml  # type: ignore
        except ImportError:
            self.skipTest("PyYAML not installed")

        workflow = yaml.safe_load((REPO_ROOT / "cli-app" / "assets" / "release-workflow.yml").read_text(encoding="utf-8"))
        pub_steps = {step["name"]: step for step in workflow["jobs"]["publish"]["steps"] if "name" in step}
        merge_script = pub_steps["Merge SHA256SUMS.txt"]["run"]
        create_script = pub_steps["Create GitHub Release"]["run"]

        for tag, expect_prerelease in (("v1.2.3", False), ("v0.2.0-alpha.1", True)):
            with self.subTest(tag=tag):
                with tempfile.TemporaryDirectory() as td:
                    # Non-git directory: mirrors the publish job which has no actions/checkout.
                    work = Path(td)
                    artifacts = work / "artifacts"
                    artifacts.mkdir()
                    tb = artifacts / f"mycli-{tag}-x86_64-unknown-linux-musl.tar.gz"
                    tb.write_bytes(b"tarball-payload")
                    digest = hashlib.sha256(tb.read_bytes()).hexdigest()
                    (artifacts / "SHA256SUMS-x86_64-unknown-linux-musl.txt").write_text(
                        f"{digest}  {tb.name}\n",
                        encoding="utf-8",
                    )

                    proc_merge = subprocess.run(
                        ["bash", "-eo", "pipefail", "-c", merge_script],
                        cwd=str(work),
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(proc_merge.returncode, 0, msg=proc_merge.stdout + proc_merge.stderr)
                    self.assertTrue((artifacts / "SHA256SUMS.txt").is_file())
                    self.assertEqual(list(artifacts.glob("SHA256SUMS-*.txt")), [])

                    args_log = work / "gh_args.txt"
                    shim = work / "shim"
                    shim.mkdir()
                    mock_gh = shim / "gh"
                    mock_gh.write_text(
                        f"#!/usr/bin/env sh\nprintf '%s\\n' \"$@\" > {str(args_log)!r}\n",
                        encoding="utf-8",
                    )
                    os.chmod(mock_gh, 0o755)
                    env = {
                        **os.environ,
                        "PATH": f"{shim}:{os.environ.get('PATH', '')}",
                        "GH_TOKEN": "fake-token",
                        "GH_REPO": "jukefr/mycli",
                        "GITHUB_REF_NAME": tag,
                    }
                    proc_create = subprocess.run(
                        ["bash", "-eo", "pipefail", "-c", create_script],
                        cwd=str(work),
                        env=env,
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(proc_create.returncode, 0, msg=proc_create.stdout + proc_create.stderr)
                    argv = args_log.read_text(encoding="utf-8").splitlines()
                    self.assertEqual(argv[:3], ["release", "create", tag])
                    self.assertIn("--repo", argv)
                    self.assertEqual(argv[argv.index("--repo") + 1], "jukefr/mycli")
                    self.assertIn("--verify-tag", argv)
                    self.assertIn("artifacts/SHA256SUMS.txt", argv)
                    self.assertEqual("--prerelease" in argv, expect_prerelease)


if __name__ == "__main__":
    unittest.main()
