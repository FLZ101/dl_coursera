# Development and Release Guide

This document describes how to build, test, and deploy `dl_coursera` from a
local checkout and from CI.

## Environment

- Use `tmp/venv` as the local virtual environment. The `Makefile` always uses
  this venv's Python (`tmp/venv/bin/python`, or `tmp/venv/Scripts/python.exe` on
  Windows); only `make venv` uses the system Python to create it.
- Avoid creating directories named `dl_coursera` outside the package, as they
  can shadow imports.
- `tmp/` is gitignored and contains the venv, Nuitka builds, and local test
  output.
- `cookies.txt` is gitignored. Never commit cookies or print cookie contents.

```bash
make venv      # create tmp/venv, install .[dev,deploy], install git hook
source tmp/venv/bin/activate
```

Useful Makefile targets:

```text
make help                   list all targets
make pre-commit             run hooks on staged/changed files
make pre-commit-all         run hooks on all files
make test                   CLI smoke + unit tests via ./test.sh
make test-ci                unit tests without ./test.sh (CI)
make test-crawl-one SLUG=...  crawl a single course
make test-cli SLUG=...      CLI download into tmp/local-test
make test-nuitka SLUG=...   run newest built Linux executable
make format                 black .
make build                  sdist + wheel in dist/
make dist-check             twine check --strict
make nuitka                 build standalone executables in tmp/nuitka/
```

`make pre-commit` and `make pre-commit-all` install the git hook if missing;
`make venv` also installs it. Raw `git commit` skips hooks if `.git/hooks`
was removed, so run `make pre-commit-all` before pushing or reinstall with
`make venv`/`make pre-commit`.

## Tests

### Local tests

Live examples and tests require `./cookies.txt` (exported from a Coursera
browser session). `test.sh` encodes it into `DL_COURSERA_COOKIES_BASE64`
automatically.

```bash
./test.sh                  # smoke + all unit tests
./test.sh smoke            # CLI --version and --help
./test.sh unit             # unittest with cookies enabled
./test.sh unit test.test_app
./test.sh crawl            # crawl all courses in example/Crawler.py
./test.sh crawl happiness  # crawl one course (development)
./test.sh crawl --spec machine-learning
./test.sh cli happiness    # CLI download into tmp/local-test
./test.sh nuitka advanced-modeling
```

Use `make test-ci` for the no-cookies unit test suite (used by CI) or
`./test.sh unit` for the live API tests.

### GitHub Actions CI

- **Test (single)**: runs on pull requests to `master` via
  `.github/workflows/test-single.yml` → reusable `test.yml`.
- **Test (matrix)**: manual `workflow_dispatch` in
  `.github/workflows/test-matrix.yml`; runs Linux/macOS/Windows with Python
  3.10 and 3.14. Trigger with GitHub UI or:
  ```bash
  gh workflow run test-matrix.yml --ref master
  ```
- Workflows use `make install`, `make pre-commit-all`, and `make test-ci`.
- `test_api.TestUnauthorized` makes a live Coursera request with a hardcoded old
  cookie and can occasionally fail with a transient `JSONDecodeError`; rerun
  the failed job if it fails alone.
- The **Nuitka** workflow (`.github/workflows/nuitka.yml`) is manual and needs
  the `DL_COURSERA_COOKIES_BASE64` secret; it runs tests and `make nuitka`, then
  uploads artifact zips under `tmp/nuitka/`.

## Build

### Python distributions

```bash
make clean
make build
make dist-check
```

Outputs: `dist/dl_coursera-<version>.tar.gz` and
`dist/dl_coursera-<version>-py3-none-any.whl`.

### Standalone executables

```bash
make nuitka
```

Outputs go to `tmp/nuitka/`:
- `dl_coursera` (CLI/TUI)
- `dl_coursera_gui` (web GUI)
- versioned zip archive

The build script uses `sys.executable` for `python -m nuitka`; do not hardcode
`python`. On Windows the GUI executable is built without a console and the
smoke test kills its process tree before signing.

## Deploy to PyPI

PyPI publishing is automated by `.github/workflows/publish.yml` on pushed
`v*` tags using trusted publishing (no token) through the GitHub `Release`
environment.

1. Update version in `dl_coursera/__init__.py`.
2. Update `CHANGELOG.md` (move `Unreleased` or add a new version section).
3. Run tests, then commit and tag:
   ```bash
   git add dl_coursera/__init__.py CHANGELOG.md
   git commit -m "Release vX.Y.Z"
   git tag -a vX.Y.Z -m "Release vX.Y.Z"
   git push origin master
   git push origin vX.Y.Z
   ```
4. Monitor the triggered **Publish to PyPI** workflow:
   - `build`: `make build` + `make dist-check`
   - `publish`: `pypa/gh-action-pypi-publish`
5. Verify:
   ```bash
   python -c "import json,urllib.request; d=json.load(urllib.request.urlopen('https://pypi.org/pypi/dl-coursera/json')); print(d['info']['version'])"
   ```

Manual/TestPyPI publishing:

```bash
make publish-test   # upload dist/* to TestPyPI
make publish        # upload dist/* to PyPI
```

For local uploads set `TWINE_USERNAME=__token__` and
`TWINE_PASSWORD=pypi-...` (or configure `~/.pypirc`).

## Deploy a GitHub Release

1. Ensure the version commit and tag `vX.Y.Z` are pushed and PyPI release is
   complete.
2. Build Nuitka executables for all platforms (manual workflow):
   ```bash
   gh workflow run nuitka.yml --ref master
   ```
   Wait for the workflow (Windows build can take ~30-40 minutes), then download
   the three artifacts:
   - `dl_coursera-ubuntu-latest`
   - `dl_coursera-macos-latest`
   - `dl_coursera-windows-latest`
3. Create a GitHub release for tag `vX.Y.Z` with notes from `CHANGELOG.md`.
4. Download each artifact and upload its inner zip to the release:
   - `dl_coursera-X.Y.Z-nuitka-Linux-x86_64.zip`
   - `dl_coursera-X.Y.Z-nuitka-Darwin-arm64.zip`
   - `dl_coursera-X.Y.Z-nuitka-Windows-AMD64.zip`

Important: this repository had **immutable releases** enabled once. If it is
re-enabled, published releases cannot accept new assets and a deleted release's
tag name cannot be reused. In that case create a **draft** release first, upload
all assets, and only then publish. Currently immutable releases are disabled,
so assets can be uploaded after publishing.
