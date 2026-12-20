VENV ?= tmp/venv
SYSTEM_PYTHON ?= python3
VENV_STAMP := $(VENV)/.installed

ifeq ($(OS),Windows_NT)
VENV_PYTHON := $(VENV)/Scripts/python.exe
else
VENV_PYTHON := $(VENV)/bin/python
endif
PYTHON := $(VENV_PYTHON)

SLUG ?= happiness
TESTS ?=

.PHONY: help install venv pre-commit pre-commit-all test test-ci smoke \
	test-unit test-crawl test-crawl-one test-cli test-nuitka format build \
	dist-check publish-test publish nuitka clean-tests clean

help:
	@echo "Typical tasks:"
	@echo "  make install                      Install dev + deploy dependencies into $(VENV)"
	@echo "  make venv                         Create $(VENV), install dev + deploy deps, install git hook"
	@echo "  make pre-commit                   Run hooks on staged/changed files"
	@echo "  make pre-commit-all               Run hooks on all files"
	@echo "  make test                         Smoke + all unit tests (./test.sh)"
	@echo "  make test-ci                      Run unit tests without ./test.sh (CI)"
	@echo "  make test-unit [TESTS=...]        Unit tests only"
	@echo "  make smoke                        CLI version/help smoke test"
	@echo "  make test-crawl                   Crawl all courses with example/Crawler.py"
	@echo "  make test-crawl-one SLUG=happiness  Crawl one course"
	@echo "  make test-cli SLUG=happiness      Run local CLI download into tmp/local-test"
	@echo "  make test-nuitka SLUG=advanced-modeling  Run built Linux Nuitka executable"
	@echo "  make format                       Format with black"
	@echo "  make build                        Build sdist and wheel"
	@echo "  make dist-check                   Validate distributions with twine"
	@echo "  make publish-test                 Upload distributions to TestPyPI"
	@echo "  make publish                      Upload distributions to PyPI"
	@echo "  make nuitka                       Build standalone executables into tmp/nuitka"
	@echo "  make clean-tests                  Remove local test output"

$(VENV_STAMP): pyproject.toml
	$(SYSTEM_PYTHON) -m venv "$(VENV)"
	"$(VENV_PYTHON)" -m pip install --upgrade pip
	"$(VENV_PYTHON)" -m pip install -e ".[dev,deploy]"
	@touch "$@"

venv: $(VENV_STAMP)
	$(PYTHON) -m pre_commit install
	@echo "Virtual environment ready at $(VENV)"
	@echo "Activate with: source $(VENV)/bin/activate"

install: $(VENV_STAMP)
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -e ".[dev,deploy]"

pre-commit: venv
	$(PYTHON) -m pre_commit run

pre-commit-all: venv
	$(PYTHON) -m pre_commit run --all-files

test: $(VENV_STAMP)
	./test.sh

test-ci: $(VENV_STAMP)
	$(PYTHON) -m unittest -v

smoke: $(VENV_STAMP)
	./test.sh smoke

test-unit: $(VENV_STAMP)
	./test.sh unit $(TESTS)

test-crawl: $(VENV_STAMP)
	./test.sh crawl

test-crawl-one: $(VENV_STAMP)
	./test.sh crawl $(SLUG)

test-cli: $(VENV_STAMP)
	./test.sh cli $(SLUG)

test-nuitka: $(VENV_STAMP)
	./test.sh nuitka $(SLUG)

format: $(VENV_STAMP)
	$(PYTHON) -m black .

build: $(VENV_STAMP)
	$(PYTHON) -m build

dist-check: $(VENV_STAMP)
	$(PYTHON) -m twine check --strict dist/*

publish-test: $(VENV_STAMP)
	$(PYTHON) -m twine upload --repository testpypi dist/*

publish: $(VENV_STAMP)
	$(PYTHON) -m twine upload dist/*

nuitka: $(VENV_STAMP)
	$(PYTHON) dl_coursera_nuitka.py

clean-tests:
	rm -rf tmp/local-test tmp/local-test-nuitka

clean:
	rm -rf build dist dl_coursera.egg-info
