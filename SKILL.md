---
name: repo-review
description: "Review a public GitHub repo the way a maintainer would: clone it, verify the claimed version and tags, count tests from the source, run the full suite, grep the claimed features in code, and check the README install commands against PyPI/npm. Works in Claude Code, Codex, and Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook. Use when someone asks for a review, a re-review after fixes, or a pre-submission check of an open-source repo."
---

# Repo review

A review is only useful if every claim in it was checked against the live
repo. Never trust a README, a version number, or a test count at face
value -- clone the repo and verify.

## When to use it

- "Review my repo" / "re-review after I fixed your notes".
- A pre-submission check before applying to a builder program or
  publishing a release.
- A quick health check of a dependency you are about to adopt.

## Workflow

### 1. Clone fresh

```bash
git clone --depth 1 https://github.com/<owner>/<repo>.git /tmp/chk-<repo>
cd /tmp/chk-<repo>
git log --oneline -5
git tag --sort=-v:refname | head -5
```

A fresh clone is the source of truth. A cached web page, a stale API
response, or the author's memory can all be out of date. Record the
HEAD commit hash and the newest tag; every finding in the review refers
to that state.

### 2. Count the tests from the source

```bash
python scripts/count_tests.py .
```

This runs `pytest --collect-only -q` and groups nodeids by file for
Python, and counts `it(` / `test(` calls in `*.test.*` / `*.spec.*`
files for JS/TS (labelled approximate). Compare the total with the
number the README or the author claims. If they differ, say so and
give both numbers -- never silently use the claimed one.

### 3. Run the full suite

```bash
python -m pytest -q        # Python
npm test                   # JS/TS, if a test script exists
```

Report the exit code and the pass/fail count. A suite that was never
run is not "passing". If the suite cannot run in this environment
(missing runtime, no Node, needs a service), say exactly what is
missing instead of guessing.

### 4. Grep the claimed features

For each feature the README or the author claims, find it in the code:

```bash
grep -rn "<feature keyword>" <repo>/ --include="*.py"
```

A feature that exists only in the README is a documentation bug, not a
feature. Note the file and line where you found it, or state plainly
that you could not find it.

### 5. Check the README install commands

```bash
python scripts/check_install.py README.md
```

This extracts bare `pip install <pkg>` / `npm install <pkg>` commands
and checks each name against PyPI / the npm registry. A package that
was never published is the most common install trap: the README sends
every new user into `ERROR: Could not find a version`. Report MISSING
packages by name. `git+https://...` and `github:` installs are skipped
-- they are not registry lookups.

### 6. Check the repo's shape

- **Releases/tags:** does the newest tag match the version in the
  README / `pyproject.toml` / `package.json`?
- **CI:** is there a workflow under `.github/workflows/`? If not, say
  so -- and note it if the author already knows it is blocked (e.g. by
  an App's permissions) rather than repeating the same note every time.
- **Commits:** how many, how recent? One or two commits and 0 stars is
  normal for a new repo -- say it once, as context, not as a flaw.
- **README traps:** install commands (step 5), version numbers that do
  not match the newest tag, features listed but not in the code
  (step 4), and claims like "zero dependencies" that the imports
  contradict.

### 7. Write the review

Structure, in the user's language:

1. **Verdict first** -- one or two sentences: is it real and working,
   and what is it best at?
2. **Verified facts** -- version, HEAD hash, test count (counted, not
   claimed), suite result, and the features you confirmed in code.
3. **Issues, per repo** -- each with the file/line or command that
   proves it. Separate real bugs from polish.
4. **Next steps** -- at most three, concrete enough to implement in one
   sitting.

Rules for the review itself:

- Every number in it was measured by you in this session. If you did
  not measure it, do not write it.
- Distinguish "the repo exists" from "the code is pushed and verified".
  An empty repo, a 0-byte README, or a repo with only a README is not
  a project yet -- say so plainly.
- Do not repeat a finding the author already fixed and you verified in
  a previous round. Re-reviews report only what changed.
- Do not invent a play GIF, a benchmark, or a browser test you did not
  run. Say what was not checked.

## Scripts

- `scripts/count_tests.py` -- stdlib-only test counter (pytest collect
  + JS `it(`/`test(` approximation), `--format json`, exit `0`/`1`.
- `scripts/check_install.py` -- stdlib-only registry checker for README
  install commands, `--format json`, exit `0`/`2`/`1`. Network failures
  are UNKNOWN, not failures.

Both run on Python 3.9+ with no dependencies. Tests live in `tests/`
and use pytest.

## Using this skill outside Claude Code

The skill is plain Markdown plus two standalone scripts, so it works
anywhere:

- **Claude Code:** copy this directory to `~/.claude/skills/repo-review/`
- **Codex:** copy it to `~/.codex/skills/repo-review/`
- **Gemini CLI:** copy it to `~/.gemini/skills/repo-review/`
- **ChatGPT / Gemini chat:** paste this file into a Custom GPT's or a
  Gem's instructions (or attach it and say "follow this skill"), then
  run the scripts in a terminal.

## Example: the review loop this skill was built from

Twenty-plus small open-source CLIs were reviewed this way in a single
day: each round cloned the repos fresh, counted tests from pytest
collection, ran the full suites, and grepped every claimed feature.
The loop caught real issues every time -- install commands pointing at
packages that were never published, version numbers behind the newest
tag, features that lived only in the README -- and every fix was
verified the same way in the next round.
