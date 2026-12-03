#!/usr/bin/env python3
"""Record source checks, patch reconstruction, preflight tests and rollback."""
import datetime
import difflib
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ARTIFACTS = Path(__file__).resolve().parent
WORKSPACE = ARTIFACTS.parent
BASELINE = ARTIFACTS / "baseline"
MODIFIED = WORKSPACE / "appmem-module"
LOG = []


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command, cwd, expected=0, env=None):
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=60, env=env)
    LOG.extend([f"COMMAND: {subprocess.list2cmdline([str(v) for v in command])}",
                f"CWD: {cwd}", "STDOUT:", result.stdout, "STDERR:", result.stderr,
                f"EXIT: {result.returncode}; EXPECTED: {expected}"])
    if result.returncode != expected:
        raise RuntimeError(f"Unexpected exit from {command}: {result.returncode}")
    return result


def main():
    utc = datetime.datetime.now(datetime.timezone.utc)
    LOG.extend([f"UTC={utc.isoformat()}", "Observed: source-level checks only.",
                "Kernel compilation/MODPOST/signing/loading/device selftest: NOT RUN",
                "Next: python3 check_module_env.py --kernel-out /absolute/path/to/matching/kernel/out",
                "Tool error during editing: apply_patch rejected duplicate README operations before edits; retried using separate source updates and README write.",
                "Synthetic preflight fixtures are not target-kernel evidence.",
                "First rollback attempt: powershell.exe -File rejected ROLLBACK.ps1 because running scripts is disabled. Exact output preserved in VERIFICATION.first-attempt.txt; execution policy unchanged. Testing direct Python instead; PS1 NOT EXECUTED.",
                "Second attempt: rollback hashes matched, but copied Python __pycache__ caused directory-membership mismatch. Exact output in VERIFICATION.second-attempt.txt. Source verification copies now exclude generated caches; tests do not write bytecode.",
                "Third attempt: git apply converted source LF to CRLF through inherited core.autocrlf. Exact output in VERIFICATION.third-attempt.txt. Patch validation now disables automatic EOL conversion for these git commands only; global configuration unchanged."])
    files = {}
    patch = []
    for modified in sorted(MODIFIED.iterdir()):
        if not modified.is_file():
            continue
        name = modified.name
        original = BASELINE / name
        if original.is_file():
            if sha(original) != sha(WORKSPACE / "appmem" / name):
                raise RuntimeError(f"Original changed: {name}")
            old = original.read_text(encoding="utf-8").splitlines(keepends=True)
            old_name = f"a/{name}"
        else:
            old = []
            old_name = "/dev/null"
        files[name] = {"baseline_sha256": sha(original) if original.is_file() else None,
                       "modified_sha256": sha(modified)}
        new = modified.read_text(encoding="utf-8").splitlines(keepends=True)
        patch.extend(difflib.unified_diff(old, new, fromfile=old_name, tofile=f"b/{name}"))
    (ARTIFACTS / "MANIFEST.json").write_text(json.dumps({"files": files}, indent=2) + "\n", encoding="utf-8")
    (ARTIFACTS / "MODULE.patch").write_text("".join(patch), encoding="utf-8", newline="\n")
    runs = ARTIFACTS / "runs"
    runs.mkdir(exist_ok=True)
    run_root = runs / utc.strftime("%Y%m%dT%H%M%S%fZ")
    run_root.mkdir()
    baseline_copy = run_root / "baseline"
    modified_copy = run_root / "modified"
    rollback_copy = run_root / "rollback"
    shutil.copytree(BASELINE, baseline_copy)
    shutil.copytree(MODIFIED, modified_copy, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(MODIFIED, rollback_copy, ignore=shutil.ignore_patterns("__pycache__"))
    LOG.append("Three-leg source-contract test; baseline/rollback failure is expected, not a device test.")
    run([sys.executable, ARTIFACTS / "verify_source.py", baseline_copy], WORKSPACE, 1)
    run([sys.executable, ARTIFACTS / "verify_source.py", modified_copy], WORKSPACE)
    run([sys.executable, ARTIFACTS / "test_preflight.py"], WORKSPACE)
    run([sys.executable, ARTIFACTS / "restore.py", "--target", rollback_copy], WORKSPACE)
    run([sys.executable, ARTIFACTS / "verify_source.py", rollback_copy], WORKSPACE, 1)
    for original in BASELINE.iterdir():
        if sha(original) != sha(rollback_copy / original.name):
            raise RuntimeError(f"Rollback byte mismatch: {original.name}")
    if {p.name for p in rollback_copy.iterdir()} != {p.name for p in BASELINE.iterdir()}:
        raise RuntimeError("Rollback directory membership mismatch")
    LOG.append("Observed: rollback copy matches every baseline file byte-for-byte.")
    git = ["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "apply"]
    run(git + ["--check", ARTIFACTS / "MODULE.patch"], rollback_copy)
    run(git + [ARTIFACTS / "MODULE.patch"], rollback_copy)
    for name, record in files.items():
        if sha(rollback_copy / name) != record["modified_sha256"]:
            raise RuntimeError(f"Patch reconstruction mismatch: {name}")
    run([sys.executable, ARTIFACTS / "verify_source.py", rollback_copy], WORKSPACE)
    LOG.append("Observed: patch reconstructs the modified copy after rollback.")
    # A failed rollback request must not partially restore any file.
    edited_copy = run_root / "edited-refusal"
    shutil.copytree(MODIFIED, edited_copy, ignore=shutil.ignore_patterns("__pycache__"))
    with (edited_copy / "appmem.c").open("a", encoding="utf-8") as stream:
        stream.write("\n/* synthetic subsequent edit */\n")
    before = {p.name: sha(p) for p in edited_copy.iterdir()}
    run([sys.executable, ARTIFACTS / "restore.py", "--target", edited_copy], WORKSPACE, 1)
    if before != {p.name: sha(p) for p in edited_copy.iterdir()}:
        raise RuntimeError("Rejected rollback changed files")
    run([sys.executable, ARTIFACTS / "restore.py", "--target", WORKSPACE / "appmem"], WORKSPACE, 1)
    bash = Path("C:/Program Files/Git/bin/bash.exe")
    if bash.is_file():
        shell_script = ARTIFACTS / "ROLLBACK.sh"
        run([bash, "-n", shell_script.as_posix()], WORKSPACE)
        shell_copy = run_root / "shell-rollback"
        shutil.copytree(MODIFIED, shell_copy, ignore=shutil.ignore_patterns("__pycache__"))
        environment = dict(os.environ, PYTHON=Path(sys.executable).as_posix())
        run([bash, shell_script.as_posix(), "--target", shell_copy.as_posix()], WORKSPACE, env=environment)
        for original in BASELINE.iterdir():
            if sha(original) != sha(shell_copy / original.name):
                raise RuntimeError(f"Shell rollback byte mismatch: {original.name}")
    else:
        LOG.append("ROLLBACK.sh NOT RUN: no shell found; direct Python rollback tested")
    for name, record in files.items():
        if record["baseline_sha256"] is not None and sha(WORKSPACE / "appmem" / name) != record["baseline_sha256"]:
            raise RuntimeError(f"Original changed: {name}")
        LOG.append(f"FILE {name} BASELINE={record['baseline_sha256']} MODIFIED={record['modified_sha256']}")
    LOG.append("PASS: source checks, 12 preflight tests, rollback safety and patch reconstruction; original sources unchanged.")
    print(LOG[-1])
    print(f"MODIFIED_FILE: {MODIFIED}")
    print(f"DIFF_FILE: {ARTIFACTS / 'MODULE.patch'}")
    print(f"VERIFICATION: {ARTIFACTS / 'VERIFICATION.txt'}")
    print(f"ROLLBACK: {ARTIFACTS / 'ROLLBACK.sh'} (Windows: restore.py)")


if __name__ == "__main__":
    code = 0
    try:
        main()
    except Exception as exc:
        LOG.append(f"FAILED: {exc}")
        print(LOG[-1], file=sys.stderr)
        code = 1
    finally:
        (ARTIFACTS / "VERIFICATION.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
    sys.exit(code)
