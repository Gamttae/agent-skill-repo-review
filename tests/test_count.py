"""Tests for count_tests: pytest nodeids grouped by file, JS approx."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from count_tests import count_js, count_pytest  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def write(tmp_path, name, content):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


def test_pytest_counts_grouped_by_file(tmp_path):
    write(tmp_path, "tests/test_a.py", "def test_one():\n    pass\n\ndef test_two():\n    pass\n")
    write(tmp_path, "tests/test_b.py", "def test_three():\n    pass\n")
    counts = count_pytest(tmp_path)
    assert sum(counts.values()) == 3
    assert len(counts) == 2


def test_pytest_empty_repo_counts_zero(tmp_path):
    write(tmp_path, "main.py", "x = 1\n")
    assert count_pytest(tmp_path) == {}


def test_js_counts_it_and_test_calls(tmp_path):
    write(
        tmp_path,
        "src/widget.test.ts",
        "it('one', () => {});\nit('two', () => {});\ntest('three', () => {});\n",
    )
    write(tmp_path, "src/other.spec.js", "it('four', () => {});\n")
    write(tmp_path, "src/app.ts", "it('not a test file', () => {});\n")
    counts = count_js(tmp_path)
    assert sum(counts.values()) == 4
    assert "src/app.ts" not in counts


def test_js_skips_node_modules(tmp_path):
    write(tmp_path, "node_modules/dep/x.test.js", "it('a', () => {});\n")
    assert count_js(tmp_path) == {}


def test_cli_text_output(tmp_path):
    write(tmp_path, "tests/test_a.py", "def test_one():\n    pass\n")
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "count_tests.py"), str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "python: 1 test(s)" in result.stdout
    assert "total: 1 test(s)" in result.stdout


def test_cli_json_output(tmp_path):
    write(tmp_path, "tests/test_a.py", "def test_one():\n    pass\n")
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "count_tests.py"), "--format", "json", str(tmp_path)],
        capture_output=True,
        text=True,
    )
    report = json.loads(result.stdout)
    assert report["python"]["total"] == 1
    assert report["javascript"]["approximate"] is True


def test_cli_missing_dir_exits_one(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "count_tests.py"), str(tmp_path / "nope")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
