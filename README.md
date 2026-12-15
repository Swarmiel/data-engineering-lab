# data-engineering-lab

Synthetic "interventions across sites" pipeline: Python ingestion → DuckDB (local) / BigQuery (cloud) → dbt (staging, intermediate, marts).
All data is synthetic and generated locally. No credentials are stored in this repo.

## Install (WSL / Linux / macOS)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh   # once, if uv is missing
git clone git@github.com:<your-user>/data-engineering-lab.git
cd data-engineering-lab
make install        # = uv sync --frozen (creates .venv from uv.lock)
```

## Run

```bash
make all            # reset, generate data, ingest, dbt seed, dbt build
make help           # list individual steps
```

Inspect the result: `uv run python -c "import duckdb; print(duckdb.connect('lab.duckdb').sql('select * from analytics_marts.mart_site_daily limit 5'))"`

## BigQuery (optional, needs your own GCP project)

```bash
gcloud auth application-default login
export GCP_PROJECT=<your-project-id>
make build ARGS="--target bq"
```
