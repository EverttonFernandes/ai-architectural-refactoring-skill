"""Controlled scenarios. All writes and Git operations use disposable fixtures."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ENGINEERING = Path(__file__).resolve().parent


class HarnessTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.sandbox = Path(self.temp.name)
        self.root = self.sandbox / "workspace"
        self.root.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Harness Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        shutil.copytree(ENGINEERING.parent / "specs", self.root / "specs")
        (self.root / "engineering").mkdir()
        self.script = self.root / "engineering/harness.py"
        shutil.copyfile(ENGINEERING / "harness.py", self.script)
        (self.root / "README.md").write_text("fixture\n")
        self.git("add", ".")
        self.git("commit", "-qm", "docs(foundation): criar cenário isolado")
        self.git("tag", "-a", "v1.0.0", "-m", "fixture")
        self.state = self.root / "engineering/state.json"
        saved_state = json.loads((ENGINEERING / "state.json").read_text())
        # Fixture repositories never inherit worktree-bound maintenance receipts.
        data = {field: saved_state[field] for field in ("schema", "limits", "milestones")}
        data["milestones"]["M0"]["release"]["commit"] = self.git("rev-parse", "HEAD")
        for key, milestone in data["milestones"].items():
            if key == "M0":
                continue
            data["milestones"][key] = {
                field: milestone[field] for field in ("plan", "depends_on", "requirements")
            } | {"status": "PENDING", "attempts": {}, "approvals": {}, "history": []}
        self.state.write_text(json.dumps(data))
        self.plan = self.sandbox / "plan.json"
        self.plan.write_text(json.dumps({"executor": "executor", "criteria": ["criterion"],
                                         "checks": ["check"], "scope": ["README.md"]}))

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, "-B", self.script, *map(str, args)],
                                cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def approval(self, gate, *args, code=0):
        return self.cli("approve", "M1", gate, "--reference", "human fixture",
                        "--scope", "fixture scope", *args, code=code)

    def start(self):
        self.approval("start")
        self.cli("start", "M1", self.plan)

    def set_elapsed_minutes(self, minutes):
        data = json.loads(self.state.read_text())
        data["milestones"]["M1"]["budget"] = {"used_seconds": minutes * 60, "active_at": None}
        self.state.write_text(json.dumps(data))

    def check(self, name, exit_code=0):
        return self.cli("run", "M1", "check", self.sandbox / name, "--",
                        sys.executable, "-c", f"print('fixture evidence'); raise SystemExit({exit_code})",
                        code=int(bool(exit_code)))

    def review(self, result, reviewer="judge", code=0):
        handoff = self.cli("handoff")
        report = self.sandbox / "review.json"
        report.write_text(json.dumps({"candidate": handoff["candidate"], "reviewer": reviewer,
                                      "results": {"criterion": {"status": result, "evidence": "fixture evidence",
                                                                "cause": "fixture failure", "acceptance": "check passes"}}}))
        return self.cli("review", "M1", report, code=code)

    def test_eligibility_dependencies_and_approval(self):
        result = self.cli("next")
        self.assertEqual((result["milestone"], result["action"], result["gate"]),
                         ("M1", "request-human-approval", "start"))
        self.cli("start", "M2", self.plan, code=2)
        self.cli("start", "M1", self.plan, code=2)
        self.assertNotIn("context", result)

    def test_resume_after_interruption(self):
        self.start()
        self.check("before")
        self.assertEqual(self.cli("next")["action"], "resume")
        self.cli("submit", "M1")
        self.assertEqual(self.cli("next")["action"], "independent-review")
        self.assertEqual(self.cli("handoff")["checks"]["check"]["exit_code"], 0)

    def test_submit_uses_minutes_and_blocks_after_deadline(self):
        self.start()
        self.set_elapsed_minutes(46)
        self.assertIn("time budget", self.cli("submit", "M1", code=2)["blocked"])
        self.set_elapsed_minutes(2)
        self.check("within-budget")
        self.cli("submit", "M1")

    def test_maintenance_freezes_milestone_and_requires_separate_review(self):
        self.start()
        self.check("before-maintenance", 1)
        self.cli("submit", "M1")
        self.review("FAIL")
        self.script.write_text(self.script.read_text() + "\n")
        self.cli("maintenance-open", "--reference", "authorized fixture",
                 "--resume-window", " ", "engineering/harness.py", code=2)
        self.cli("maintenance-open", "--reference", "authorized fixture",
                 "--resume-window", "human fixture authorizes one bounded recovery", "engineering/harness.py")
        self.assertEqual(self.cli("next")["action"], "resume-maintenance")
        self.cli("submit", "M1", code=2)
        report = self.sandbox / "maintenance-review.json"
        report.write_text("{}")
        self.cli("maintenance-review", report, code=2)

        # Simulate an isolated runner receipt without running this test recursively.
        data = json.loads(self.state.read_text())
        log = self.sandbox / "maintenance.log"
        log.write_text("fixture test output")
        paths = {"engineering/harness.py": "0:" + hashlib.sha256(self.script.read_bytes()).hexdigest()}
        digest = hashlib.sha256(log.read_bytes()).hexdigest()
        data["maintenance"].update(status="TESTED", tests=[
            {"output": str(log), "sha256": digest, "exit_code": 0, "paths": paths},
        ])
        self.state.write_text(json.dumps(data))
        handoff = self.cli("maintenance-handoff")
        self.assertEqual(handoff["test"]["paths"], paths)
        self.assertNotIn("history", handoff)
        self.assertEqual(handoff["resume_window_authorization"], "human fixture authorizes one bounded recovery")
        self.assertEqual(self.cli("next")["next"], "independent-review")
        verdict = {"paths": paths, "test_sha256": digest, "reviewer": "executor",
                   "verdict": "APPROVED", "evidence": "fixture test receipt"}
        report.write_text(json.dumps(verdict))
        self.cli("maintenance-review", report, code=2)
        verdict["reviewer"] = "independent-fixture"
        report.write_text(json.dumps(verdict))
        self.set_elapsed_minutes(46)
        self.assertEqual(self.cli("maintenance-review", report)["action"], "resume-milestone")
        self.approval("correction")
        self.cli("correct", "M1")
        self.cli("repair", "M1")
        self.check("m1")
        self.cli("submit", "M1")
        self.assertEqual(self.cli("handoff")["required_checks"], ["check"])
        self.assertEqual(self.cli("handoff")["scope"], ["README.md"])
        self.script.write_text(self.script.read_text() + "\n")
        self.assertIn("maintenance files changed", self.cli("next", code=2)["blocked"])

    def test_failed_check_cannot_be_approved_or_released(self):
        self.start()
        self.check("failed", 1)
        self.cli("submit", "M1")
        self.review("PASS", code=2)
        self.approval("release", "--version", "v1.1.0", code=2)
        self.cli("release", "M1", "v1.1.0", code=2)

    def test_separation_and_selective_context(self):
        self.start()
        context = self.cli("next")["context"]
        self.assertEqual(context, ["specs/milestones/milestone-1.md"])
        self.check("passed")
        self.cli("submit", "M1")
        handoff = self.cli("handoff")
        self.assertNotIn("executor", handoff)
        self.assertNotIn("history", handoff)
        self.assertNotIn("gabarito", json.dumps(handoff))
        self.review("PASS", reviewer="executor", code=2)
        self.review("PASS")
        self.assertEqual(self.cli("next")["gate"], "release")

    def test_correction_and_bounded_retries(self):
        self.start()
        self.set_elapsed_minutes(2)
        correction = self.root / "specs/milestones/milestone-fix-1.md"
        for attempt in range(4):
            self.check(f"failure-{attempt}", 1)
            self.cli("submit", "M1")
            self.review("FAIL")
            if attempt == 0:
                self.cli("correct", "M1", code=2)
                self.approval("correction")
            if attempt == 3:
                self.assertIn("budget", self.cli("correct", "M1", code=2)["blocked"])
                break
            self.cli("correct", "M1")
            self.assertIn("Acceptance: check passes", correction.read_text())
            self.cli("repair", "M1")
        state = json.loads(self.state.read_text())
        self.assertEqual(state["milestones"]["M1"]["attempts"]["criterion"], 3)

    def test_candidate_change_and_scope_guard(self):
        self.start()
        self.check("passed")
        self.cli("submit", "M1")
        (self.root / "README.md").write_text("changed\n")
        self.assertEqual(self.cli("next")["action"], "revalidate")
        self.review("PASS", code=2)
        self.cli("resubmit", "M1", "new in-scope edit")
        (self.root / "unexpected.txt").write_text("outside scope\n")
        self.assertIn("outside approved scope", self.cli("submit", "M1", code=2)["blocked"])

    def test_evidence_tampering_blocks_approval(self):
        self.start()
        result = self.check("passed")
        self.cli("submit", "M1")
        Path(result["output"]).write_text("fabricated evidence\n")
        self.assertIn("artifact", self.review("PASS", code=2)["blocked"])

    def test_evidence_survives_deleted_export(self):
        self.start()
        result = self.check("temporary-export")
        (self.sandbox / "temporary-export").unlink()
        stored = Path(result["output"])
        self.assertTrue(stored.is_relative_to(self.root / ".git/engineering-evidence/objects"))
        self.assertEqual(stored.read_text(), "fixture evidence\n")
        self.cli("submit", "M1")
        self.review("PASS")

    def test_inactive_gap_does_not_exhaust_work_budget(self):
        self.start()
        self.set_elapsed_minutes(2)
        self.cli("heartbeat", "M1")
        data = json.loads(self.state.read_text())
        budget = data["milestones"]["M1"]["budget"]
        budget["active_at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=12)).isoformat()
        self.state.write_text(json.dumps(data))
        pause = self.cli("pause", "M1")
        self.assertEqual(pause["remaining_seconds"], 2520)
        self.assertEqual(self.cli("heartbeat", "M1")["active"], True)
        self.check("after-gap")
        self.cli("submit", "M1")

    def test_interrupted_check_preserves_partial_log_without_passing(self):
        self.start()
        self.check("older-pass")
        data = json.loads(self.state.read_text())
        item = data["milestones"]["M1"]
        prior_used = item["budget"]["used_seconds"]
        stage = self.root / ".git/engineering-evidence/staging/partial"
        stage.write_text("partial evidence\n")
        item["checks_run"] += 1
        item["inflight_check"] = {
            "id": "check", "snapshot": item["checks"]["check"]["snapshot"], "command": ["fixture"],
            "started": (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).isoformat(),
            "timeout": 30, "staging": str(stage),
        }
        self.state.write_text(json.dumps(data))
        self.cli("next")
        saved = json.loads(self.state.read_text())["milestones"]["M1"]
        self.assertNotIn("inflight_check", saved)
        self.assertEqual(saved["checks_run"], 2)
        self.assertEqual(saved["budget"]["used_seconds"], prior_used + 30)
        self.assertEqual(saved["checks"]["check"]["status"], "BLOCKED")
        self.assertEqual(Path(saved["checks"]["check"]["output"]).read_text(), "partial evidence\n")
        self.cli("submit", "M1")
        self.review("PASS", code=2)

    def test_killed_harness_cannot_release_lock_while_check_runs(self):
        self.start()
        data = json.loads(self.state.read_text())
        data["limits"]["max_seconds_per_check"] = 4
        self.state.write_text(json.dumps(data))
        signal_file = self.sandbox / "check-started"
        late_write = self.sandbox / "late-write"
        code = (
            "import sys,time; from pathlib import Path; "
            "print('partial evidence',flush=True); Path(sys.argv[1]).touch(); "
            "time.sleep(12); Path(sys.argv[2]).touch()"
        )
        command = [sys.executable, "-B", str(self.script), "run", "M1", "check",
                   str(self.sandbox / "export"), "--", sys.executable, "-c", code,
                   str(signal_file), str(late_write)]
        process = subprocess.Popen(command, cwd=self.root, stdout=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 5
            while not signal_file.exists() and time.monotonic() < deadline:
                time.sleep(0.025)
            self.assertTrue(signal_file.exists(), "fixture check never started")
            process.kill()
            process.wait(timeout=5)
            self.assertIn("still running", self.cli("next", code=2)["blocked"])
            deadline = time.monotonic() + 6
            while True:
                response = subprocess.run([sys.executable, "-B", self.script, "next"],
                                          cwd=self.root, text=True, capture_output=True)
                if response.returncode == 0 or time.monotonic() >= deadline:
                    break
                time.sleep(0.1)
            self.assertEqual(response.returncode, 0, response.stdout + response.stderr)
            state = json.loads(self.state.read_text())["milestones"]["M1"]
            self.assertEqual(state["checks_run"], 1)
            self.assertNotIn("inflight_check", state)
            self.assertFalse(late_write.exists())
            receipt = state["checks"]["check"]
            self.assertEqual(receipt["status"], "BLOCKED")
            self.assertEqual(Path(receipt["output"]).read_text(), "partial evidence\n")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)

    def test_check_cannot_pass_with_background_writers(self):
        self.start()
        late_write = self.sandbox / "late-descendant-write"
        child = "import sys,time; time.sleep(1); open(sys.argv[1], 'w').write('late'); print('late')"
        parent = (
            "import subprocess,sys; "
            "subprocess.Popen([sys.executable, '-c', sys.argv[1], sys.argv[2]]); "
            "print('leader output', flush=True)"
        )
        result = self.cli("run", "M1", "check", self.sandbox / "export", "--",
                          sys.executable, "-c", parent, child, late_write, code=1)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(Path(result["output"]).read_text(), "leader output\n")
        time.sleep(1.1)
        self.assertFalse(late_write.exists())

    def test_interrupted_maintenance_consumes_attempt_and_retains_evidence(self):
        self.start()
        self.script.write_text(self.script.read_text() + "\n")
        self.cli("maintenance-open", "--reference", "authorized fixture", "engineering/harness.py")
        data = json.loads(self.state.read_text())
        stage = self.root / ".git/engineering-evidence/staging/maintenance-partial"
        stage.parent.mkdir(parents=True)
        stage.write_text("unfinished setup\n")
        paths = {"engineering/harness.py": "0:" + hashlib.sha256(self.script.read_bytes()).hexdigest()}
        data["maintenance"]["inflight"] = {"staging": str(stage), "paths": paths}
        self.state.write_text(json.dumps(data))
        self.assertEqual(self.cli("next")["status"], "OPEN")
        record = json.loads(self.state.read_text())["maintenance"]
        self.assertNotIn("inflight", record)
        self.assertEqual(len(record["tests"]), 1)
        self.assertIsNone(record["tests"][0]["exit_code"])
        self.assertEqual(Path(record["tests"][0]["output"]).read_text(), "unfinished setup\n")
        self.cli("maintenance-handoff", code=2)

    def test_approved_release_advances_next_milestone(self):
        self.start()
        (self.root / "README.md").write_text("reviewed candidate\n")
        self.check("passed")
        self.cli("submit", "M1")
        self.review("PASS")
        self.approval("release", "--version", "v1.1.0")
        (self.root / "CHANGELOG.md").write_text("# Changelog\n\n## [1.1.0] - 2026-12-05\n")
        self.git("add", "README.md", "CHANGELOG.md", "engineering/state.json")
        self.git("commit", "-qm", "docs(foundation): registrar cenário revisado")
        self.git("tag", "-a", "v1.1.0", "-m", "fixture")
        result = self.cli("release", "M1", "v1.1.0")
        self.assertEqual((result["milestone"], result["gate"]), ("M2", "start"))

    def test_eval_bundle_excludes_answer_keys_and_siblings(self):
        paths = ("code-smells-project/app.txt", "code-smells-project/evals/answers.json",
                 "ecommerce-api-legacy/other.txt", "evals/answers.json",
                 "code-smells-project/.agents/skills/refactor-arch/SKILL.md")
        for name in paths:
            file = self.root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("synthetic fixture\n")
        self.git("add", *paths)
        self.git("commit", "-qm", "test(evals): gerar entradas sintéticas")
        destination = self.sandbox / "bundle"
        self.cli("bundle", "code-smells-project", "HEAD", "code-smells-project", "HEAD", destination)
        actual = {f.relative_to(destination).as_posix() for f in destination.rglob("*") if f.is_file()}
        self.assertEqual(actual, {"app.txt", ".agents/skills/refactor-arch/SKILL.md"})

    def test_state_requires_existing_annotated_tag(self):
        self.git("tag", "-d", "v1.0.0")
        self.cli("check", code=2)


if __name__ == "__main__":
    unittest.main()
