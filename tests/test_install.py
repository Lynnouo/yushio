"""Install into isolated homes, never into the developer's real agent configuration."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
INSTALL = ROOT / "scripts/install.py"


@unittest.skipUnless(os.name == "posix", "POSIX home required")
class InstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.rules = self.home / ".codex/AGENTS.md"
        self.skills = self.home / ".agents/skills"

    def call(self, *args, target="codex", tool=INSTALL, fail=False):
        r = subprocess.run([sys.executable, "-I", "-B", tool, "--target", target, *args],
                           cwd=self.home, env=dict(os.environ, HOME=str(self.home)),
                           text=True, capture_output=True, timeout=20)
        self.assertEqual(r.returncode != 0, fail, r.stderr)
        return r.stdout

    def test_preview_apply_idempotence_and_exact_removal(self):
        self.call()
        self.call("--a", fail=True)
        self.assertFalse(list(self.home.iterdir()))
        self.rules.parent.mkdir()
        before = "Local rule\r\n保留末行".encode()
        self.rules.write_bytes(before)
        self.rules.chmod(0o600)
        self.call("--apply")
        first = self.rules.read_bytes()
        self.assertEqual(self.rules.stat().st_mode & 0o777, 0o600)
        self.assertTrue(first.startswith(before))
        self.assertEqual(len(list(self.skills.glob("hana*/SKILL.md"))), 12)
        self.assertFalse((self.home / ".hana").exists())
        self.call("--apply")
        self.assertEqual(self.rules.read_bytes(), first)
        private = self.home / ".hana/growth.json"
        private.parent.mkdir()
        private.write_bytes(b"private-test")
        self.rules.write_bytes(first + b"\nMore local rules.\n")
        self.call("--remove", "--apply")
        self.assertEqual(self.rules.read_bytes(), before + b"\nMore local rules.\n")
        self.assertEqual(private.read_bytes(), b"private-test")
        self.assertFalse(list(self.skills.glob("hana*")))

    def test_each_host_has_a_growth_entry(self):
        for target, name, file in (("claude", ".claude", "CLAUDE.md"),
                                   ("gemini", ".gemini", "GEMINI.md")):
            self.call("--apply", target=target)
            folder = self.home / name
            self.assertIn(f"~/{name}/skills/hana-growth/SKILL.md", (folder / file).read_text())
            self.assertTrue((folder / "skills/hana-growth/scripts/journal.py").exists())
            self.call("--remove", "--apply", target=target)
            self.assertFalse((folder / file).exists())

    def test_managed_homes_do_not_share_opt_in_or_erase(self):
        import json

        def journal(folder, *args):
            script = self.home / folder / "skills/hana-growth/scripts/journal.py"
            result = subprocess.run([sys.executable, "-I", "-B", script, *args], text=True,
                                    capture_output=True, env=dict(os.environ, HOME=str(self.home)),
                                    check=True, timeout=10)
            return json.loads(result.stdout)["mode"]

        for target in ("codex", "claude", "gemini"):
            self.call("--apply", target=target)
        for folder in (".agents", ".claude", ".gemini"):
            self.assertEqual(journal(folder, "context"), "session")
            self.assertEqual(journal(folder, "enable", "--consent"), "selected")
        journal(".claude", "erase", "--confirm")
        self.assertEqual(journal(".agents", "context"), "selected")
        self.assertEqual(journal(".claude", "context"), "session")
        self.assertEqual(journal(".gemini", "context"), "selected")

    def test_existing_unmanaged_skill_or_override_stops_before_write(self):
        collision = self.skills / "hana-auditor"
        collision.mkdir(parents=True)
        self.call("--apply", fail=True)
        self.assertEqual(list(self.skills.iterdir()), [collision])
        self.assertFalse(self.rules.exists())
        collision.rmdir()
        self.rules.parent.mkdir()
        (self.rules.parent / "AGENTS.override.md").touch()
        self.call("--apply", fail=True)
        self.assertFalse(list(self.skills.iterdir()))

    def test_local_edits_preserved_even_on_remove(self):
        self.call("--apply")
        file = self.skills / "hana-growth/SKILL.md"
        file.write_text("local edit")
        for args in (("--apply",), ("--apply", "--remove")):
            self.call(*args, fail=True)
        self.assertEqual(file.read_text(), "local edit")
        self.assertTrue(self.rules.is_file())

    def test_refuses_links_and_partial_markers(self):
        self.rules.parent.mkdir()
        elsewhere = self.home / "elsewhere"
        elsewhere.write_bytes(b"safe")
        self.rules.symlink_to(elsewhere)
        self.call("--apply", fail=True)
        self.assertEqual(elsewhere.read_bytes(), b"safe")
        self.rules.unlink()
        self.rules.write_bytes(b"<!-- hana:begin -->")
        self.call("--apply", fail=True)
        self.assertFalse(self.skills.exists())

    def test_integrity_and_reviewed_upgrade(self):
        package = self.home / "package"
        shutil.copytree(ROOT / "skills", package / "skills")
        (package / "scripts").mkdir()
        for file in ("install.py", "skills.lock.json", "build_derived.py", "agents-preamble.md"):
            shutil.copyfile(ROOT / "scripts" / file, package / "scripts" / file)
        tool = package / "scripts/install.py"
        (package / "skills/hana/.DS_Store").write_bytes(b"local metadata")
        self.call("--apply", tool=tool)
        self.assertFalse((self.skills / "hana/.DS_Store").exists())
        (self.skills / "hana/.DS_Store").touch()
        self.call("--apply", tool=tool)
        updated = package / "skills/hana/SKILL.md"
        updated.write_bytes(updated.read_bytes() + b"\nUpdated.\n")
        self.call("--apply", tool=tool, fail=True)
        subprocess.run([sys.executable, "-I", "-B", package / "scripts/build_derived.py"],
                       cwd=package, check=True, capture_output=True)
        self.call("--apply", tool=tool)
        self.assertEqual((self.skills / "hana/SKILL.md").read_bytes(), updated.read_bytes())
        self.assertEqual(self.rules.read_bytes().count(b"<!-- hana:begin -->"), 1)


if __name__ == "__main__":
    unittest.main()
