#!/usr/bin/env python3
"""Conservative 32 KiB UTF-8 budget gate for explicit Codex instruction chains."""
import argparse
import pathlib
import stat
import sys

LIMIT = 32 * 1024

def validate(paths, limit=LIMIT):
    if type(limit) is not int or not 0 < limit <= LIMIT:
        raise ValueError("limit must be 1..32768 bytes")
    total = 0
    nonempty = 0
    seen = set()
    for path in map(pathlib.Path, paths):
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
            raise ValueError("instruction file is not a plain file")
        identity = path.resolve(strict=True)
        if identity in seen:
            raise ValueError("duplicate instruction file")
        seen.add(identity)
        if info.st_size and nonempty:
            total += 2  # conservative blank-line separator between loaded files
        if info.st_size > limit - total:
            raise ValueError("Codex instruction chain exceeds byte budget")
        with path.open("rb") as stream:
            raw = stream.read(limit - total + 1)
        total += len(raw)
        if total > limit:
            raise ValueError("Codex instruction chain exceeds byte budget")
        raw.decode("utf-8", errors="strict")
        if raw:
            nonempty += 1
    return total

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=pathlib.Path, nargs="+")
    parser.add_argument("--limit", type=int, default=LIMIT)
    args = parser.parse_args()
    try:
        size = validate(args.paths, args.limit)
    except (OSError, ValueError):
        print("INSTRUCTION_BUDGET_BLOCKED", file=sys.stderr)
        return 2
    print(f"INSTRUCTION_BUDGET_PASS bytes={size} limit={args.limit}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
