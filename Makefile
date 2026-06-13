.PHONY: lint typecheck build verify test test-update dev clean test-python jupyter example-python

CONCURRENTLY := npx concurrently
RIMRAF := npx rimraf
JUPYTER_VENV ?= $(CURDIR)/.venv-jupyter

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
	@if [ ! -x "$(JUPYTER_VENV)/bin/python" ]; then \
		echo "Creating local Jupyter virtualenv at $(JUPYTER_VENV)..."; \
		python3 -m venv $(JUPYTER_VENV); \
	fi
	@echo "Installing Jupyter + Autark widget dependencies in $(JUPYTER_VENV)..."
	@$(JUPYTER_VENV)/bin/python -m pip install -q notebook ipykernel shapely
	@$(JUPYTER_VENV)/bin/python -m pip install -q -e './python[widget]'
	cd examples && $(JUPYTER_VENV)/bin/python -m notebook

clean:
	$(RIMRAF) node_modules
	$(CONCURRENTLY) \
		"cd autk-runtime && $(RIMRAF) dist build node_modules" \
		"cd gallery && $(RIMRAF) dist build node_modules"
