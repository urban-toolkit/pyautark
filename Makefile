.PHONY: lint typecheck build verify test test-update dev clean test-python jupyter python example-python

CONCURRENTLY := npx concurrently
RIMRAF := npx rimraf
JUPYTER_VENV ?= $(CURDIR)/.venv-jupyter
JUPYTER_PYTHON ?= $(if $(wildcard /opt/homebrew/bin/python3),/opt/homebrew/bin/python3,python3)
PYTHON_VENV ?= $(CURDIR)/.venv-python
PYTHON_PYTHON ?= $(JUPYTER_PYTHON)
EXAMPLE ?= osm_pbf.py

lint:
	npm run lint

typecheck: build
	cd autk-runtime && npx tsc --noEmit --skipLibCheck

build:
	cd autk-runtime && npm run build

verify: lint typecheck

dev:
	npm install
	$(CONCURRENTLY) \
		"cd autk-runtime && npm run dev" \
		"cd $(APP) && VITE_OPEN=\"$(OPEN)\" npm run dev"

test-python:
	cd python && python -m unittest discover -s tests

jupyter:
	@$(JUPYTER_PYTHON) -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' \
		|| (echo "make jupyter requires Python >= 3.10. Set JUPYTER_PYTHON=/path/to/python3.10+" && exit 1)
	@if [ ! -x "$(JUPYTER_VENV)/bin/python" ]; then \
		echo "Creating local Jupyter virtualenv at $(JUPYTER_VENV)..."; \
		$(JUPYTER_PYTHON) -m venv $(JUPYTER_VENV); \
	fi
	@find "$(JUPYTER_VENV)" -name '._*' -delete 2>/dev/null || true
	@echo "Installing Jupyter + Autark widget dependencies in $(JUPYTER_VENV)..."
	@$(JUPYTER_VENV)/bin/python -m pip install -q --upgrade pip setuptools wheel
	@find "$(JUPYTER_VENV)" -name '._*' -delete 2>/dev/null || true
	@$(JUPYTER_VENV)/bin/python -m pip install -q notebook ipykernel shapely
	@$(JUPYTER_VENV)/bin/python -m pip install -q -e './python[widget]'
	cd examples && $(JUPYTER_VENV)/bin/python -m notebook

python example-python:
	@$(PYTHON_PYTHON) -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' \
		|| (echo "make python requires Python >= 3.10. Set PYTHON_PYTHON=/path/to/python3.10+" && exit 1)
	@if [ ! -x "$(PYTHON_VENV)/bin/python" ]; then \
		echo "Creating local Python virtualenv at $(PYTHON_VENV)..."; \
		$(PYTHON_PYTHON) -m venv $(PYTHON_VENV); \
	fi
	@find "$(PYTHON_VENV)" -name '._*' -delete 2>/dev/null || true
	@echo "Installing Autark Python dependencies in $(PYTHON_VENV)..."
	@$(PYTHON_VENV)/bin/python -m pip install -q --upgrade pip setuptools wheel
	@find "$(PYTHON_VENV)" -name '._*' -delete 2>/dev/null || true
	@$(PYTHON_VENV)/bin/python -m pip install -q -e './python[desktop]'
	@echo "Running examples/python/$(EXAMPLE)..."
	@cd examples/python && "$(abspath $(PYTHON_VENV))/bin/python" "$(EXAMPLE)"

clean:
	$(RIMRAF) node_modules
	$(CONCURRENTLY) \
		"cd autk-runtime && $(RIMRAF) dist build node_modules" \
		"cd gallery && $(RIMRAF) dist build node_modules"
