# Agent instructions for os-normalizer

## Workflow (required for every agent)

1. **Issue first.** Every change is tracked by a GitHub issue in `johnscillieri/os-normalizer`.
   Before starting work, find the existing issue or create one (`gh issue create`) that states the
   problem, a concrete reproduction (input → current output → expected output), and the plan.
2. **Log progress on the issue.** Post comments (`gh issue comment <n>`) when you start, when you
   make a meaningful decision or hit a blocker, and when work lands (branch / commit / PR links).
   The issue is the permanent record, so write for a future reader.
3. **Log closure.** When an issue is resolved, post a final comment summarizing what changed, which
   tests cover it, and where it landed (commit or PR), then close it. If it closes via a PR merge
   (`Closes #n`), post that summary comment before merge. Never close an issue silently, and close
   as "not planned" with a reason when work is dropped.
4. **Tests with every change.** Add or update tests in `tests/` for every behavior change and run
   `uv run pytest -q` before committing.
5. **Pre-existing test failures go to the user.** If a test that existed before your change fails,
   do not edit, skip, xfail, or delete it to make it pass. Stop, report the failing test and its
   output to the user, and note it on the issue, so the user can review whether the test or the
   code is wrong.
6. Work on a branch, reference issues in commit messages (`Refs #n` / `Closes #n`), and open a PR.

## Project notes

- Run tests: `uv run pytest -q` (all Python versions: `uv run nox`).
- Version/release lookup data lives in `os_normalizer/data/*.toml`; regenerate with
  `scripts/update_data.py` rather than hand-editing where a generator exists.
