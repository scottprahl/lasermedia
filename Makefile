PACKAGE         := lasermedia
GITHUB_USER     := scottprahl

PY_VERSION      ?= 3.14
UV              ?= uv
UV_CACHE_DIR    ?= .uv-cache
MPL_CACHE_DIR   := .matplotlib
MPLCONFIGDIR_LOCAL := $(CURDIR)/$(MPL_CACHE_DIR)
RUN             := MPLCONFIGDIR=$(MPLCONFIGDIR_LOCAL) UV_CACHE_DIR=$(UV_CACHE_DIR) $(UV) run --no-sync --extra dev
RUN_DOCS        := MPLCONFIGDIR=$(MPLCONFIGDIR_LOCAL) UV_CACHE_DIR=$(UV_CACHE_DIR) $(UV) run --no-sync --extra docs
RUN_LITE        := MPLCONFIGDIR=$(MPLCONFIGDIR_LOCAL) UV_CACHE_DIR=$(UV_CACHE_DIR) $(UV) run --no-sync --extra lite
RM              ?= rm -f
RMR             ?= rm -rf

DOCS_DIR        := docs
HTML_DIR        := $(DOCS_DIR)/_build/html
PLOTS_DIR       := plots
OUT_ROOT        := _site
OUT_DIR         := $(OUT_ROOT)/$(PACKAGE)
STAGE_DIR       := .lite_src
DOIT_DB         := .jupyterlite.doit.db
LITE_CONFIG     := $(PACKAGE)/jupyter_lite_config.json

PAGES_BRANCH    := gh-pages
WORKTREE        := .gh-pages
REMOTE          := origin

HOST            := 127.0.0.1
PORT            := 8000

PYTEST_OPTS     :=
SPHINX_OPTS     := -T -E -b html -d $(DOCS_DIR)/_build/doctrees -D language=en

PYLINT_TARGETS  := $(PACKAGE)/*.py tests/*.py scripts/*.py
YAML_TARGETS    := .github/workflows/citation.yaml .github/workflows/pypi.yaml .github/workflows/test.yaml .readthedocs.yaml
RST_TARGETS     := README.rst $(DOCS_DIR)/usage.rst
RST_SPHINX_TARGETS := $(DOCS_DIR)/index.rst
RST_AUTOMODAPI_TARGETS := $(DOCS_DIR)/api.rst

.DEFAULT_GOAL := help

.PHONY: help
help:
	@echo "Build Targets:"
	@echo "  dist           - Build sdist+wheel locally"
	@echo "  html           - Build Sphinx HTML documentation"
	@echo "  import-data    - Import the raw spectra into package data"
	@echo "  lab            - Start jupyterlab"
	@echo "  plots          - Generate static spectra graphs into $(PLOTS_DIR)"
	@echo "  venv           - Install dependencies"
	@echo ""
	@echo "Test Targets:"
	@echo "  test           - Run pytest on python files"
	@echo "  note-test      - Run notebook regression tests when present"
	@echo ""
	@echo "Packaging Targets:"
	@echo "  rcheck         - Distribution release checks"
	@echo "  manifest-check - Validate MANIFEST"
	@echo "  pylint-check   - Run pylint"
	@echo "  pyroma-check   - Validate overall packaging"
	@echo "  rst-check      - Validate RST files"
	@echo "  ruff-check     - Run ruff"
	@echo "  yaml-check     - Validate YAML files"
	@echo ""
	@echo "JupyterLite Targets:"
	@echo "  lite           - Build JupyterLite site into $(OUT_DIR)"
	@echo "  lite-serve     - Serve $(OUT_DIR) at http://$(HOST):$(PORT)"
	@echo "  lite-deploy    - Upload to github"
	@echo "  run            - Build and serve the JupyterLite site"
	@echo ""
	@echo "Clean Targets:"
	@echo "  clean          - Remove build caches and docs output"
	@echo "  lite-clean     - Remove JupyterLite outputs"
	@echo "  realclean      - clean + remove .venv and uv.lock"

.PHONY: venv
venv:
	@UV_CACHE_DIR=$(UV_CACHE_DIR) $(UV) sync --python $(PY_VERSION) --extra dev --extra docs --extra lite

.PHONY: dist
dist:
	$(RUN) python -m build

.PHONY: html
html:
	@mkdir -p "$(HTML_DIR)"
	$(RUN_DOCS) sphinx-build $(SPHINX_OPTS) "$(DOCS_DIR)" "$(HTML_DIR)"
	@command -v open >/dev/null 2>&1 && open "$(HTML_DIR)/index.html" >/dev/null 2>&1 || true

.PHONY: lab
lab:
	@echo "==> Registering Jupyter kernel in .venv"
	@$(RMR) ".venv/share/jupyter/kernels/python3"
	$(RUN) python -m ipykernel install --sys-prefix --name python3 --display-name "Python 3"
	@echo "==> Launching JupyterLab with uv-managed environment"
	JUPYTER_PREFER_ENV_PATH=1 $(RUN) python -m jupyter lab --ServerApp.root_dir="$(CURDIR)"

.PHONY: import-data
import-data:
	$(RUN) python scripts/import_legacy_data.py

.PHONY: plots
plots:
	$(RUN) python -m lasermedia.plotting --all --outdir "$(PLOTS_DIR)"

.PHONY: test
test:
	$(RUN) pytest $(PYTEST_OPTS) tests --ignore=tests/test_all_notebooks.py

.PHONY: note-test
note-test:
	@if [ -f tests/test_all_notebooks.py ]; then \
		$(RUN) pytest --verbose tests/test_all_notebooks.py; \
	else \
		echo "No notebook regression tests defined"; \
	fi

.PHONY: pylint-check
pylint-check:
	PYLINTHOME=.pylint.d $(RUN) pylint $(PYLINT_TARGETS)
	@if [ -f .github/scripts/update_citation.py ]; then \
		PYLINTHOME=.pylint.d $(RUN) pylint --from-stdin github_scripts_update_citation < .github/scripts/update_citation.py; \
	else \
		echo "No root .github/scripts/update_citation.py to lint"; \
	fi

.PHONY: ruff-check
ruff-check:
	$(RUN) ruff check

.PHONY: rst-check
rst-check:
	$(RUN) rstcheck $(RST_TARGETS)
	@if [ -n "$(RST_SPHINX_TARGETS)" ]; then \
		$(RUN) rstcheck --ignore-directives include,toctree $(RST_SPHINX_TARGETS); \
	fi
	@if [ -n "$(RST_AUTOMODAPI_TARGETS)" ]; then \
		$(RUN) rstcheck --ignore-directives automodule,automodapi $(RST_AUTOMODAPI_TARGETS); \
	fi

.PHONY: yaml-check
yaml-check:
	$(RUN) yamllint $(YAML_TARGETS)

.PHONY: manifest-check
manifest-check:
	$(RUN) python scripts/run_manifest_check.py

.PHONY: pyroma-check
pyroma-check:
	$(RUN) python scripts/run_pyroma_check.py

.PHONY: rcheck
rcheck:
	@$(MAKE) realclean
	@$(MAKE) ruff-check
	@$(MAKE) pylint-check
	@$(MAKE) rst-check
	@$(MAKE) yaml-check
	@$(MAKE) manifest-check
	@$(MAKE) pyroma-check
	@$(MAKE) html
	@$(MAKE) lite
	@$(MAKE) dist
	@$(MAKE) test
	@$(MAKE) note-test

.PHONY: run
run: lite lite-serve

.PHONY: lite
lite: lite-clean dist $(LITE_CONFIG)
	@echo "==> Staging notebooks from $(DOCS_DIR) -> $(STAGE_DIR)"
	@mkdir -p "$(STAGE_DIR)"
	@if ls "$(DOCS_DIR)"/*.ipynb >/dev/null 2>&1; then \
		cp "$(DOCS_DIR)"/*.ipynb "$(STAGE_DIR)"; \
		$(RUN) python -m jupyter nbconvert --clear-output --inplace "$(STAGE_DIR)"/*.ipynb; \
	else \
		echo "No notebooks to stage"; \
	fi
	@echo "==> Staging data files"
	@mkdir -p "$(STAGE_DIR)/data"
	cp -R "$(PACKAGE)/data/." "$(STAGE_DIR)/data"
	@echo "==> Building JupyterLite"
	$(RUN_LITE) jupyter lite build \
		--config="$(LITE_CONFIG)" \
		--contents="$(STAGE_DIR)" \
		--output-dir="$(OUT_DIR)"
	@touch "$(OUT_DIR)/.nojekyll"

.PHONY: lite-serve
lite-serve:
	@test -d "$(OUT_DIR)" || { echo "Run 'make lite' first."; exit 1; }
	@echo "Serving at http://$(HOST):$(PORT)/$(PACKAGE)/?disableCache=1"
	$(RUN_LITE) python -m http.server -d "$(OUT_ROOT)" --bind $(HOST) $(PORT)

.PHONY: lite-deploy
lite-deploy:
	@echo "==> Sanity check"
	@test -d "$(OUT_DIR)" || { echo "Run 'make lite' first."; exit 1; }
	@echo "==> Ensure $(PAGES_BRANCH) branch exists"
	@if ! git show-ref --verify --quiet refs/heads/$(PAGES_BRANCH); then \
	  CURRENT=$$(git branch --show-current); \
	  git switch --orphan $(PAGES_BRANCH); \
	  git commit --allow-empty -m "Initialize $(PAGES_BRANCH)"; \
	  git switch $$CURRENT; \
	fi
	@echo "==> Setup deployment worktree"
	@git worktree remove "$(WORKTREE)" --force 2>/dev/null || true
	@git worktree prune || true
	@$(RMR) "$(WORKTREE)"
	@git worktree add "$(WORKTREE)" "$(PAGES_BRANCH)"
	@git -C "$(WORKTREE)" pull "$(REMOTE)" "$(PAGES_BRANCH)" 2>/dev/null || true
	@echo "==> Deploy $(OUT_DIR) -> $(WORKTREE)"
	@rsync -a --delete --exclude ".git*" "$(OUT_DIR)/" "$(WORKTREE)/"
	@touch "$(WORKTREE)/.nojekyll"
	@date -u +"%Y-%m-%d %H:%M:%S UTC" > "$(WORKTREE)/.pages-ping"
	@echo "==> Commit and push"
	@cd "$(WORKTREE)" && \
	  git add -A && \
	  if git diff --quiet --cached; then \
	    echo "No changes to deploy"; \
	  else \
	    git commit -m "Deploy $$(date -u +'%Y-%m-%d %H:%M:%S UTC')" && \
	    git push "$(REMOTE)" "$(PAGES_BRANCH)" && \
	    echo "Deployed to https://$(GITHUB_USER).github.io/$(PACKAGE)/"; \
	  fi

.PHONY: lite-clean
lite-clean:
	@echo "==> Cleaning JupyterLite artifacts"
	@$(RMR) "$(STAGE_DIR)"
	@$(RMR) "$(OUT_ROOT)"
	@$(RMR) "$(DOIT_DB)"
	@$(RMR) .cache dist $(PACKAGE).egg-info

.PHONY: clean
clean: lite-clean
	@find . -name '__pycache__' -type d -exec $(RMR) {} +
	@find . -name '.DS_Store' -type f -exec $(RM) {} +
	@find . -name '.pytest_cache' -type d -prune -exec $(RMR) {} +
	@find . -name '.pylint.d' -type d -prune -exec $(RMR) {} +
	@$(RMR) .ruff_cache
	@$(RMR) $(UV_CACHE_DIR)
	@$(RMR) $(MPL_CACHE_DIR)
	@$(RMR) docs/_build
	@$(RMR) docs/.jupyter
	@$(RMR) $(PLOTS_DIR)

.PHONY: realclean
realclean: clean
	@$(RMR) .venv
	@$(RMR) uv.lock
