"""Isolated behavior tests. All notes are invented and stay inside temporary homes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "skills" / "hana-growth" / "scripts" / "journal.py"


def note(**extra):
    return dict({"topic": "length", "stage": "all", "basis": "stated",
                 "signal": "Short summary requested", "action": "Summarize",
                 "check": "Fewer clarification rounds"}, **extra)


@unittest.skipUnless(os.name == "posix", "POSIX home required")
class LearningTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.dir = self.home / ".hana"
        self.file = self.dir / "growth-manual.json"
        self.env = dict(os.environ, HOME=str(self.home))

    def call(self, *args, data=None, fail=False):
        proc = subprocess.run([sys.executable, "-I", "-B", str(TOOL), *args],
                              input=json.dumps(data), capture_output=True,
                              cwd=self.home, env=self.env, text=True, timeout=10)
        self.assertEqual(proc.returncode != 0, fail, proc.stderr)
        if fail:
            self.assertFalse(proc.stdout)
            return proc.stderr
        return json.loads(proc.stdout)

    def start(self):
        self.call("enable", "--consent", "--scope", "ongoing")

    def test_session_reads_and_install_cannot_opt_in(self):
        self.assertEqual(self.call("context")["mode"], "session")
        self.call("put", data=note(), fail=True)
        self.call("enable", fail=True)
        self.assertFalse(self.dir.exists())

    def test_narrow_consent_and_private_permissions(self):
        self.call("enable", "--consent")
        self.call("put", data=note(basis="candidate"), fail=True)
        self.call("put", data=note())
        self.assertEqual(self.file.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.dir.stat().st_mode & 0o777, 0o700)
        self.assertEqual([self.file], list(self.dir.iterdir()))

    def test_scope_review_and_expiry(self):
        self.start()
        self.call("put", data=note())
        self.call("put", data=note(stage="explore", action="Show alternatives"))
        self.assertEqual(self.call("context", "--stage", "explore")["adjustments"][0]["action"],
                         "Show alternatives")
        output = self.call("context", "--stage", "deliver")["adjustments"]
        self.assertEqual([i["action"] for i in output], ["Summarize"])
        self.assertNotIn("signal", output[0])
        self.assertEqual(len(self.call("review", "--topic", "length")["entries"]), 2)
        state = json.loads(self.file.read_text())
        for entry in state["entries"].values():
            entry.update(updated="2000-01-01", review="2000-01-02")
        self.file.write_text(json.dumps(state))
        old = self.file.read_bytes()
        self.assertEqual(self.call("context")["adjustments"], [])
        self.assertEqual(self.file.read_bytes(), old)

    def test_hypotheses_evidence_and_revision(self):
        self.start()
        rev = self.call("put", data=note(basis="candidate"))["rev"]
        self.assertFalse(self.call("context")["adjustments"])
        self.call("put", "--expect", rev, data=note(basis="tested"), fail=True)
        tried = note(basis="tested", result="Two independent confirmations",
                     exception="Only with familiar tasks", action="Check exceptions only")
        rev2 = self.call("put", "--expect", rev, data=tried)["rev"]
        self.assertNotEqual(rev, rev2)
        self.call("put", "--expect", rev, data=note(), fail=True)
        self.call("put", data=note(), fail=True)
        self.assertEqual(self.call("context")["adjustments"][0]["action"], tried["action"])
        rev3 = self.call("put", "--expect", rev2, data=note())["rev"]
        self.assertNotIn(tried["action"], self.file.read_text())
        self.call("put", "--expect", rev3, data=tried, fail=True)

    def test_pause_resume_delete(self):
        self.start()
        self.call("put", data=note())
        self.call("put", data=note(stage="explore"))
        self.call("pause")
        self.assertEqual(self.call("context"), {"mode": "paused"})
        self.call("put", data=note(topic="format"), fail=True)
        self.assertEqual(self.call("forget", "length", "--stage", "explore")["forgotten"], 1)
        self.call("resume", "--consent")
        self.assertEqual(len(self.call("context")["adjustments"]), 1)
        self.assertEqual(self.call("forget", "length")["forgotten"], 1)
        self.assertNotIn("Summarize", self.file.read_text())
        self.call("erase", fail=True)
        self.assertTrue(self.file.exists())
        self.call("erase", "--confirm")
        self.assertFalse(self.file.exists())
        self.assertFalse(list(self.dir.iterdir()))

    def test_resume_restores_only_the_previous_scope(self):
        for scope in ("selected", "ongoing"):
            self.call("enable", "--scope", scope, "--consent")
            self.call("pause")
            self.call("pause")
            self.call("enable", "--scope", "ongoing", "--consent", fail=True)
            self.call("resume", fail=True)
            self.call("resume", "--consent", "--scope", "ongoing", fail=True)
            self.assertEqual(self.call("resume", "--consent")["mode"], scope)
            self.call("resume", "--consent", fail=True)
            self.call("erase", "--confirm")

    def test_narrowing_blocks_previous_trials(self):
        self.start()
        self.call("put", data=note(basis="tested", result="Worked twice", exception="Drafts"))
        self.call("put", data=note(topic="format", basis="candidate"))
        self.call("put", data=note(topic="review"))
        self.call("enable", "--consent", "--scope", "selected")
        self.assertEqual([a["topic"] for a in self.call("context")["adjustments"]], ["review"])
        self.assertEqual(self.call("review")["inactive"], 2)
        self.assertEqual(len(self.call("review")["entries"]), 1)
        self.assertEqual(len(self.call("review", "--include-inactive")["entries"]), 3)
        self.call("forget", "length")
        self.assertEqual(self.call("review")["inactive"], 1)

    def test_scope_change_can_correct_without_unhiding(self):
        self.start()
        trial = note(stage="build", basis="tested", result="Prior result", exception="Draft only")
        rev = self.call("put", data=trial)["rev"]
        self.call("enable", "--consent")
        self.assertEqual(self.call("review", "--topic", "other")["inactive"], 0)
        view = self.call("review", "--topic", "length")
        self.assertNotIn("Prior result", str(view))
        self.assertEqual(view["inactive_revisions"], [{"stage": "build", "rev": rev}])
        self.call("put", "--expect", rev, data=note(stage="build", action="List exceptions"))
        self.assertNotIn("Prior result", self.file.read_text())
        self.assertEqual(self.call("context", "--stage", "build")["adjustments"][0]["action"],
                         "List exceptions")

    def test_stated_beats_trial_and_options_must_be_explicit(self):
        self.call("enable", "--c", fail=True)
        self.start()
        self.call("put", data=note())
        self.call("put", data=note(stage="decide", basis="tested", result="Worked twice",
                                  action="Long comparison", exception="Previews only"))
        self.assertEqual(self.call("context", "--stage", "decide")["adjustments"][0]["action"],
                         "Summarize")
        self.call("review", "--i", fail=True)
        self.call("erase", "--c", fail=True)
        self.assertTrue(self.file.exists())

    def test_refuse_public_or_redirected_storage(self):
        (self.home / ".git").mkdir()
        self.call("enable", "--consent", fail=True)
        self.assertFalse(self.dir.exists())
        (self.home / ".git").rmdir()
        target = self.home / "elsewhere"
        target.mkdir(mode=0o700)
        self.dir.symlink_to(target, target_is_directory=True)
        self.call("enable", "--consent", fail=True)
        self.dir.unlink()
        self.dir.mkdir(mode=0o700)
        self.file.symlink_to(target / "unknown")
        self.call("enable", "--consent", fail=True)
        self.assertFalse(list(target.iterdir()))
        self.file.unlink()
        self.start()
        self.file.chmod(0o644)
        self.call("context", fail=True)

    def test_invalid_content_never_echoed(self):
        self.start()
        for sample in ("a" + "@" + "example.invalid", "1234567890", "one\ntwo",
                       "https" + "://example.invalid", "x" * 150, "abc" + "\u202e" + "x"):
            self.assertNotIn(sample, self.call("put", data=note(action=sample), fail=True))
        self.call("put", data=note(unknown="field"), fail=True)
        self.call("put", data=note(topic="case-" + "3" * 12), fail=True)
        self.call("put", "--days", "0", data=note(), fail=True)
        self.assertFalse(self.call("review")["entries"])
        self.file.write_text("invalid record")
        self.call("put", data=note(), fail=True)
        self.assertEqual(self.file.read_text(), "invalid record")

    def test_clear_after_interrupted_write_and_never_delete_foreign_files(self):
        self.start()
        self.call("put", data=note())
        # Simulate the process disappearing immediately before the atomic rename.
        simulated = ("import os, runpy, sys; mod = runpy.run_path(sys.argv[1]); "
                     "os.replace = lambda *a: os._exit(42); sys.argv = ['test', 'put']; mod['main']()")
        crashed = subprocess.run([sys.executable, "-I", "-B", "-c", simulated, TOOL],
                                 input=json.dumps(note(topic="second")), cwd=self.home,
                                 env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(crashed.returncode, 42)
        pending = self.dir / ("." + self.file.name + ".hana-pending")
        self.assertIn("second", pending.read_text())
        unrelated = self.dir / ".growth-old"
        unrelated.write_text("untouched")
        self.call("erase", "--confirm")
        self.assertEqual(list(self.dir.iterdir()), [unrelated])
        self.start()
        pending.symlink_to(unrelated)
        self.call("erase", "--confirm", fail=True)
        self.assertEqual(unrelated.read_text(), "untouched")
        self.assertTrue(self.file.exists())

    def test_concurrent_updates_are_not_lost(self):
        self.start()
        children = [subprocess.Popen([sys.executable, "-I", "-B", str(TOOL), "put"],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, cwd=self.home, env=self.env, text=True)
                    for _ in range(4)]
        for i, child in enumerate(children):
            child.stdin.write(json.dumps(note(topic="task-" + str(i))))
            child.stdin.close()
            child.stdin = None
        for child in children:
            _, err = child.communicate(timeout=10)
            self.assertEqual(child.returncode, 0, err)
        self.assertEqual(len(self.call("review")["entries"]), 4)


if __name__ == "__main__":
    unittest.main()
