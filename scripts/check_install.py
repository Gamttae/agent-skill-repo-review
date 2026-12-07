"""Check the install commands in a README against the real registries.

A README that says `pip install foo` or `npm install foo` when `foo` was
never published sends every new user into a dead end. This script extracts
those commands and checks each package against PyPI / the npm registry.

Exit codes: 0 = every named package exists (or nothing to check),
2 = at least one named package is not published, 1 = usage error.
Network failures are reported as UNKNOWN and do not fail the run.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

PIP_RE = re.compile(r"pip\s+install\s+([^\s;|&]+)")
NPM_RE = re.compile(r"npm\s+(?:install|i)\s+([^\s;|&]+)")

PYPI_URL = "https://pypi.org/pypi/{name}/json"
NPM_URL = "https://registry.npmjs.org/{name}"


def extract_installs(readme: str) -> list[dict]:
    """Find bare package names in pip/npm install commands."""
    found: list[dict] = []
    for match in PIP_RE.finditer(readme):
        name = match.group(1)
        if name.startswith(("-", "git+", "http", ".", "file:")):
            continue
        found.append({"manager": "pip", "name": name})
    for match in NPM_RE.finditer(readme):
        name = match.group(1)
        if name.startswith(("-", "git+", "http", "github:", ".")):
            continue
        found.append({"manager": "npm", "name": name})
    return found


def check_package(manager: str, name: str, timeout: float = 10.0) -> str:
    """EXISTS, MISSING, or UNKNOWN (network error / unexpected status)."""
    url = (PYPI_URL if manager == "pip" else NPM_URL).format(name=name)
    request = urllib.request.Request(url, headers={"User-Agent": "check-install/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return "EXISTS" if response.status == 200 else "UNKNOWN"
    except urllib.error.HTTPError as exc:
        return "MISSING" if exc.code == 404 else "UNKNOWN"
    except (urllib.error.URLError, TimeoutError, OSError):
        return "UNKNOWN"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="check-install",
        description="Verify README install commands against PyPI/npm.",
    )
    parser.add_argument("path", nargs="?", default="README.md", help="README file")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    readme_path = pathlib.Path(args.path)
    if not readme_path.is_file():
        print(f"check-install: not a file: {args.path}", file=sys.stderr)
        return 1
    installs = extract_installs(readme_path.read_text(errors="ignore"))
    results = [
        {**item, "status": check_package(item["manager"], item["name"])}
        for item in installs
    ]

    if args.format == "json":
        print(json.dumps({"results": results}, indent=2))
    else:
        for item in results:
            print(f"{item['manager']} install {item['name']}: {item['status']}")
        if not results:
            print("no bare pip/npm install commands found")
    return 2 if any(item["status"] == "MISSING" for item in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
