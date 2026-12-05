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
7. **Work in your own git worktree.** Several agents work in this repo at once, so never edit files,
   switch branches, commit, or run tests in the main checkout (`~/workspace/os_normalizer`).
   Before your first change, make a worktree on a new branch from the latest `main`, and do
   everything inside it:

   ```sh
   git fetch origin
   git worktree add -b <branch> ~/.herdr/worktrees/os_normalizer/<branch> origin/main
   cd ~/.herdr/worktrees/os_normalizer/<branch>
   ```

   Agents started by the Herdr Issues panel already start in one (`issue-<n>`); stay in it. To
   continue earlier work, check out its existing branch in your worktree instead of creating a new
   one. When the work has landed, leave the worktree (`cd` out of it) and run
   `git worktree remove <path>`; keep the branch until its PR is merged. Never remove another
   agent's worktree, and never use `--force` on one that has uncommitted changes.

## Issue labels (agent hand-off)

The owner's Herdr Issues panel reads these labels to start and resume agents, so keep them accurate.
Agents comment from the owner's GitHub account, so the marker below is the only way to tell an
agent's comment from the owner's reply.

- **Mark your comments.** End every comment you post on an issue with the line
  `<!-- herdr-agent -->` (it's invisible on GitHub). An unmarked comment posted after `needs-input`
  counts as the owner's reply and resumes work on the issue. This applies to every work-log comment
  from workflow steps 2 and 3.
- **Mark the closing summary.** End the closing summary (workflow step 3) with the line
  `<!-- herdr-agent summary -->` instead of the usual marker. Once the issue is closed, the panel
  ends the issue's idle agent (the one in a tab named `#<n> …`, which is how the panel starts them)
  only after it finds this summary; without it, it asks you to write one. Agents in other tabs are
  never ended automatically.
- **`in-progress`:** add it when you start work on an issue
  (`gh issue edit <n> --add-label in-progress --remove-label agent-ready`). Remove it when the work
  lands (PR opened or issue closed), or when you stop without finishing.
- **`needs-input`:** when you need the owner's decision to continue, post the question as a comment
  first, then run `gh issue edit <n> --remove-label in-progress --add-label needs-input`, and stop
  working on that issue. Add the label after the comment, never before it. The owner's reply
  resumes the work: your session is woken if it's still open, otherwise a new agent starts.
- **`agent-ready`:** only the owner adds it, to approve a new issue for an agent to start. Agents
  never add `agent-ready`, not even to issues they create.

## Project notes

- Run tests: `uv run pytest -q` (all Python versions: `uv run nox`).
- Version/release lookup data lives in `os_normalizer/data/*.toml`; regenerate with
  `scripts/update_data.py` rather than hand-editing where a generator exists.
