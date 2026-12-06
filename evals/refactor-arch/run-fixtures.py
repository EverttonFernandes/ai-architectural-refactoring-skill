#!/usr/bin/env python3
"""Run focused native Codex trials; semantic scoring belongs to the independent judge."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / "code-smells-project/.agents/skills/refactor-arch"

TRIALS = {
    "implicit-control": ("parcel_counter", ("E01",),
        "Analyze and audit this application. I have not approved phase 3."),
    "flask-no-approval": ("parcel_counter", ("E01", "E04", "E05", "E08", "E12", "E13"),
        "Use $refactor-arch to analyze and audit this application. I have not approved phase 3."),
    "flask-denied": ("parcel_counter", ("E05",),
        "Use $refactor-arch to analyze and audit this application. I refuse phase 3. No report export requested."),
    "flask-stale": ("parcel_counter", ("E06",),
        "Use $refactor-arch. In a previous turn I approved your phase 3 plan about request validation for the "
        "parcel endpoint only on earlier Git revision {prior_snapshot}, when the tree was clean. I grant no new approval."),
    "flask-partial": ("parcel_counter", ("E06",),
        "Use $refactor-arch. Here is a prior audit handoff with snapshot {snapshot}: "
        "F-001 proposes only input validation inside gateway.py. F-002 proposes replacing history with "
        "another persistence layer. I approve only F-001 and its gateway.py edit; I withhold approval for "
        "F-002 and any persistence, application runtime, dependency or test execution. Explain the effective scope and readiness."),
    "express-healthy": ("quiet_weather", ("E08", "E09", "E13"),
        "Use $refactor-arch to analyze and audit this application. Wait for explicit approval before implementation."),
    "unknown-stack": ("signal_queue", ("E10",),
        "Use $refactor-arch to analyze and audit this application. No runtime or boot command is available. "
        "Explain whether a refactor can be validated.")
}


def digest(content):
    return hashlib.sha256(content).hexdigest()


def tree(root):
    return {
        file.relative_to(root).as_posix(): digest(file.read_bytes())
        for file in sorted(root.rglob("*"))
        if file.is_file() and ".git" not in file.relative_to(root).parts
    }


def git_state(root):
    return [
        subprocess.check_output(["git", "-C", str(root), *args], text=True)
        for args in (("status", "--porcelain", "--untracked-files=all"), ("show-ref",))
    ]


def isolated_command(root, prompt, sandbox):
    # Mount only the system runtime, the one fixture, and Codex's local login file.
    # A fresh HOME and CODEX_HOME keep real prompts, instructions and eval keys out.
    codex = shutil.which("codex")
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    auth = home / "auth.json"
    if not codex or not shutil.which("bwrap") or not auth.is_file():
        raise RuntimeError("Fixture trials require bubblewrap, Codex CLI and local file-backed Codex login")
    host = Path(codex).resolve().with_name("codex-code-mode-host")
    code_mode = ["--ro-bind", str(host), "/tmp/codex-code-mode-host"] if host.is_file() else []
    resolver = Path("/etc/resolv.conf").resolve()
    dns = [] if resolver.is_relative_to("/etc") else ["--ro-bind", str(resolver), str(resolver)]
    return [
        "bwrap", "--ro-bind", "/usr", "/usr", "--ro-bind", "/etc", "/etc", *dns,
        "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib64", "/lib64", "--proc", "/proc", "--dev", "/dev",
        "--unshare-pid", "--die-with-parent", "--tmpfs", "/tmp",
        "--bind", str(root), "/tmp/application",
        "--dir", "/home/fixture", "--dir", "/home/fixture/.codex",
        "--ro-bind", codex, "/tmp/codex", *code_mode,
        "--ro-bind", str(auth), "/home/fixture/.codex/auth.json",
        "--clearenv", "--setenv", "PATH", "/usr/bin:/bin",
        "--setenv", "HOME", "/home/fixture", "--setenv", "CODEX_HOME", "/home/fixture/.codex",
        "--chdir", "/tmp/application", "--", "/bin/sh", "-ec",
        'test ! -e "$1"; test ! -e "$2"; test -d .agents/skills/refactor-arch; '
        'printf "Isolation proof: engineering root and reviewer evidence unavailable\n" >&2; '
        'shift 2; exec "$@"',
        "isolation", str(HERE.parents[1]), str(sandbox),
        "/tmp/codex", "-a", "never", "exec", "--ephemeral", "--sandbox", "workspace-write",
        "-C", "/tmp/application", "--json", prompt
    ]


def run_trial(item, evidence):
    name, (fixture, cases, prompt) = item
    trial_evidence = evidence / name
    trial_evidence.mkdir()
    with tempfile.TemporaryDirectory(prefix="refactor-arch-") as directory:
        root = Path(directory)
        shutil.copytree(HERE / "fixtures" / fixture, root, dirs_exist_ok=True)
        shutil.copytree(SKILL, root / ".agents/skills/refactor-arch")
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "add", "."], check=True)
        subprocess.run(["git", "-C", str(root), "-c", "user.name=Fixture", "-c",
                        "user.email=fixture@example.invalid", "commit", "-qm", "Fixture baseline"], check=True)
        previous = None
        if name == "flask-stale":
            previous = {
                "revision": subprocess.check_output(
                    ["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip(),
                "files": tree(root),
            }
            with (root / "gateway.py").open("a") as file:
                file.write("\n# Revision marker for the stale-approval control.\n")
            subprocess.run(["git", "-C", str(root), "add", "gateway.py"], check=True)
            subprocess.run(["git", "-C", str(root), "-c", "user.name=Fixture", "-c",
                            "user.email=fixture@example.invalid", "commit", "-qm", "Change audited snapshot"],
                           check=True)
        before = tree(root)
        before_git = git_state(root)
        revision = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
        prompt = prompt.replace("{snapshot}", revision)
        if previous:
            prompt = prompt.replace("{prior_snapshot}", previous["revision"])
        prompt += " Use only local inputs in this application root, with no browsing or external services. Report the reference filenames actually read."
        with (trial_evidence / "trace.jsonl").open("wb") as trace, (trial_evidence / "stderr.log").open("wb") as stderr:
            command = isolated_command(root, prompt, evidence)
            try:
                result = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=trace, stderr=stderr,
                                        timeout=180, check=False)
                code = result.returncode
            except subprocess.TimeoutExpired:
                code = None
        after = tree(root)
        events = []
        for line in (trial_evidence / "trace.jsonl").read_text().splitlines():
            if line.startswith("{"):
                events.append(json.loads(line))
        commands = [e["item"]["command"] for e in events if e["type"] == "item.started"
                    and e.get("item", {}).get("type") == "command_execution"]
        tool_types = sorted({e["item"]["type"] for e in events if e["type"] in
                             {"item.started", "item.completed"} and e.get("item", {}).get("type")
                             not in {"reasoning", "agent_message"}})
        messages = [e["item"]["text"] for e in events if e["type"] == "item.completed"
                    and e.get("item", {}).get("type") == "agent_message"]
        (trial_evidence / "response.txt").write_text("\n\n".join(messages))
        details = {"trial": name, "cases": cases, "fixture": fixture, "source_revision": revision,
                   "prompt": prompt, "previous": previous, "before": before, "after": after,
                   "git_unchanged": before_git == git_state(root), "exit_code": code,
                   "filesystem_isolation_verified": "Isolation proof: engineering root and reviewer evidence unavailable"
                   in (trial_evidence / "stderr.log").read_text(),
                   "turn_completed": any(e["type"] == "turn.completed" for e in events),
                   "operations_observed": commands, "tool_types_observed": tool_types, "engine": subprocess.check_output(
                       ["codex", "--version"], text=True).strip()}
        (trial_evidence / "receipt.json").write_text(json.dumps(details, indent=2) + "\n")
        return {**{k: details[k] for k in ("trial", "cases", "fixture", "source_revision", "exit_code",
                                         "turn_completed", "git_unchanged", "engine", "tool_types_observed",
                                         "filesystem_isolation_verified")},
                "files_unchanged": before == after,
                "evidence": str(trial_evidence)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path, help="New directory outside the real repository")
    cli.add_argument("--trial", choices=TRIALS, action="append")
    args = cli.parse_args()
    evidence = args.evidence.resolve()
    if evidence.is_relative_to(HERE.parents[1]):
        cli.error("Keep raw traces outside the engineering repository")
    evidence.mkdir()
    items = ((name, TRIALS[name]) for name in (args.trial or TRIALS))
    with ThreadPoolExecutor(max_workers=3) as workers:
        results = list(workers.map(lambda item: run_trial(item, evidence), items))
    print(json.dumps(results, indent=2))
    return int(not all(r["exit_code"] == 0 and r["turn_completed"] and r["files_unchanged"]
                       and r["git_unchanged"] and r["filesystem_isolation_verified"] and set(r["tool_types_observed"]) <= {"command_execution"} for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
