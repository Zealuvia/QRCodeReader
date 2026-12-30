.DEFAULT_GOAL := help

PYTHON ?= python3
VENV := .venv
VENV_PYTHON := $(VENV)/bin/python
CSV ?=
export CSV

.PHONY: help setup run generate test clean check-setup

help:
	@printf '%s\n' \
		'Team2Swift Converter — available commands:' \
		'  make setup                     Install dependencies into .venv' \
		'  make run                       Select a CSV using the file picker' \
		'  make run CSV="accounts.csv"    Convert a specific CSV' \
		'  make generate CSV="file.csv"   Generate HTML without opening a browser' \
		'  make test                      Run the automated tests' \
		'  make clean                     Remove .venv and Python caches'

setup:
	$(PYTHON) -m venv $(VENV)
	$(VENV_PYTHON) -m pip install -r requirements.txt

check-setup:
	@test -x "$(VENV_PYTHON)" || { echo "Run 'make setup' first."; exit 1; }
	@$(VENV_PYTHON) -c 'import reportlab' 2>/dev/null || { echo "Run 'make setup' first."; exit 1; }

run: check-setup
	@if [ -n "$$CSV" ]; then \
		$(VENV_PYTHON) team2swift_converter.py -- "$$CSV"; \
	else \
		$(VENV_PYTHON) team2swift_converter.py; \
	fi

generate: check-setup
	@test -n "$$CSV" || { echo 'Usage: make generate CSV="accounts.csv"'; exit 1; }
	@$(VENV_PYTHON) team2swift_converter.py --no-open -- "$$CSV"

test: check-setup
	$(VENV_PYTHON) -m unittest discover -s tests -v

clean:
	rm -rf "$(VENV)" __pycache__ tests/__pycache__
