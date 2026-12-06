#!/usr/bin/env python3
"""Repository-local checkpoint and evidence gates. Requires Python 3.10+ and Git."""
import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "engineering/state.json"
DONE = {"APPROVED", "RELEASED"}
STATUSES = DONE | {
    "PENDING", "IN_PROGRESS", "VALIDATING", "REJECTED", "FIX_REQUIRED",
    "BLOCKED", "WAITING_HUMAN_APPROVAL",
}
RESULTS = {"PASS", "FAIL", "BLOCKED"}
HEARTBEAT_GRACE_SECONDS = 60
SEMVER = re.compile(r"v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")
COMMIT = re.compile(
    r"(feat|fix|refactor|docs|test|chore|build|ci|perf|style|revert)\([a-z0-9-]+\): \S.*"
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.PIPE).decode().strip()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def write(path, data):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as temp:
        json.dump(data, temp, indent=2, ensure_ascii=False)
        temp.write("\n")
        temp.flush()
        os.fsync(temp.fileno())
    os.replace(temp.name, path)


def clock():
    return dt.datetime.now(dt.timezone.utc)


def evidence_store():
    return Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")) / "engineering-evidence"


def evidence_dir(kind):
    folder = evidence_store() / kind
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    return folder


def preserve_evidence(source):
    contents = source.read_bytes()
    digest = sha(contents)
    target = evidence_dir("objects") / digest
    if not target.exists():
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temp:
            temp.write(contents)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, target)
    require(sha(target.read_bytes()) == digest, "Stored evidence digest mismatch")
    return {"output": str(target), "sha256": digest}


def evidence_path(receipt):
    digest = receipt["sha256"]
    require(re.fullmatch(r"[0-9a-f]{64}", digest), "Invalid evidence digest")
    stored = evidence_store() / "objects" / digest
    path = stored if stored.is_file() else Path(receipt["output"])
    require(path.is_file() and sha(path.read_bytes()) == digest,
            "Validation artifact missing or changed")
    return path


def external_export(value):
    path = Path(value)
    require(path.is_absolute() and (not path.resolve().is_relative_to(ROOT)
            or path.resolve().is_relative_to(evidence_store() / "runs")),
            "Keep raw check output in a private evidence directory")
    require(not os.path.lexists(path), "Evidence export already exists")
    return path


def scope_path(value):
    path = Path(value)
    require(value and not path.is_absolute() and ".." not in path.parts and path.parts,
            f"Expected a repository path: {value}")
    require((ROOT / path).resolve().is_relative_to(ROOT) and ".git" not in path.parts,
            f"Path outside scope: {value}")
    return path


def raw_snapshot():
    paths = git("diff", "--no-renames", "--name-only", "-z", "HEAD").split("\0")
    paths += git("diff", "--cached", "--no-renames", "--name-only", "-z", "HEAD").split("\0")
    paths += git("ls-files", "--others", "--exclude-standard", "-z").split("\0")
    entries = {}
    for name in sorted(set(paths) - {"", "engineering/state.json"}):
        path = ROOT / name
        if path.is_symlink():
            entries[name] = "symlink:" + os.readlink(path)
        elif path.is_file():
            entries[name] = f"{path.stat().st_mode & 0o111}:{sha(path.read_bytes())}"
        elif path.is_dir():
            entries[name] = "directory"
        else:
            entries[name] = "deleted"
    return {"head": git("rev-parse", "HEAD"), "paths": entries}


def committed_entry(path):
    mode = git("ls-tree", "HEAD", "--", path).split()
    if not mode or mode[0] not in {"100644", "100755"}:
        return None
    content = subprocess.check_output(["git", "show", f"HEAD:{path}"], cwd=ROOT)
    return f"{73 if mode[0] == '100755' else 0}:{sha(content)}"


def snapshot():
    view = raw_snapshot()
    maintenance = read(STATE).get("maintenance")
    if maintenance and maintenance["status"] == "APPROVED":
        require(all((view["paths"][p] if p in view["paths"] else committed_entry(p)) == digest
                    for p, digest in maintenance["paths"].items()),
                "Approved maintenance files changed; reopen the maintenance gate")
        view["paths"] = {p: digest for p, digest in view["paths"].items() if p not in maintenance["paths"]}
    return view


def fingerprint():
    return sha(json.dumps(snapshot(), sort_keys=True).encode())


def current(state):
    return next(((key, milestone) for key, milestone in state["milestones"].items()
                 if milestone["status"] != "RELEASED"), (None, None))


def validate(state):
    require(state["schema"] == 1, "Unsupported state schema")
    require(set(state["limits"]) == {
        "max_attempts_per_failure", "max_minutes_per_run",
        "max_seconds_per_check", "max_checks_per_run",
    } and all(type(v) is int and v > 0 for v in state["limits"].values()),
            "Invalid limits")
    require(state["limits"]["max_attempts_per_failure"] <= 3, "Specification limits retries to 3")
    items = state["milestones"]
    require(list(items) == [f"M{i}" for i in range(7)], "Invalid milestone order")
    ids = set(re.findall(r"^\| (R\d{2}) \|", (ROOT / "specs/spec.md").read_text(), re.M))
    previous_version = None
    for i, (key, item) in enumerate(items.items()):
        require(item["status"] in STATUSES, f"{key}: invalid status")
        require(item["plan"] == f"specs/milestones/milestone-{i}.md"
                and (ROOT / item["plan"]).is_file(), f"{key}: plan missing")
        require(item["depends_on"] == ([f"M{i-1}"] if i else []), f"{key}: invalid dependencies")
        require(item["requirements"] and set(item["requirements"]) <= ids, f"{key}: invalid requirements")
        if item["status"] in DONE:
            require(item["verdict"] == "APPROVED" and item.get("evidence"), f"{key}: missing verdict or evidence")
        if item["status"] == "RELEASED":
            require(all(items[dep]["status"] == "RELEASED" for dep in item["depends_on"]),
                    f"{key}: unreleased dependency")
            release = item["release"]
            version = release["version"]
            require(SEMVER.fullmatch(version) and git("cat-file", "-t", f"refs/tags/{version}") == "tag"
                    and git("rev-parse", f"refs/tags/{version}^{{}}") == release["commit"],
                    f"{key}: release disagrees with annotated tag")
            version_parts = tuple(map(int, version[1:].split(".")))
            require(previous_version is None or version_parts > previous_version, f"{key}: version must increase")
            previous_version = version_parts
            git("merge-base", "--is-ancestor", release["commit"], "HEAD")
            for source in item["evidence"]:
                require(git("cat-file", "-t", f"{release['commit']}:{scope_path(source)}") == "blob",
                        f"{key}: evidence missing from release")


def next_action(state):
    key, item = current(state)
    if not key:
        return {"action": "done"}
    status = item["status"]
    gates = {"PENDING": "start", "APPROVED": "release",
             "WAITING_HUMAN_APPROVAL": item.get("waiting")}
    gate = gates.get(status)
    approval = item["approvals"].get(gate)
    if approval and gate == "release" and approval["binding"] != fingerprint():
        approval = None
    if approval and gate == "start" and approval["binding"] != fingerprint():
        approval = None
    if gate and not approval:
        return {"milestone": key, "status": status, "action": "request-human-approval", "gate": gate}
    actions = {"PENDING": "start", "IN_PROGRESS": "resume", "VALIDATING": "independent-review",
               "REJECTED": "plan-correction", "FIX_REQUIRED": "repair", "BLOCKED": "resolve-blocker",
               "WAITING_HUMAN_APPROVAL": "start" if gate == "start" else "release",
               "APPROVED": "release"}
    action = actions[status]
    if status == "VALIDATING" and item["candidate"] != fingerprint():
        action = "revalidate"
    context = [item["plan"]]
    if action == "independent-review":
        context.append(".agents/skills/milestone-judge/SKILL.md")
    if action == "release":
        context.append(".agents/skills/release-manager/SKILL.md")
    if action == "repair":
        context.append(item["correction"])
    return {"milestone": key, "status": status, "action": action, "context": context,
            "requirements": item["requirements"], "blocker": item.get("blocker")}


def check_scope(item, current_snapshot):
    baseline = item["checkpoint"]
    require(baseline["head"] == current_snapshot["head"], "HEAD changed since start")
    for path in baseline["paths"].keys() | current_snapshot["paths"].keys():
        if baseline["paths"].get(path) == current_snapshot["paths"].get(path):
            continue
        if path == item.get("correction"):
            continue
        require(any(Path(path).is_relative_to(Path(prefix)) for prefix in item["scope"]),
                f"Change outside approved scope: {path}")


def validation_ready(item):
    require(item.get("candidate") == fingerprint(), "Candidate changed; revalidate")
    require(all(item["checks"].get(key, {}).get("status") == "PASS"
                and item["checks"][key]["snapshot"] == item["candidate"]
                for key in item["required_checks"]), "Mandatory checks failed, missing, or stale")
    for key in item["required_checks"]:
        evidence_path(item["checks"][key])


def new_budget():
    return {"used_seconds": 0, "active_at": None}


def elapsed_since(stamp):
    return max(0, (clock() - dt.datetime.fromisoformat(stamp)).total_seconds())


def remaining_seconds(state, item):
    budget = item.get("budget")
    if budget is None:
        # Legacy checkpoints have no reliable pause information. Require an
        # explicitly authorized recovery window if the old deadline elapsed.
        elapsed = elapsed_since(item["started"])
    else:
        elapsed = budget["used_seconds"]
        if budget["active_at"]:
            elapsed += min(HEARTBEAT_GRACE_SECONDS, elapsed_since(budget["active_at"]))
    return state["limits"]["max_minutes_per_run"] * 60 - elapsed


def close_activity(item):
    budget = item.get("budget")
    if budget and budget["active_at"]:
        budget["used_seconds"] += min(HEARTBEAT_GRACE_SECONDS, elapsed_since(budget["active_at"]))
        budget["active_at"] = None


def recover_check(item):
    interrupted = item.get("inflight_check")
    if not interrupted:
        return
    result = {"status": "BLOCKED", "exit_code": None, "snapshot": interrupted["snapshot"],
              "command": interrupted["command"], "interrupted": True}
    partial = Path(interrupted["staging"])
    if partial.is_file():
        result.update(preserve_evidence(partial))
    item["checks"][interrupted["id"]] = result
    item["history"].append({"check": interrupted["id"], **result})
    if "budget" in item:
        item["budget"]["used_seconds"] += min(interrupted["timeout"], elapsed_since(interrupted["started"]))
    del item["inflight_check"]


def stop_group(pid):
    try:
        os.killpg(pid, signal.SIGKILL)
        return True
    except ProcessLookupError:
        return False


def guarded_check(timeout, result_path, argv):
    """Keep the lock and stream output until the bounded process group is shut down."""
    code = None
    try:
        with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              start_new_session=True) as child, selectors.DefaultSelector() as stream:
            stream.register(child.stdout, selectors.EVENT_READ)
            deadline = time.monotonic() + timeout
            cleanup_deadline = None
            try:
                while True:
                    now = time.monotonic()
                    if cleanup_deadline is None:
                        code = child.poll()
                        if code is not None or now >= deadline:
                            if stop_group(child.pid) or now >= deadline:
                                code = None
                            cleanup_deadline = now + 1
                    if cleanup_deadline is not None and (not stream.get_map() or now >= cleanup_deadline):
                        break
                    # A quiet process still needs periodic deadline/exit checks.
                    delay = min(0.05, max(0, (cleanup_deadline or deadline) - now))
                    if not stream.get_map():
                        time.sleep(delay)
                        continue
                    for key, _ in stream.select(delay):
                        chunk = os.read(key.fd, 65536)
                        if chunk:
                            sys.stdout.buffer.write(chunk)
                            sys.stdout.buffer.flush()
                        else:
                            stream.unregister(key.fileobj)
            finally:
                stop_group(child.pid)
                child.wait()
    except OSError as error:
        print(f"Check could not start: {error}", file=sys.stderr)
    write(Path(result_path), {"exit_code": code})
    return 0


def execute_bounded(argv, cwd, output, timeout, lock_fd):
    receipt = Path(output.name + ".status")
    command = [sys.executable, "-B", str(Path(__file__).resolve()), "_guarded-check",
               str(timeout), str(receipt), *argv]
    try:
        worker = subprocess.run(command, cwd=cwd, stdout=output, stderr=subprocess.STDOUT,
                                start_new_session=True, pass_fds=(lock_fd,))
        return read(receipt)["exit_code"] if worker.returncode == 0 and receipt.is_file() else None
    except OSError:
        return None
    finally:
        receipt.unlink(missing_ok=True)


def recover_maintenance(pending):
    interrupted = pending.pop("inflight")
    log = Path(interrupted["staging"])
    result = {"exit_code": None, "paths": interrupted["paths"], "interrupted": True}
    if log.is_file():
        result.update(preserve_evidence(log))
    pending.setdefault("tests", []).append(result)
    pending["status"] = "OPEN"


def make_bundle(args):
    projects = {"code-smells-project", "ecommerce-api-legacy", "task-manager-api"}
    require(args.project in projects and args.skill_project in projects, "Use the target and skill project roots")
    destination = Path(args.destination)
    require(destination.is_absolute() and not destination.resolve().is_relative_to(ROOT)
            and not destination.exists(), "Use a new destination outside the engineering workspace")
    blocked = {"evals", "reports", "engineering", "specs", "node_modules", "__pycache__", ".git"}
    skill_root = Path(".agents/skills/refactor-arch")
    files = {}
    for revision, prefix, is_skill in (
        (args.source, Path(args.project), False),
        (args.skill, Path(args.skill_project) / skill_root, True),
    ):
        commit = git("rev-parse", "--verify", f"{revision}^{{commit}}")
        listing = git("ls-tree", "-rz", commit, "--", prefix.as_posix()).split("\0")
        for entry in filter(None, listing):
            metadata, path = entry.split("\t", 1)
            mode, kind, oid = metadata.split()
            relative = Path(path).relative_to(prefix)
            if blocked.intersection(relative.parts) or ".agents" in relative.parts:
                continue
            require(kind == "blob" and mode in {"100644", "100755"}, f"Unsupported input path: {path}")
            output = skill_root / relative if is_skill else relative
            require(output not in files, f"Duplicate input path: {output}")
            files[output] = (mode, oid)
    require(skill_root / "SKILL.md" in files and any(not p.is_relative_to(skill_root) for p in files),
            "Bundle requires committed application and product skill contents")
    destination.mkdir()
    for path, (mode, oid) in files.items():
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(subprocess.check_output(["git", "cat-file", "blob", oid], cwd=ROOT))
        target.chmod(int(mode, 8) & 0o777)
    return {"destination": str(destination), "files": len(files)}


def check_skills(paths, identical):
    inventories = []
    for name in paths:
        folder = ROOT / scope_path(name)
        skill = folder / "SKILL.md"
        content = skill.read_text()
        match = re.match(r"\A---\n(.+?)\n---\n", content, re.S)
        require(match is not None and len(content.splitlines()) <= 500, f"Invalid skill header: {skill}")
        metadata = match[1]
        require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", folder.name) and len(folder.name) <= 64,
                f"Invalid skill name: {folder.name}")
        require(re.search(rf"^name: {re.escape(folder.name)}$", metadata, re.M), f"Name mismatch: {skill}")
        description = re.search(r"^description:[ \t]*([^\n]+)", metadata, re.M)
        require(description and 0 < len(description[1].strip()) <= 1024, f"Invalid description: {skill}")
        inventory = {}
        for file in folder.rglob("*"):
            require(not file.is_symlink(), f"Unexpected symlink: {file}")
            if not file.is_file():
                continue
            inventory[file.relative_to(folder).as_posix()] = sha(file.read_bytes())
            if file.suffix == ".md":
                for link in re.findall(r"\]\(([^)\s]+)\)", file.read_text()):
                    target = link.split("#", 1)[0]
                    if not target or re.match(r"[a-z]+://", target):
                        continue
                    resolved = (file.parent / target).resolve()
                    require(resolved.is_relative_to(folder) and resolved.exists(), f"Broken skill link: {file}: {link}")
        inventories.append(inventory)
    if identical:
        require(len(inventories) > 1 and all(value == inventories[0] for value in inventories),
                "Skill copies differ")
    return {"skills_checked": len(inventories), "identical": identical}


def maintenance_action(state, args):
    key, item = current(state)
    pending = state.get("maintenance")
    if args.command == "maintenance-open":
        require(not pending or pending["status"] == "APPROVED", "Maintenance is already open")
        require(item and item["status"] in {"IN_PROGRESS", "VALIDATING", "REJECTED", "BLOCKED"},
                "No interruptible milestone")
        scope = sorted({scope_path(path).as_posix() for path in args.paths})
        require(scope and all(
            (path.startswith("engineering/") and path != "engineering/state.json")
            or any(path.startswith(f".agents/skills/{name}/")
                   for name in ("milestone-executor", "milestone-judge", "release-manager"))
            for path in scope
        ), "Maintenance scope must be separate engineering files")
        if pending:
            require({p for p, digest in pending["paths"].items() if committed_entry(p) != digest} <= set(scope),
                    "Include previous uncommitted maintenance paths")
        require(args.reference.strip(), "Maintenance authorization and defect evidence are required")
        if args.resume_window is not None:
            require(args.resume_window.strip(), "Recovery window requires a nonblank authorization record")
        raw = raw_snapshot()
        close_activity(item)
        state.setdefault("maintenance_history", [])
        if pending:
            state["maintenance_history"].append(pending)
        state["maintenance"] = {"status": "OPEN", "reference": args.reference, "scope": scope,
                                "milestone": key, "resume_status": item["status"],
                                "executor": args.executor or item["executor"],
                                "resume_window_authorization": args.resume_window,
                                "before": {**raw, "paths": {p: d for p, d in raw["paths"].items() if p not in scope}}}
        return {"action": "fix-harness", "scope": scope, "milestone": key}
    require(pending and pending["milestone"] == key, "No active maintenance for this milestone")
    raw = raw_snapshot()
    actual = {p: raw["paths"].get(p) for p in pending["scope"]}
    require(all(d and re.fullmatch(r"(0|73):[0-9a-f]{64}", d) for d in actual.values()),
            "Maintenance requires changed regular files")
    outside = {**raw, "paths": {p: d for p, d in raw["paths"].items() if p not in actual}}
    require(outside == pending["before"], "Non-maintenance work changed during isolation")
    if args.command == "maintenance-test":
        require(pending["status"] in {"OPEN", "TESTED"}, "Maintenance is not open")
        tests = pending.get("tests", [])
        require(len(tests) < state["limits"]["max_checks_per_run"], "Maintenance check budget exhausted")
        failed_tests = sum(test["exit_code"] != 0 for test in tests)
        rejected_reviews = sum(report["verdict"] == "REJECTED"
                               for report in pending.get("reviews", []))
        require(failed_tests + rejected_reviews < state["limits"]["max_attempts_per_failure"],
                "Maintenance correction budget exhausted")
        output = external_export(args.output)
        with tempfile.TemporaryDirectory(prefix="harness-maintenance-") as directory, tempfile.NamedTemporaryFile(
                dir=evidence_dir("staging"), delete=False) as log:
            sandbox = Path(directory) / "repo"
            pending["inflight"] = {"staging": log.name, "paths": actual}
            write(STATE, state)
            exit_code = execute_bounded(
                ["git", "clone", "--quiet", "--shared", "--no-tags", "--no-checkout",
                 str(ROOT), str(sandbox)], ROOT, log, 60, args.lock_fd)
            if exit_code == 0:
                exit_code = execute_bounded(["git", "checkout", "--quiet", "--detach", raw["head"]],
                                            sandbox, log, 60, args.lock_fd)
            if exit_code == 0:
                for path in actual:
                    target = sandbox / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(ROOT / path, target)
                exit_code = execute_bounded(
                    ["python3", "-B", "-m", "unittest", "discover", "-s", "engineering", "-p", "test_*.py", "-v"],
                    sandbox, log, state["limits"]["max_seconds_per_check"], args.lock_fd)
        require(raw_snapshot() == raw, "Worktree changed during isolated maintenance tests")
        test = {**preserve_evidence(Path(log.name)), "exit_code": exit_code, "paths": actual}
        del pending["inflight"]
        pending["status"] = "TESTED" if exit_code == 0 else "OPEN"
        pending.setdefault("tests", []).append(test)
        # Export is optional provenance convenience; the canonical log was stored first.
        write(STATE, state)
        with output.open("xb") as copy:
            copy.write(evidence_path(test).read_bytes())
        Path(log.name).unlink()
        return {"status": pending["status"], "test": test}
    require(pending["status"] == "TESTED", "Isolated maintenance tests must pass first")
    evidence = pending["tests"][-1]
    require(evidence["paths"] == actual, "Maintenance candidate changed")
    evidence_path(evidence)
    if args.command == "maintenance-handoff":
        return {"milestone": key, "reference": pending["reference"], "base": raw["head"],
                "scope": pending["scope"], "test": evidence,
                "resume_window_authorization": pending.get("resume_window_authorization")}
    report = read(args.report)
    require(report["paths"] == actual and report["test_sha256"] == evidence["sha256"]
            and report["reviewer"].strip() not in {item["executor"], pending.get("executor")}
            and report["reviewer"].strip()
            and report["evidence"].strip() and report["verdict"] in {"APPROVED", "REJECTED"},
            "Independent maintenance verdict does not match the tested candidate")
    pending.setdefault("reviews", []).append(report)
    if report["verdict"] == "REJECTED":
        pending["status"] = "OPEN"
        return {"status": "OPEN", "action": "fix-harness"}
    pending.update(status="APPROVED", paths=actual)
    item["scope"] = [p for p in item["scope"] if p not in actual]
    checkpoint_paths = item.get("checkpoint", {}).get("paths", {})
    excluded_checkpoint_paths = {p: checkpoint_paths.pop(p) for p in actual if p in checkpoint_paths}
    authorization = (pending.get("resume_window_authorization") or "").strip()
    if ("started" in item and remaining_seconds(state, item) <= 0 and authorization
            and not any("run_interrupted_by_maintenance" in event for event in item["history"])):
        item["history"].append({"run_interrupted_by_maintenance": item["started"],
                                "authorization": authorization, "resumed": clock().isoformat()})
        item["started"] = item["history"][-1]["resumed"]
        item["budget"] = new_budget()
    item["history"].append({"maintenance": actual, "evidence": evidence, "maintenance_review": report,
                            "resume_status": pending["resume_status"],
                            "excluded_checkpoint_paths": excluded_checkpoint_paths})
    return {"status": "APPROVED", "action": "resume-milestone", "milestone": key,
            "resume_status": pending["resume_status"]}


def handle(state, args):
    key, item = current(state)
    command = args.command
    if command == "evidence-dir":
        return {"path": str(evidence_dir("runs"))}
    if command.startswith("maintenance-"):
        return maintenance_action(state, args)
    maintenance = state.get("maintenance")
    if maintenance and maintenance["status"] != "APPROVED":
        require(command in {"next", "check"}, "Finish independent harness maintenance first")
        return {"action": "resume-maintenance", "status": maintenance["status"],
                "milestone": maintenance["milestone"], "scope": maintenance["scope"],
                "next": "independent-review" if maintenance["status"] == "TESTED" else "fix-and-test"}
    if command == "next":
        return next_action(state)
    if command == "check":
        if item and item["status"] == "APPROVED":
            validation_ready(item)
        return {"valid": True, "next": next_action(state)}
    if command == "bundle":
        return make_bundle(args)
    if command == "skills":
        return check_skills(args.paths, args.identical)
    if command == "commits":
        git("merge-base", "--is-ancestor", args.base, args.tip)
        subjects = git("log", "--format=%s", f"{args.base}..{args.tip}").splitlines()
        require(subjects and all(COMMIT.fullmatch(x) for x in subjects), "Invalid Conventional Commits range")
        return {"commits": subjects}
    require(item is not None and key == getattr(args, "milestone", key), "Only the next eligible milestone can change")
    status = item["status"]
    if command in {"heartbeat", "pause"}:
        require(status == "IN_PROGRESS" and "budget" in item, "No active milestone budget")
        close_activity(item)
        if command == "heartbeat":
            require(remaining_seconds(state, item) > 0, "Execution time budget exhausted")
            item["budget"]["active_at"] = clock().isoformat()
        return {"remaining_seconds": remaining_seconds(state, item), "active": command == "heartbeat"}
    if command == "approve":
        require(bool(args.reference.strip() and args.scope.strip()), "Human reference and scope are required")
        expected = {"start": {"PENDING", "WAITING_HUMAN_APPROVAL"},
                    "correction": {"REJECTED", "FIX_REQUIRED"},
                    "release": {"APPROVED", "WAITING_HUMAN_APPROVAL"}}
        require(status in expected[args.gate], "Gate is not eligible")
        if args.gate == "release":
            require(item.get("verdict") == "APPROVED", "Missing independent approval")
            validation_ready(item)
            require(SEMVER.fullmatch(args.version or ""), "Bind release approval to a version")
        item["approvals"][args.gate] = {"reference": args.reference, "scope": args.scope,
                                        "binding": fingerprint(), "time": clock().isoformat(), "version": args.version}
    elif command == "start":
        plan = read(args.plan)
        require(status in {"PENDING", "WAITING_HUMAN_APPROVAL"} and "start" in item["approvals"]
                and item["approvals"]["start"]["binding"] == fingerprint(),
                "Explicit start approval for this snapshot required")
        for name in ("criteria", "checks", "scope"):
            values = plan[name]
            require(isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values)
                    and len(values) == len(set(values)), f"Invalid {name}")
        require(plan["criteria"] and plan["scope"] and plan["executor"].strip(), "Incomplete work plan")
        require(all(state["milestones"][dep]["status"] == "RELEASED" for dep in item["depends_on"]),
                "Dependencies are not released")
        paths = [scope_path(value).as_posix() for value in plan["scope"]]
        require(all(not Path("engineering/state.json").is_relative_to(Path(path))
                    and not Path(item["plan"]).is_relative_to(Path(path)) for path in paths),
                "Keep the state and acceptance plan outside the implementation scope")
        item.update(status="IN_PROGRESS", started=clock().isoformat(), checkpoint=snapshot(),
                    scope=paths, criteria=plan["criteria"], required_checks=plan["checks"],
                    executor=plan["executor"], checks={}, checks_run=0, budget=new_budget())
    elif command == "run":
        require(status == "IN_PROGRESS" and args.id in item["required_checks"], "Check is not in the active plan")
        limits = state["limits"]
        require(item["checks_run"] < limits["max_checks_per_run"], "Validation check budget exhausted")
        remaining = remaining_seconds(state, item)
        require(remaining > 0, "Execution time budget exhausted")
        check_scope(item, snapshot())
        argv = args.argv
        require(bool(argv and argv[0] != "--"), "A reviewed argument vector is required")
        output_file = external_export(args.output)
        cwd = ROOT / scope_path(args.cwd) if args.cwd != "." else ROOT
        before = fingerprint()
        close_activity(item)
        timeout = min(remaining_seconds(state, item), limits["max_seconds_per_check"])
        require(timeout > 0, "Execution time budget exhausted")
        with tempfile.NamedTemporaryFile(dir=evidence_dir("staging"), delete=False) as output:
            item["checks_run"] += 1
            item["inflight_check"] = {"id": args.id, "snapshot": before, "command": argv,
                                      "started": clock().isoformat(), "timeout": timeout, "staging": output.name}
            write(STATE, state)
            began = time.monotonic()
            code = execute_bounded(argv, cwd, output, timeout, args.lock_fd)
            duration = time.monotonic() - began
        after = fingerprint()
        result = {"status": "BLOCKED" if code is None or before != after else "PASS" if code == 0 else "FAIL",
                  "exit_code": code, "snapshot": after, "command": argv, **preserve_evidence(Path(output.name))}
        if "budget" in item:
            item["budget"]["used_seconds"] += duration
        del item["inflight_check"]
        item["checks"][args.id] = result
        item["history"].append({"check": args.id, **result})
        write(STATE, state)
        with output_file.open("xb") as copy:
            copy.write(evidence_path(result).read_bytes())
        Path(output.name).unlink()
        return result
    elif command == "submit":
        require(status == "IN_PROGRESS", "No implementation to submit")
        require(remaining_seconds(state, item) > 0, "Execution time budget exhausted")
        check_scope(item, snapshot())
        close_activity(item)
        item.update(candidate=fingerprint(), reviewed_snapshot=snapshot(), status="VALIDATING")
    elif command == "handoff":
        require(status == "VALIDATING", "No candidate awaiting review")
        return {field: item[field] for field in
                ("plan", "requirements", "criteria", "candidate", "scope", "checks", "required_checks")}
    elif command == "review":
        report = read(args.report)
        require(status == "VALIDATING" and report["candidate"] == item["candidate"] == fingerprint(),
                "Review must match the submitted candidate")
        require(report["reviewer"].strip() and report["reviewer"] != item["executor"],
                "Executor cannot review its own work")
        results = report["results"]
        require(set(results) == set(item["criteria"]), "Review must cover every criterion")
        for entry in results.values():
            require(entry["status"] in RESULTS and entry["evidence"].strip(), "Missing criterion evidence")
            if entry["status"] != "PASS":
                require(entry["cause"].strip() and entry["acceptance"].strip(), "Missing corrective criterion")
        approved = all(entry["status"] == "PASS" for entry in results.values())
        if approved:
            validation_ready(item)
        item["history"].append({"review": report})
        item.update(status="APPROVED" if approved else "REJECTED",
                    verdict="APPROVED" if approved else "REJECTED")
        if approved:
            item["evidence"] = [item["plan"], "engineering/state.json"]
    elif command == "correct":
        require(status in {"REJECTED", "FIX_REQUIRED"} and "correction" in item["approvals"],
                "Authorized rejected candidate required")
        require(remaining_seconds(state, item) > 0, "Correction time budget exhausted")
        review = next(event["review"] for event in reversed(item["history"]) if "review" in event)
        failures = {criterion: result for criterion, result in review["results"].items()
                    if result["status"] != "PASS"}
        require(all(result["status"] == "FAIL" for result in failures.values()) or args.resolution.strip(),
                "Resolve external blockers first")
        if args.resolution:
            item["history"].append({"correction_blocker_resolution": args.resolution})
        require(all(item["attempts"].get(criterion, 0) < state["limits"]["max_attempts_per_failure"]
                    for criterion in failures), "Correction attempt budget exhausted")
        path = ROOT / f"specs/milestones/milestone-fix-{key[1:]}.md"
        body = f"\n## Candidate {review['candidate']}\n\n"
        for criterion, result in failures.items():
            body += (f"- **{criterion}**\n  - Evidence: {result['evidence']}\n"
                     f"  - Cause: {result['cause']}\n  - Acceptance: {result['acceptance']}\n")
        if not path.exists():
            path.write_text(f"# Correction for {key}\n")
        if body not in path.read_text():
            with path.open("a") as handle:
                handle.write(body)
        item.update(status="FIX_REQUIRED", correction=path.relative_to(ROOT).as_posix())
    elif command == "repair":
        require(status == "FIX_REQUIRED" and "correction" in item["approvals"], "No authorized repair")
        require(remaining_seconds(state, item) > 0, "Correction time budget exhausted")
        review = next(event["review"] for event in reversed(item["history"]) if "review" in event)
        for criterion, result in review["results"].items():
            if result["status"] != "PASS":
                item["attempts"][criterion] = item["attempts"].get(criterion, 0) + 1
        item.update(status="IN_PROGRESS", checks={})
    elif command == "release":
        approval = item["approvals"].get("release")
        require(status in {"APPROVED", "WAITING_HUMAN_APPROVAL"} and approval
                and approval["binding"] == item["candidate"] and approval.get("version") == args.version,
                "Explicit release approval for this candidate and version required")
        require(SEMVER.fullmatch(args.version), "Invalid version")
        head = git("rev-parse", "HEAD")
        require(git("cat-file", "-t", f"refs/tags/{args.version}") == "tag"
                and git("rev-parse", f"refs/tags/{args.version}^{{}}") == head,
                "Annotated tag must target the release commit")
        base = item["reviewed_snapshot"]["head"]
        git("merge-base", "--is-ancestor", base, head)
        subjects = git("log", "--format=%s", f"{base}..{head}").splitlines()
        require(subjects and all(COMMIT.fullmatch(x) for x in subjects), "Invalid Conventional Commits range")
        require(re.search(rf"^## \[({re.escape(args.version[1:])})\] - \d{{4}}-\d{{2}}-\d{{2}}$",
                          git("show", "HEAD:CHANGELOG.md"), re.M), "Missing dated changelog entry")
        changed = set(git("diff", "--name-only", "-z", base, head).split("\0")) - {""}
        maintenance_paths = state.get("maintenance", {}).get("paths", {})
        bookkeeping = {"CHANGELOG.md", "engineering/state.json"} | maintenance_paths.keys()
        for path, digest in maintenance_paths.items():
            require(committed_entry(path) == digest,
                    f"Release differs from maintenance review: {path}")
        reviewed = item["reviewed_snapshot"]["paths"]
        baseline = item["checkpoint"]["paths"]
        work = {path for path in reviewed.keys() | baseline.keys() if reviewed.get(path) != baseline.get(path)}
        require(changed - bookkeeping <= work, "Release contains unreviewed paths")
        for path in work - bookkeeping:
            mode = git("ls-tree", "HEAD", "--", path).split()
            entry = "deleted"
            if mode:
                require(mode[0] in {"100644", "100755"}, f"Unsupported release mode: {path}")
                content = subprocess.check_output(["git", "show", f"HEAD:{path}"], cwd=ROOT)
                entry = f"{73 if mode[0] == '100755' else 0}:{sha(content)}"
            require(entry == reviewed.get(path, "deleted"), f"Release differs from review: {path}")
        require(not raw_snapshot()["paths"], "Release has pending worktree changes")
        item.update(status="RELEASED", release={"version": args.version, "commit": head})
    elif command == "resubmit":
        require(status == "VALIDATING" and fingerprint() != item["candidate"], "No stale candidate")
        check_scope(item, snapshot())
        item["history"].append({"invalidated": item["candidate"], "reason": args.reason})
        item.update(status="IN_PROGRESS", checks={})
    elif command == "wait":
        require((args.gate == "start" and status == "PENDING")
                or (args.gate == "release" and status == "APPROVED"), "Unexpected gate")
        item.update(status="WAITING_HUMAN_APPROVAL", waiting=args.gate)
    elif command == "block":
        require(status not in DONE, "Cannot block completed work")
        close_activity(item)
        item.update(status="BLOCKED", blocker=args.reason, resume_status=status)
    elif command == "unblock":
        require(status == "BLOCKED", "Milestone is not blocked")
        item.update(status=item.pop("resume_status"))
        item["history"].append({"blocker": item.pop("blocker"), "resolution": args.reason})
    return next_action(state)


def parser():
    root = argparse.ArgumentParser()
    commands = root.add_subparsers(dest="command", required=True)
    open_maintenance = commands.add_parser("maintenance-open")
    open_maintenance.add_argument("--reference", required=True)
    open_maintenance.add_argument("--executor", help="Identity of a maintainer distinct from the milestone executor")
    open_maintenance.add_argument("--resume-window", help="Explicit authorization for one fresh bounded run after interruption")
    open_maintenance.add_argument("paths", nargs="+")
    commands.add_parser("maintenance-test").add_argument("output")
    commands.add_parser("maintenance-handoff")
    commands.add_parser("evidence-dir")
    commands.add_parser("maintenance-review").add_argument("report")
    for name in ("next", "check", "handoff", "bundle", "skills", "commits", "approve", "start", "run",
                 "submit", "review", "correct", "repair", "wait", "block", "unblock", "resubmit", "release",
                 "heartbeat", "pause"):
        cmd = commands.add_parser(name)
        if name in {"next", "check", "handoff"}:
            continue
        if name == "skills":
            cmd.add_argument("paths", nargs="+")
            cmd.add_argument("--identical", action="store_true")
            continue
        if name == "bundle":
            for argument in ("project", "source", "skill_project", "skill", "destination"):
                cmd.add_argument(argument)
            continue
        if name == "commits":
            cmd.add_argument("base")
            cmd.add_argument("tip")
            continue
        cmd.add_argument("milestone")
        if name == "approve":
            cmd.add_argument("gate", choices=("start", "correction", "release"))
            cmd.add_argument("--reference", required=True)
            cmd.add_argument("--scope", required=True)
            cmd.add_argument("--version")
        if name in {"start", "review", "release"}:
            cmd.add_argument({"start": "plan", "review": "report", "release": "version"}[name])
        if name == "correct":
            cmd.add_argument("--resolution", default="")
        if name == "wait":
            cmd.add_argument("gate", choices=("start", "release"))
        if name in {"block", "unblock", "resubmit"}:
            cmd.add_argument("reason")
        if name == "run":
            cmd.add_argument("id")
            cmd.add_argument("output")
            cmd.add_argument("--cwd", default=".")
            cmd.add_argument("argv", nargs="+")
    return root


def main():
    args = parser().parse_args()
    try:
        lock = Path(git("rev-parse", "--absolute-git-dir")) / "engineering-harness.lock"
        with lock.open("a") as handle_lock:
            try:
                fcntl.flock(handle_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise ValueError("Harness or an interrupted check is still running; retry when its deadline completes") from error
            args.lock_fd = handle_lock.fileno()
            state = read(STATE)
            validate(state)
            pending = state.get("maintenance")
            if pending and pending.get("inflight"):
                recover_maintenance(pending)
                write(STATE, state)
            _, item = current(state)
            if item and item.get("inflight_check"):
                recover_check(item)
                write(STATE, state)
            before = json.dumps(state, sort_keys=True)
            result = handle(state, args)
            validate(state)
            if json.dumps(state, sort_keys=True) != before:
                write(STATE, state)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 1 if args.command == "run" and result["status"] != "PASS" else 0
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        print(json.dumps({"blocked": str(error)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    if len(sys.argv) > 4 and sys.argv[1] == "_guarded-check":
        raise SystemExit(guarded_check(float(sys.argv[2]), sys.argv[3], sys.argv[4:]))
    raise SystemExit(main())
