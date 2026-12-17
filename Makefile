# make check = the deterministic gate the factory requires before any PR.
# Requires: pip install pytest pytest-cov ruff mypy
PY ?= python3

.PHONY: check lint typecheck arch test

check: lint typecheck arch test

lint:
	$(PY) -m ruff check .
	$(PY) -m ruff format --check .

typecheck:
	$(PY) -m mypy

arch:
	.factory/run architecture
	.factory/run kanvas_sync validate

test:
	$(PY) -m pytest --cov --cov-report=term-missing
