# Releasing

A release is a pushed `v<version>` tag. `.github/workflows/release.yml` then checks the tagged
revision, builds the sdist and wheel once, tests those exact files and publishes them to PyPI with
trusted publishing (OIDC). No PyPI token is needed or stored anywhere.

## One-time setup (owner)

1. On PyPI, open the `os-normalizer` project → *Publishing* → *Add a trusted publisher* (GitHub):
   owner `johnscillieri`, repository `os-normalizer`, workflow `release.yml`, environment `pypi`.
2. On GitHub, create the `pypi` environment (*Settings → Environments*). Optionally require a
   reviewer, so every upload waits for an approval, and limit it to tags matching `v*`.
3. Set the repository variable `PYPI_PUBLISH` to `true` (*Settings → Secrets and variables →
   Actions → Variables*). Until it is set, the workflow runs every check and stops before
   publishing.
4. Revoke the old PyPI API tokens and delete them from `~/.pypirc` and any other machine.

## Before tagging

Run the full set of checks on the commit you'll tag (CI runs them again on the tag):

```sh
uv run nox                          # tests on 3.11–3.15, 3.14t and 3.15t, plus ty
uv run --python 3.15+gil pytest -q
uv run --python 3.15t pytest -q
uv run pytest -q --cov              # fails under the threshold in pyproject.toml
uv run ruff format --check .
uv run ruff check .
uv run ty check
```

Make sure every change since the last release has a `CHANGELOG.md` entry under `## Unreleased`,
with **Breaking** and **Behavior change** entries marked.

## Cutting the release

1. Open a release PR (AGENTS.md: every change to `main` goes through a PR) on a branch from the
   latest `main` that:
   - sets `project.version` in `pyproject.toml` (and `uv lock`, which records it in `uv.lock`);
   - renames `## Unreleased` in `CHANGELOG.md` to ``## `v<version>` — [<YYYY-MM-DD>]`` (the existing
     heading style) and adds a new, empty `## Unreleased` above it.

   Merge it once CI passes, then tag the merge commit and push the tag:

   ```sh
   git fetch origin && git tag -a v<version> -m "v<version>" origin/main && git push origin v<version>
   ```

   (`uv-ship next <major|minor|patch>` does the same in one step when pushing straight to `main`
   is acceptable: it bumps, rewrites the changelog, commits, tags and pushes.)
2. The tag starts the **Release** workflow:
   - `ci`: the whole CI workflow on the tag (every interpreter, coverage, Ruff, ty, sdist suite).
   - `build`: fails unless the tag is `v` + `project.version`; builds the sdist and the wheel from
     it; `twine check --strict`; records SHA-256 checksums in the run summary; uploads `dist`.
   - `wheel`: installs the built wheel into a clean environment on 3.11, 3.15 and 3.15t and, from
     outside the checkout, checks it's the installed copy that's imported, its version, the public
     API, `py.typed`, the six data files and representative results (`scripts/ci.py
     smoke-installed`).
   - `sdist`: runs the built sdist's own test suite with only pytest installed and no `uv` on
     `PATH`, as a downstream packager would.
   - `publish`: only when all of the above pass and `PYPI_PUBLISH` is `true`; uploads the same
     `dist` artifact, never a rebuild.
3. Create the GitHub release from the tag (`gh release create v<version> --notes-file <section>`),
   with that version's `CHANGELOG.md` section as the notes, and attach the files from the run's
   `dist` artifact if you like.
4. Check the result: `uvx --from os-normalizer==<version> --with pip python -c "import os_normalizer"`
   from a directory outside the checkout, and the project page on PyPI.

## If something fails

- A check fails before `publish`: nothing was uploaded. Fix it on `main`, delete the tag (`git push
  origin :refs/tags/v<version>` and `git tag -d v<version>`), and tag again.
- `publish` fails or the release is wrong after upload: PyPI never accepts the same version twice.
  Yank the bad release on PyPI if needed and release the next patch version.

## Without trusted publishing

Until the one-time setup is done, the workflow still verifies the release. To upload those
verified files by hand, download the `dist` artifact from the run (`gh run download <run-id> -n
dist -D dist`), compare the checksums with the run summary, and `uvx twine upload dist/*`. Don't
upload a local build.
