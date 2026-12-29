"""Tests for showroom CLI, path selection, and public log SHA-256 verification."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHOWROOM_BIN = ROOT / "showroom"


def load_showroom_module():
    loader = importlib.machinery.SourceFileLoader("showroom_mod", str(SHOWROOM_BIN))
    spec = importlib.util.spec_from_loader("showroom_mod", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["showroom_mod"] = mod
    loader.exec_module(mod)
    return mod


class TestShowroom(unittest.TestCase):
    def test_five_public_tools_defined(self) -> None:
        mod = load_showroom_module()
        slugs = [t.slug for t in mod.TOOLS]
        self.assertEqual(
            slugs,
            ["verdict-bench", "hexbreaker", "robotruth", "sentinel", "starreckon"],
        )
        for t in mod.TOOLS:
            self.assertTrue(t.repo_url.startswith("https://github.com/Alexander-Sorrell-IT/"))

    def test_tracks_cover_all_tools(self) -> None:
        mod = load_showroom_module()
        covered = [s for tr in mod.TRACKS for s in tr.tools]
        self.assertEqual(set(covered), {t.slug for t in mod.TOOLS})
        self.assertEqual(len(covered), len(mod.TOOLS))

    def test_resolve_selection_by_path_and_tool(self) -> None:
        mod = load_showroom_module()
        break_it = mod.resolve_selection(None, "break-it")
        self.assertEqual([t.slug for t in break_it], ["verdict-bench", "hexbreaker"])
        guard_it = mod.resolve_selection(None, "guard-it")
        self.assertEqual([t.slug for t in guard_it], ["robotruth", "sentinel"])
        prove_it = mod.resolve_selection(None, "prove-it")
        self.assertEqual([t.slug for t in prove_it], ["starreckon"])

        picked = mod.resolve_selection(["5", "hexbreaker", "5"], None)
        self.assertEqual([t.slug for t in picked], ["starreckon", "hexbreaker"])

    def test_cli_list_runs(self) -> None:
        res = subprocess.run(
            [sys.executable, str(SHOWROOM_BIN), "--list"],
            capture_output=True,
            text=True,
            check=True,
        )
        for slug in ("verdict-bench", "hexbreaker", "robotruth", "sentinel", "starreckon"):
            self.assertIn(slug, res.stdout)
        for track in ("break-it", "guard-it", "prove-it"):
            self.assertIn(track, res.stdout)

    def test_verify_public_logs_passes_when_present(self) -> None:
        if not (ROOT / "logs" / "SHA256SUMS").exists():
            self.skipTest("logs/ not captured yet")
        res = subprocess.run(
            [sys.executable, str(SHOWROOM_BIN), "--verify-logs"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertIn("VERIFIED INTACT", res.stdout)

    def test_verify_detects_tampered_log(self) -> None:
        mod = load_showroom_module()
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            logs_dir = base / "logs"
            tool_dir = logs_dir / "sentinel"
            tool_dir.mkdir(parents=True)
            log_file = tool_dir / "run.log"
            log_file.write_text("original output\n", encoding="utf-8")
            good_sha = mod.sha256_file(log_file)

            manifest = {
                "schema_version": 1,
                "captured_utc": "2026-12-29T00:00:00Z",
                "github_account": "Alexander-Sorrell-IT",
                "tools": [
                    {
                        "slug": "sentinel",
                        "commit_sha": "abc123456789",
                        "passed": True,
                        "steps": [{"label": "test", "command": "x", "exit_code": 0, "duration_s": 0.1}],
                        "log_file": "logs/sentinel/run.log",
                        "log_sha256": good_sha,
                        "log_bytes": log_file.stat().st_size,
                    }
                ],
            }
            manifest_path = logs_dir / "manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            sha_path = logs_dir / "SHA256SUMS"
            sha_path.write_text(
                f"{good_sha}  logs/sentinel/run.log\n"
                f"{mod.sha256_file(manifest_path)}  logs/manifest.json\n",
                encoding="utf-8",
            )

            # Tamper with the log
            log_file.write_text("tampered output\n", encoding="utf-8")

            orig_here, orig_logs, orig_man, orig_sha = mod.HERE, mod.LOGS_DIR, mod.MANIFEST_PATH, mod.SHA256_PATH
            try:
                mod.HERE = base
                mod.LOGS_DIR = logs_dir
                mod.MANIFEST_PATH = manifest_path
                mod.SHA256_PATH = sha_path
                rc = mod.verify_public_logs()
            finally:
                mod.HERE, mod.LOGS_DIR, mod.MANIFEST_PATH, mod.SHA256_PATH = orig_here, orig_logs, orig_man, orig_sha

            self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
