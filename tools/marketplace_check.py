#!/usr/bin/env python3
"""Read-only CCA compatibility check for a caller-controlled GitHub checkout."""
from __future__ import annotations
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import stat
import sys
import tempfile

SCRIPTS = Path(__file__).resolve().parents[1] / "claude-to-codex-adapter-cca" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import adapter  # trusted action code only
from instruction_budget import validate as validate_instruction_budget

MAX_ENTRIES = 10_000
MAX_BYTES = 32_000_000

def inspect(path: Path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
        raise ValueError("symlink or reparse point refused")
    return info

def source_dir(workspace: Path, value: str) -> Path:
    if not value or "\\" in value or ":" in value or any(ord(ch) < 32 for ch in value) or PurePosixPath(value).is_absolute() or PureWindowsPath(value).drive:
        raise ValueError("source-dir must be a workspace-relative POSIX path")
    parts = PurePosixPath(value).parts
    if ".." in parts or ".git" in parts:
        raise ValueError("source-dir traversal or private Git metadata refused")
    workspace = workspace.resolve(strict=True)
    directory = workspace
    for part in parts:
        directory = directory / part
        if not stat.S_ISDIR(inspect(directory).st_mode):
            raise ValueError("source-dir is not a directory")
    if not directory.resolve(strict=True).is_relative_to(workspace):
        raise ValueError("source-dir outside workspace")
    return directory

def preflight(source: Path) -> None:
    """Reject special nodes and bound read work before invoking the static parser."""
    stack = [source]
    entries = total = 0
    while stack:
        directory = stack.pop()
        for path in directory.iterdir():
            entries += 1
            if entries > MAX_ENTRIES:
                raise ValueError("source entry limit exceeded")
            info = inspect(path)
            if path.name == ".git":
                if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
                    raise ValueError("invalid Git metadata node")
                continue
            if stat.S_ISDIR(info.st_mode):
                stack.append(path)
            elif stat.S_ISREG(info.st_mode):
                if path.name.lower() in {'agents.md', 'agents.override.md'}:
                    validate_instruction_budget([path])
                total += info.st_size
                if info.st_size > 1_000_000 or total > MAX_BYTES:
                    raise ValueError("source byte limit exceeded")
            else:
                raise ValueError("special filesystem node refused")

def check(workspace: Path, relative: str) -> dict:
    try:
        source = source_dir(workspace, relative)
        preflight(source)
        plan = adapter.analyze(source)
        return {"status": "SUPPORTED_STATIC", "plan": plan,
                "plan_sha256": adapter.sha(adapter.encoded(plan)),
                "scope": "static analysis only; no native qualification or installation"}
    except (ValueError, TypeError, KeyError, AttributeError, OSError, RecursionError) as exc:
        # Never emit upstream-controlled messages as GitHub workflow commands.
        return {"status": "BLOCKED", "plan_sha256": "", "reason": str(exc)[:4000],
                "scope": "static analysis only; manual review required"}

def main() -> int:
    try:
        workspace = Path(os.environ["GITHUB_WORKSPACE"])
        output = Path(os.environ["GITHUB_OUTPUT"])
        temp = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
        record = check(workspace, os.environ.get("CCA_SOURCE_DIR", "."))
        report = Path(tempfile.mkdtemp(prefix="cca-compatibility-", dir=temp)) / "report.json"
        if "\r" in str(report) or "\n" in str(report):
            raise ValueError("unsafe report output path")
        report.write_bytes((json.dumps(record, ensure_ascii=True, indent=2, sort_keys=True) + "\n").encode("utf-8"))
        with output.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(f"status={record['status']}\nplan-sha256={record['plan_sha256']}\nreport-path={report}\n")
        print("CCA compatibility check:", record["status"])
        return 0 if record["status"] == "SUPPORTED_STATIC" else 2
    except (KeyError, OSError, ValueError):
        print("CCA compatibility check: runner environment or report output unavailable", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
