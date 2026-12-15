# Every target runs inside the uv-managed virtualenv (uv run).
PY  = uv run python
DBT = cd dbt && uv run dbt
DBT_FLAGS = --profiles-dir .

.DEFAULT_GOAL := help
.PHONY: help install data load seed build reset all

help:    ## list targets
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'
install: ## create .venv from uv.lock
	uv sync --frozen
data:    ## generate synthetic landing files (data/landing/*.jsonl)
	$(PY) scripts/generate_data.py
load:    ## ingest landing files into DuckDB (ARGS="--through 2026-03-07")
	$(PY) scripts/ingest.py $(ARGS)
seed:    ## load dbt seeds (sites.csv)
	$(DBT) seed $(DBT_FLAGS)
build:   ## dbt run + test (ARGS="--select stg_sites" or "--target bq")
	$(DBT) build $(DBT_FLAGS) $(ARGS)
reset:   ## delete the local DuckDB file
	rm -f lab.duckdb lab.duckdb.wal
all: reset data load seed build ## full pipeline from scratch
