PACKAGE         := lasermedia

COVERAGE_MIN    := 100
REALCLEAN_PATHS := plots

include common.mk

## import-data    - Convert the raw scans in src/ into lasermedia/data
.PHONY: import-data
import-data:
	$(RUN) python -m lasermedia.importer

## plots          - Draw every spectrum as PNG and SVG files in plots/
.PHONY: plots
plots:
	$(RUN) python -m lasermedia.plotting --all --outdir plots
