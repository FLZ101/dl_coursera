#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

usage() {
  cat <<'EOF'
Usage: ./test.sh [command] [arguments...]

Commands:
  (none)                  Run smoke checks and all unit tests
  smoke                   Check CLI --version and --help
  unit [unittest args...] Run python -m unittest -v [args...]
  crawl [--spec] [slug...]
                          Run example/Crawler.py (no slugs = all courses)
  cli [options] slug      Run local CLI download into tmp/local-test
  nuitka [options] [slug] Run the newest built Linux Nuitka executable
  help                    Show this help

Environment:
  PYTHON        Python interpreter override
  COOKIES_FILE  Cookies file path (default: ./cookies.txt)

Requires ./cookies.txt for all commands except help.
EOF
}

if [[ $# -gt 0 && ( "$1" == "help" || "$1" == "-h" || "$1" == "--help" ) ]]; then
  usage
  exit 0
fi

COOKIES_FILE="${COOKIES_FILE:-$SCRIPT_DIR/cookies.txt}"
if [[ ! -s "$COOKIES_FILE" ]]; then
  echo "Error: cookies file not found or empty: $COOKIES_FILE" >&2
  echo "Export cookies from your Coursera browser session first (see README)." >&2
  exit 1
fi
COOKIES_FILE="$(cd "$(dirname "$COOKIES_FILE")" && pwd)/$(basename "$COOKIES_FILE")"

if [[ -z "${PYTHON:-}" ]]; then
  if [[ -x "$SCRIPT_DIR/tmp/venv/bin/python" ]]; then
    PYTHON="$SCRIPT_DIR/tmp/venv/bin/python"
  elif command -v python3 >/dev/null 2>&1; then
    PYTHON=python3
  elif command -v python >/dev/null 2>&1; then
    PYTHON=python
  else
    echo "Error: Python interpreter not found." >&2
    exit 1
  fi
fi

export PYTHONPATH="$SCRIPT_DIR${PYTHONPATH:+:$PYTHONPATH}"
export DL_COURSERA_COOKIES_BASE64="$("$PYTHON" - "$COOKIES_FILE" <<'PY'
import base64
import pathlib
import sys

print(base64.b64encode(pathlib.Path(sys.argv[1]).read_bytes()).decode('ascii'))
PY
)"

OUTDIR="${CLI_OUTDIR:-$SCRIPT_DIR/tmp/local-test}"
NUITKA_OUTDIR="${NUITKA_OUTDIR:-$SCRIPT_DIR/tmp/local-test-nuitka}"

run_smoke() {
  "$PYTHON" dl_coursera_run.py --version
  "$PYTHON" dl_coursera_run.py --help >/dev/null
  echo "CLI smoke passed."
}

run_unit() {
  "$PYTHON" -m unittest -v "$@"
}

run_crawl() {
  echo "Running example/Crawler.py $*"
  "$PYTHON" example/Crawler.py "$@"
}

run_cli() {
  if [[ $# -eq 0 ]]; then
    echo "Usage: ./test.sh cli [options] slug" >&2
    exit 2
  fi
  echo "Running CLI download into $OUTDIR"
  "$PYTHON" dl_coursera_run.py \
    --cookies "$COOKIES_FILE" \
    --outdir "$OUTDIR" \
    "$@"
}

run_nuitka() {
  local binary=""
  if [[ $# -gt 0 && "$1" == "--binary" ]]; then
    if [[ $# -lt 2 ]]; then
      echo "Error: --binary requires a path." >&2
      exit 2
    fi
    binary="$2"
    shift 2
  fi

  if [[ -z "$binary" ]]; then
    binary="$(
      ls -t "$SCRIPT_DIR"/tmp/nuitka/dl_coursera-*nuitka*Linux*/dl_coursera \
        2>/dev/null | head -n 1 || true
    )"
  fi

  if [[ -z "$binary" || ! -x "$binary" ]]; then
    echo "Error: Linux Nuitka executable not found." >&2
    echo "Build one with: make nuitka" >&2
    exit 1
  fi

  if [[ $# -eq 0 ]]; then
    set -- advanced-modeling
  fi

  echo "Using Nuitka executable: $binary"
  "$binary" --version
  "$binary" \
    --cookies "$COOKIES_FILE" \
    --outdir "$NUITKA_OUTDIR" \
    "$@"
}

command="${1:-default}"
if [[ $# -gt 0 ]]; then
  shift
fi

case "$command" in
  default | all)
    run_smoke
    run_unit "$@"
    if [[ "$command" == "all" ]]; then
      run_crawl
    fi
    ;;
  smoke)
    run_smoke
    ;;
  unit)
    run_unit "$@"
    ;;
  crawl)
    run_crawl "$@"
    ;;
  cli)
    run_cli "$@"
    ;;
  nuitka)
    run_nuitka "$@"
    ;;
  *)
    echo "Error: unknown command: $command" >&2
    usage >&2
    exit 2
    ;;
esac
