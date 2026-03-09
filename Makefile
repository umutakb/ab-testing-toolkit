PYTHON ?= python3
VENV ?= .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
ABTEST := $(VENV)/bin/abtest

.PHONY: venv install demo test lint

venv:
	$(PYTHON) -m venv $(VENV)

install: venv
	$(PIP) install --upgrade pip
	$(PIP) install -e .

demo: install
	$(ABTEST) simulate --out data/ab.csv --seed 42
	$(ABTEST) analyze --data data/ab.csv --metric conversion
	$(ABTEST) cuped --data data/ab_continuous.csv --pre pre_metric --post post_metric --group group

test: install
	$(VENV)/bin/pytest -q

lint:
	@echo "Lint placeholder: add linter integration (ruff/flake8) as needed."
