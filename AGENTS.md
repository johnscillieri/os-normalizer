# Agent instructions for os-normalizer

<!-- BEGIN shared-agent-guidance (identical in all of the owner's repos; edit them together) -->
## Shared agent workflow

This section is the same in every one of the owner's repositories. Repository-specific rules come
after it. If a later section explicitly overrides a rule here (for example, by opting out of PRs),
follow the later section. Everything else here applies as written.

### Issues are the record

1. **Issue first.** Track every change with a GitHub issue in this repository (run `gh` from inside
   the checkout and it picks the repo from `origin`). Before starting, find the existing issue or
   create one (`gh issue create`). It must state the problem, a concrete reproduction (input →
   current result → expected result) and the plan.
2. **Log progress on the issue** (`gh issue comment <n>`). Comment when you start, when you make a
   meaningful decision or hit a blocker, and when the work lands (branch, commit and PR links). If
   the work spans several sessions, add a comment per session rather than rewriting earlier ones.
   Write for a future reader: the issue is the permanent record, not the PR or the chat transcript.
3. **Log closure.** Before closing, post a summary comment covering:
   - what changed (files or areas, in a sentence or two)
   - why it was done this way, including alternatives rejected and constraints
   - verification: the commands you ran and their results
   - follow-ups and known gaps
   - where it landed: PR, commits, and the version if the repo versions releases

   If the issue closes through a PR merge (`Closes #n`), post the summary before the merge. Never
   close an issue silently. When work is dropped, close it as "not planned" and give a reason.

### Branches, worktrees and pull requests

Unless this repository opts out below, every change goes through a branch and a pull request, never
a direct push to `main`. Reference the issue in commits (`Refs #n` / `Closes #n`) and in the PR.

**Work in your own git worktree.** Several agents may work in a repository at once. Never edit
files, switch branches, commit or run tests in the main checkout. Before your first change, create
a worktree on a new branch from the latest `main` and do everything inside it:

```sh
repo=$(basename "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")")
git fetch origin
git worktree add -b <branch> ~/.herdr/worktrees/$repo/<branch> origin/main
cd ~/.herdr/worktrees/$repo/<branch>
```

- Agents started by the Herdr Issues panel already start in a worktree (`issue-<n>`). Stay in it.
- To continue earlier work, check out its existing branch in your worktree instead of creating a
  new branch.
- When the work has landed, `cd` out of the worktree and run `git worktree remove <path>`. Keep the
  branch until its PR is merged.
- Never remove another agent's worktree, and never use `--force` on a worktree with uncommitted
  changes.

### Issue labels and comment markers (Herdr hand-off)

The owner's Herdr Issues panel reads these labels to start and resume agents, so keep them
accurate. Agents comment from the owner's GitHub account, so the markers below are the only way to
tell an agent's comment from the owner's reply.

- **Mark your comments.** End every comment you post on an issue with the line
  `<!-- herdr-agent -->` (GitHub doesn't show it). An unmarked comment posted after `needs-input`
  counts as the owner's reply and resumes work on the issue.
- **Mark the closing summary.** End the closing summary with `<!-- herdr-agent summary -->`
  instead. Once the issue is closed, the panel ends the issue's idle agent (the one in a tab named
  `#<n> …`) only after it finds this summary. Without it, the panel asks you to write one. Agents
  in other tabs are never ended automatically.
- **`in-progress`:** add it when you start
  (`gh issue edit <n> --add-label in-progress --remove-label agent-ready`). Remove it when the work
  lands (PR opened or issue closed), or when you stop without finishing.
- **`needs-input`:** when you need the owner's decision to continue, post the question as a comment
  first. Then run `gh issue edit <n> --remove-label in-progress --add-label needs-input` and stop
  working on that issue. Never add the label before the comment. The owner's reply resumes the
  work: your session is woken if it's still open, otherwise a new agent starts.
- **`agent-ready`:** only the owner adds it, to approve an issue for an agent to start. Agents never
  add `agent-ready`, not even to issues they create.

### Tests

- Every behavior change comes with new or updated tests. A bug fix adds the test that would have
  caught it.
- Run the full test suite before committing, and never commit with failing tests.
- **Report pre-existing test failures to the owner.** If a test that existed before your change
  fails, do not edit, skip, xfail or delete it to make it pass. Stop, report the failing test and
  its output to the owner, and note it on the issue. The owner decides whether the test or the code
  is wrong.

### Python

- Use `uv` for everything: environments, dependencies, and running tools (`uv sync`,
  `uv run ...`). Don't use the system `python3`.
- **Code must run on CPython 3.15 and on free-threaded CPython 3.15t** (the no-GIL build). Run the
  suite on both before opening a PR. Use the repository's own test command from its project notes,
  adding `--python`:

  ```sh
  uv run --python 3.15+gil pytest
  uv run --python 3.15t pytest
  ```

  - Write `3.15+gil`, not a bare `3.15`. When a free-threaded build is installed, uv can resolve a
    bare version to it. Pin `.python-version` the same way (`3.15+gil`) when it should select the
    regular build.
  - Don't rely on the GIL for thread safety. Guard shared mutable state (module globals, caches,
    class attributes, lazy initialization) with a lock or keep it per-thread.
  - When adding a dependency with C extensions, check that it publishes free-threaded (`cp315t`)
    wheels. If a required dependency doesn't support 3.15t, or a 3.15t-only failure appears, note it
    on the issue and tell the owner. Don't drop 3.15t support on your own.
  - A repository may also support older Python versions. Its project notes say so.
- Use modern syntax: built-in generics (`list[str]`), `X | None` and `X | Y` rather than
  `Optional` and `Union`.
- If the repository configures Ruff, run `uv run ruff check .` and `uv run ruff format .` before
  committing.

### Finishing and reporting

- For a change you can see (UI, rendered output), capture a screenshot or rendering, look at it,
  and show it to the owner in the conversation. Opening the image with the Read tool displays it
  inline; a path on disk isn't enough. Where screenshots are saved, and whether they're committed,
  is in the project notes.
- Your final report says what changed, what you ran to verify it and the results, and anything you
  could not verify.
- Never commit secrets (`.env`, tokens, credentials, local config with keys).
<!-- END shared-agent-guidance -->

## Project notes

- Run tests: `uv run pytest -q`. Run them on every supported Python version with `uv run nox`
  (3.11–3.15 plus free-threaded 3.14t and 3.15t; each session checks it got the intended build),
  plus a `typecheck` session that runs ty.
- `.python-version` pins `3.11`, the lowest supported version, on purpose. Ruff's `py311` target
  catches too-new syntax but not too-new stdlib APIs (such as `itertools.batched`, 3.12+), so the
  everyday `uv run pytest -q` runs on 3.11 to catch those. The shared rule above about pinning
  `3.15+gil` doesn't apply here; still run the explicit `--python 3.15+gil` and `--python 3.15t`
  commands before a PR.
- **Ruff must be clean.** After every change and before every commit, both of these must pass with
  no findings. Use `uv run` so the locked Ruff version is used:

  ```sh
  uv run ruff format --check .
  uv run ruff check .
  ```

  Fix findings rather than suppressing them. When a suppression is genuinely right, use a narrow
  `# noqa: <code>` with a short reason on that line, or a commented `per-file-ignores` entry in
  `pyproject.toml`. Never add a rule to the global `ignore` list or add a blanket `# noqa` without
  checking with the owner. `uv run ruff format .` and `uv run ruff check --fix .` fix most findings.
- **ty must be clean.** Run `uv run ty check` (Astral's type checker, locked in `uv.lock`) after
  every change and before every commit; CI runs it too. It checks the whole repo (package, tests,
  scripts, noxfile) as Python 3.11, and warnings fail it. Fix findings rather than suppressing them:
  narrow the type, add an `assert x is not None`, or fix the annotation. When a suppression is
  genuinely right, use `# ty: ignore[<rule>]` with a short reason on that line, or a commented
  `[[tool.ty.overrides]]` entry in `pyproject.toml` (tests already ignore `missing-union-attribute`,
  see the comment there). Don't turn a rule off globally without checking with the owner.
- This is a library, so it also supports older Python versions (see `requires-python` in
  `pyproject.toml`). Don't use 3.15-only syntax or APIs without checking with the owner.
- **Adding or changing a parser:** read README → Models → OSData first. It defines what each field
  holds and where a value goes when it could fit more than one (for example `release` vs `channel`
  vs `version_build`, `kernel_version` vs `version_*`, `build_id` only for file names). Add a row
  for a new platform to the "What each platform puts in each field" table;
  `tests/test_field_reference.py` checks it against the parser. Base patterns on real output, and
  cite the source in the test, rather than on made-up examples (see #192).
- Version/release lookup data lives in `os_normalizer/data/*.toml`. Regenerate it with
  `scripts/update_data.py` rather than hand-editing where a generator exists.
- Override layers and data files are checked against `os_normalizer/_schema.py`. When you add a
  table or field to a data file, add it to the schema in the same change.

### Regexes on untrusted input

`normalize_os` parses scan banners, user agents and device output that an attacker can control, so
every regex must stay fast on huge input and every number it captures must stay convertible. #175
and #176 fixed about 45 regexes that broke these rules; don't reintroduce the patterns below in a new
or changed parser.

- **Bound every number you pass to `int()`.** Python refuses `int()` on more than 4300 digits, so an
  unbounded `(\d+)` crashes on a long digit run. Write version parts as `\d{1,9}`
  (`MAX_VERSION_DIGITS` in `_helpers.py`), and anchor both ends so a longer run is never read as its
  first or last 9 digits: a literal or `\s` before it and `\.`, `\b` or `(?!\d)` after it, or
  `(?<!\d)` where the preceding token could be a digit. Bad: `(\d+)\.(\d+)`. Good:
  `\s(\d{1,9})\.(\d{1,9})(?!\d)`. Do the same for numbers read from `data` without a regex (see
  `_VERSION_ID_PART_RE` in `_parsers/linux.py`).
- **Don't scan the rest of the line after every keyword.** `\bLinux\b[^\n]*?\b(\d+…)` restarts
  from every `Linux`, which is quadratic on `"Linux " * N`. Stop the scan at the next keyword
  (`\bLinux\b(?:(?!\bLinux\b)[^\n])*?\b(…)`), or find the anchor in code first and search from
  it (see `_uptime_model` in `_parsers/network/huawei.py`).
- **Don't let a token start anywhere inside a run.** `\b[a-z0-9][a-z0-9_.-]+\.bin\b` tries every
  position of `"1.1.1.…"` and scans to the end from each. Start only at the beginning of the run:
  `(?<![a-z0-9_.-])…`. Likewise `(?<!\d)\d+\.\d+-…` rather than `\d+\.\d+-…`.
- **Give a token with a required character one way to match.** `[A-Z0-9-]*\d[A-Z0-9-]*`
  backtracks over every split point. Exclude the required class from the first part:
  `[A-Z-]*\d[A-Z0-9-]*` matches the same strings.
- **Keep `^\s*` on one line under `re.MULTILINE`.** `\s` matches newlines, so `^\s*Key:` rescans
  every following blank line from each line start. Use `^[^\S\n]*Key:`.
- **No nested or adjacent quantifiers that can split the same text in many ways**
  (`(\w+\s?)*`, `\S+\s*\S+`, `[\s_-]*(?:\S+\s+)?` with backtracking). Use possessive quantifiers
  (`*+`, `++`) or atomic groups (`(?>…)`), which Python 3.11+ supports, when a separator run should
  never be given back.

**Test it.** For each new or changed regex on parser input, add adversarial inputs to `ADVERSARIAL`
in `tests/test_properties.py` (about 200 KB: the keyword repeated, the keyword followed by a long
run of digits, `"1."`, `"_"`, `"\n"` or `"a1"`). Each must finish within the test's time limit. Add
9-, 10- and 5000-digit cases for each captured number to `tests/test_huge_numbers.py`. A quick check
while writing a regex: time the input at 8 KB and 16 KB. Linear code takes about 2× as long at the
larger size; about 4× means it's quadratic.
