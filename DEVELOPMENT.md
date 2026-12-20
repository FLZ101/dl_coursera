# Development

The project uses `pyproject.toml` for packaging and dependencies. A `Makefile`
provides the typical development tasks.

## Local setup

Create the virtual environment at `tmp/venv` and install development and deploy
dependencies:

```
$ make venv
$ source tmp/venv/bin/activate
```

`make venv` also installs the git pre-commit hook. `make pre-commit` and
`make pre-commit-all` ensure the hook is installed before running.

`make venv` installs the package in editable mode with the `dev` and `deploy`
extras (pre-commit, black, build, twine, Nuitka, etc.).

Run `make help` to list all targets.

## Formatting and hooks

```
$ make format          # format with black
$ make pre-commit      # run hooks on staged/changed files
$ make pre-commit-all  # run hooks on all files
```

## Local tests

Live tests and examples require `./cookies.txt` (exported from a Coursera
browser session):

```
$ make test                          # CLI smoke + all unit tests
$ make test-unit                     # all unit tests
$ make test-unit TESTS=test.test_app # selected test module/class
$ make smoke                         # CLI --version and --help
$ make test-crawl                    # crawl all courses in example/Crawler.py
$ make test-crawl-one SLUG=happiness # crawl one course
$ make test-cli SLUG=happiness       # CLI download into tmp/local-test
$ make test-nuitka SLUG=advanced-modeling  # test built Linux executable
```

The `test-crawl*`, `test-cli`, and `test-nuitka` targets use `./test.sh`, which
sets up `DL_COURSERA_COOKIES_BASE64` from `cookies.txt` automatically. You can
also run `./test.sh help` to see its commands.

## Standalone executables

Build the CLI/TUI and GUI onefile executables for the current platform with
Nuitka. Outputs are written to `tmp/nuitka/`:

```
$ make nuitka
$ ./test.sh nuitka advanced-modeling
```

## Build distributions locally

```
$ make clean
$ make build
$ make dist-check
```

`make build` creates the sdist and wheel in `dist/`; `make dist-check` runs
`twine check --strict` on them.

## Publishing

Publishing to PyPI is automated by `.github/workflows/publish.yml`. Pushing a
tag such as `v1.2.0` builds the distributions, runs `twine check`, and uploads
them with PyPI trusted publishing. The GitHub `Release` environment must be
configured for trusted publishing before the first release.

### Set up trusted publishing

1. In the GitHub repository, open **Settings -> Environments**, create an
   environment named exactly `Release`, and save it. No environment secrets are
   needed because trusted publishing uses OIDC instead of a PyPI token.

2. On PyPI, sign in to the account that owns the `dl_coursera` project, open
   **Publishing**, and add a new trusted publisher with these values:

   * Owner: `FLZ101`
   * Repository name: `dl_coursera`
   * Workflow name: `publish.yml`
   * Environment name: `Release`

3. Trigger a release by pushing a version tag:

   ```
   git tag v1.2.0
   git push origin v1.2.0
   ```

   You can also run **Actions -> Publish to PyPI -> Run workflow** manually.

To test the release pipeline without touching the real project, add the same
trusted publisher on TestPyPI and temporarily point the publish action at
`https://test.pypi.org/legacy/`.

### Publish locally

```
$ make clean
$ make build
$ make dist-check
$ make publish-test   # upload to TestPyPI first
$ make publish        # upload to PyPI
```

For local publishing you need a PyPI API token or account credentials for the
`dl_coursera` project. With an API token, pass it through the environment:

```
$ TWINE_USERNAME=__token__ TWINE_PASSWORD=pypi-... make publish
```

You can configure `twine` repositories and credentials in `~/.pypirc` instead of
passing them on every command.
