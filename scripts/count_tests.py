"""Count a repo's tests from the source, not from its README claims.

Python: runs `pytest --collect-only -q` and groups the collected nodeids
by file, so the total is what pytest actually sees.
JavaScript/TypeScript: counts `it(` / `test(` calls in *.test.* and
*.spec.* files -- an approximation, labelled as such.

Exit codes: 0 = counted, 1 = usage error / pytest failed to collect.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys

NODEID_RE = re.compile(r"^(.+?\.py)::")
JS_FILE_RE = re.compile(r"\.(?:test|spec)\.[cm]?[jt]sx?$")
JS_CALL_RE = re.compile(r"^\s*(?:it|test)\s*\(", re.MULTILINE)


def count_pytest(repo: pathlib.Path) -> dict:
    """Collect pytest nodeids and group them by file."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", str(repo)],
        capture_output=True,
        text=True,
    )
    if result.returncode not in (0, 2, 5):
        # 2 = interrupted/collection error, 5 = no tests collected.
        raise RuntimeError(f"pytest --collect-only failed:\n{result.stderr.strip()}")
    per_file: dict[str, int] = {}
    for line in result.stdout.splitlines():
        match = NODEID_RE.match(line)
        if match:
            per_file[match.group(1)] = per_file.get(match.group(1), 0) + 1
    return per_file


def count_js(repo: pathlib.Path) -> dict:
    """Approximate count of it()/test() calls in test files."""
    per_file: dict[str, int] = {}
    for path in sorted(repo.rglob("*")):
        if not path.is_file() or not JS_FILE_RE.search(path.name):
            continue
        if any(part in {".git", "node_modules"} for part in path.parts):
            continue
        try:
            text = path.read_text(errors="ignore")
        except OSError:
            continue
        count = len(JS_CALL_RE.findall(text))
        if count:
            per_file[str(path.relative_to(repo))] = count
    return per_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="count-tests",
        description="Count a repo's tests from the source.",
    )
    parser.add_argument("path", nargs="?", default=".", help="repo directory")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    repo = pathlib.Path(args.path)
    if not repo.is_dir():
        print(f"count-tests: not a directory: {args.path}", file=sys.stderr)
        return 1
    try:
        py_counts = count_pytest(repo)
    except RuntimeError as exc:
        print(f"count-tests: {exc}", file=sys.stderr)
        return 1
    js_counts = count_js(repo)

    report = {
        "python": {"per_file": py_counts, "total": sum(py_counts.values())},
        "javascript": {
            "per_file": js_counts,
            "total": sum(js_counts.values()),
            "approximate": True,
        },
    }
    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        for path, count in sorted(py_counts.items()):
            print(f"{path}: {count}")
        if js_counts:
            for path, count in sorted(js_counts.items()):
                print(f"{path}: {count} (approx)")
        print(f"python: {report['python']['total']} test(s)")
        if js_counts:
            print(f"javascript: {report['javascript']['total']} test(s) (approx)")
        print(f"total: {report['python']['total'] + report['javascript']['total']} test(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
