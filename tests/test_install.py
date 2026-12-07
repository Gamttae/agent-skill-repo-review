"""Tests for check_install: extraction rules and registry verdicts."""

import json
import subprocess
import sys
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from check_install import check_package, extract_installs  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def test_extracts_bare_names_only():
    readme = (
        "pip install requests\n"
        "pip install git+https://github.com/x/y.git\n"
        "pip install -e .\n"
        "npm install left-pad\n"
        "npm i github:user/repo\n"
        "npm install -g typescript\n"
    )
    found = extract_installs(readme)
    assert ("pip", "requests") in [(i["manager"], i["name"]) for i in found]
    assert ("npm", "left-pad") in [(i["manager"], i["name"]) for i in found]
    assert all(i["name"] not in {"-e", "-g", "github:user/repo"} for i in found)
    assert len(found) == 2


def _fake_response(status):
    response = mock.MagicMock()
    response.status = status
    response.__enter__.return_value = response
    return response


def test_check_package_exists():
    with mock.patch("urllib.request.urlopen", return_value=_fake_response(200)):
        assert check_package("pip", "requests") == "EXISTS"


def test_check_package_missing_on_404():
    error = urllib.error.HTTPError("url", 404, "Not Found", {}, None)
    with mock.patch("urllib.request.urlopen", side_effect=error):
        assert check_package("npm", "no-such-package-xyz") == "MISSING"


def test_check_package_unknown_on_network_error():
    with mock.patch(
        "urllib.request.urlopen", side_effect=urllib.error.URLError("offline")
    ):
        assert check_package("pip", "requests") == "UNKNOWN"


def test_cli_missing_package_exits_two(tmp_path, capsys):
    readme = tmp_path / "README.md"
    readme.write_text("pip install definitely-not-a-real-package-zzz\n")
    error = urllib.error.HTTPError("url", 404, "Not Found", {}, None)
    with mock.patch("urllib.request.urlopen", side_effect=error):
        from check_install import main

        assert main([str(readme)]) == 2
    assert "MISSING" in capsys.readouterr().out


def test_cli_json_output(tmp_path, capsys):
    readme = tmp_path / "README.md"
    readme.write_text("pip install requests\n")
    with mock.patch("urllib.request.urlopen", return_value=_fake_response(200)):
        from check_install import main

        assert main(["--format", "json", str(readme)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["results"][0]["status"] == "EXISTS"


def test_cli_no_installs_exits_zero(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text("# Hello\nNo install commands here.\n")
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_install.py"), str(readme)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "no bare pip/npm install commands found" in result.stdout


def test_cli_missing_file_exits_one(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_install.py"), str(tmp_path / "nope.md")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
