# agent-skill-repo-review

A portable agent skill for reviewing a public GitHub repo the way a
maintainer would: clone it, verify the version and tags, count tests from
the source, run the full suite, grep the claimed features, and check the
README install commands against PyPI/npm. It works in Claude Code, Codex,
and Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted
playbook.

A review is only useful if every claim in it was checked against the live
repo. This skill makes that the default: no number in the review comes
from the README, the author, or memory -- every one is measured in the
session.

## Install

```bash
git clone https://github.com/Gamttae/agent-skill-repo-review.git
```

Then copy the directory into your agent's skills folder (same `SKILL.md`
format works in all of them):

| Tool | Skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/repo-review` |
| Codex | `~/.codex/skills/repo-review` |
| Gemini CLI | `~/.gemini/skills/repo-review` |
| ChatGPT / Gemini chat | paste `SKILL.md` into a Custom GPT's or Gem's instructions, or attach it and say "follow this skill" |

`SKILL.md` at the repo root is the skill; `scripts/` holds its tools.

## Use the scripts directly

No Claude needed — the scripts are plain Python 3.9+, zero dependencies.

```bash
# Count tests from the source (pytest collect + JS it()/test() approx)
python scripts/count_tests.py /path/to/repo

# Check README install commands against PyPI / npm
python scripts/check_install.py /path/to/repo/README.md
```

`count-tests` exits `0` on success, `1` on error. `check-install`
exits `0` when every named package exists, `2` when one is not
published, `1` on usage error. Network failures are UNKNOWN, not
failures.

## What it catches

- Test counts that do not match the README's claim.
- Full suites that were never run, or that fail.
- Features that exist only in the README, not in the code.
- `pip install` / `npm install` commands pointing at packages that were
  never published — the most common install trap.
- Version numbers behind the newest tag, missing CI, and empty repos
  presented as projects.

## Origin

Built from a real review loop: twenty-plus small open-source CLIs
reviewed in a single day, each round cloning fresh, counting tests from
pytest collection, running the full suites, and grepping every claimed
feature. The loop caught real issues every time, and every fix was
verified the same way in the next round.

## Development

Tests need pytest (`pip install pytest`); `python -m unittest` finds
0 tests because the suite is plain test functions, not unittest.TestCase classes.

```bash
python -m pytest          # 15 tests
```

## License

MIT
