"""Load landing files into raw.intervention_events (append-only, one batch at a time).

Idempotent per batch: re-loading a batch deletes its rows first (keyed on _batch_id).
Raw keeps EVERYTHING as received, duplicates included. Cleaning belongs to dbt staging.
"""
import argparse, pathlib, os, duckdb

LANDING = pathlib.Path(__file__).resolve().parent.parent / "data" / "landing"
DB = os.environ.get("DUCKDB_PATH", str(pathlib.Path(__file__).resolve().parent.parent / "lab.duckdb"))

DDL = """
create schema if not exists raw;
create table if not exists raw.intervention_events (
    event_id varchar, intervention_id varchar, site_id varchar, event_type varchar,
    event_ts timestamp, planned_date date, minutes integer, cost_eur double, reason varchar,
    _batch_id varchar, _loaded_at timestamp
);
"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--through", help="only load batches up to this date (YYYY-MM-DD)")
    ap.add_argument("--only", help="load a single batch date")
    a = ap.parse_args()
    con = duckdb.connect(DB)
    con.execute(DDL)
    for f in sorted(LANDING.glob("batch_*.jsonl")):
        batch = f.stem.removeprefix("batch_")
        if (a.only and batch != a.only) or (a.through and batch > a.through):
            continue
        con.execute("delete from raw.intervention_events where _batch_id = ?", [batch])
        con.execute(f"""
            insert into raw.intervention_events
            select event_id, intervention_id, site_id, event_type, event_ts::timestamp,
                   planned_date::date, minutes::integer, cost_eur::double, reason,
                   ?, now()::timestamp
            from read_json_auto('{f}', columns={{event_id:'varchar', intervention_id:'varchar',
                 site_id:'varchar', event_type:'varchar', event_ts:'varchar', planned_date:'varchar',
                 minutes:'integer', cost_eur:'double', reason:'varchar'}}, format='newline_delimited')
        """, [batch])
        n = con.execute("select count(*) from raw.intervention_events where _batch_id=?", [batch]).fetchone()[0]
        print(f"loaded batch {batch}: {n} rows")
    print("total raw rows:", con.execute("select count(*) from raw.intervention_events").fetchone()[0])

if __name__ == "__main__":
    main()
