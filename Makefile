PY := .venv/bin/python

.PHONY: setup data agent test lint check serve

setup:
	python3 -m venv .venv
	.venv/bin/pip install -e ".[dev,agent]"

data:
	$(PY) -m farol build

agent:
	$(PY) -m farol agent "$(Q)"

test:
	$(PY) -m pytest

lint:
	.venv/bin/ruff check .
	.venv/bin/mypy src

check: lint test

serve:
	$(PY) -m http.server 8040 --directory web
