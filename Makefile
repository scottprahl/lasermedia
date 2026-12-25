PACKAGE         := lasermedia

COVERAGE_MIN    := 100

include common.mk

## import-data    - Convert the raw scans in data/ into lasermedia/data
.PHONY: import-data
import-data:
	$(RUN) python -m lasermedia.importer

## plots          - Draw every spectrum as PNG and SVG files in perl/plots/
.PHONY: plots
plots:
	$(RUN) python -m lasermedia.plotting --all --outdir perl/plots
