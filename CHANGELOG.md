## 1.3.0

* (01) Adds light/dark theme toggle to the web GUI
* (02) Adds English and Simplified Chinese language switching to the web GUI, defaulting to the browser language
* (03) Refines CLI help text and examples
* (04) Adds a Makefile and local test runner (`test.sh`) for setup, hooks, tests, builds, and publishing
* (05) Updates GitHub Actions workflows to use Make targets
* (06) Moves local environments, Nuitka builds, and test outputs under `tmp/`
* (07) Fixes Windows Nuitka GUI smoke test process cleanup before signing

## 1.2.0

* (01) Adds a local web GUI (`dl_coursera --gui` / `dl_coursera_gui`) with bundled HTML/CSS/JS assets
* (02) Adds a Textual-based terminal UI (`dl_coursera --tui`, or automatic when run with no arguments in an interactive terminal)
* (03) Shares validation, view state, error messages, cancellation, and preferences across CLI, TUI, and web GUI
* (04) Adds cooperative job cancellation
* (05) Builds standalone CLI/TUI and GUI executables for Linux, macOS, and Windows
* (06) Adds offline unit tests for the service layer, shared UI model, web server, and TUI
* (07) Makes subtitle selection friendlier: language lists in the web GUI and TUI, and friendly name/code parsing for `--subtitles` (spaces, names, aliases, `auto`)

## 1.1.0

* (01) Not check userId in cookies
* (02) Supports downloading quizzes
* (03) Supports selecting subtitle languages with `--subtitles`
* (04) Generates a `playlist.m3u` file for each course
* (05) Signs Windows executables with a self-signed certificate generated during the Nuitka build
* (06) Modernizes packaging with a PEP 621 `pyproject.toml`, trusted-publishing workflow, and removes legacy requirements files

## 1.0.1

* (01) Simplifies the user interface
* (02) Adds a troubleshooting guide
* (03) Adds Github CI
* (04) Generate Nuitka binaries

## 0.1.2

* (01) Removes `--email` and `--password`
* (02) Supports downloading "references" of a course
* (03) Checks whether there is a newer version
* (04) Provides SOME helpful feedbacks to users in SOME cases when dl_coursera is not used in the right way

## 0.1.1

* (01) Adds `--cookies`

## 0.1.0
