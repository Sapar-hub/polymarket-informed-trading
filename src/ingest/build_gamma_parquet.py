"""Шаг 5: сборка data/interim/gamma_markets.parquet и gamma_events.parquet."""
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/gamma"
INTERIM = ROOT / "data/interim"


def scalar(v):
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return v


def build(prefix, out_name):
    files = sorted(RAW.glob(f"{prefix}_*.json"), key=lambda p: int(p.stem.rsplit("_", 1)[1]))
    records = []
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            continue
        records.extend(data)
    if not records:
        print(f"{out_name}: NO RECORDS")
        return
    cols = sorted({k for r in records if isinstance(r, dict) for k in r})
    table = pa.Table.from_pylist(
        [{c: scalar(r.get(c)) for c in cols} for r in records],
    )
    pq.write_table(table, INTERIM / out_name, compression="zstd")
    print(f"{out_name}: files={len(files)} rows={len(records)} cols={len(cols)}")


def main():
    INTERIM.mkdir(parents=True, exist_ok=True)
    # markets_closed и markets_active могут пересекаться — собираем вместе,
    # дубликаты по id учитываем в проверке.
    build("markets_closed", "gamma_markets_closed.parquet")
    build("markets_active", "gamma_markets_active.parquet")
    build("events", "gamma_events.parquet")
    # единая таблица рынков (дедупликация по id)
    import duckdb

    duckdb.sql("""
      COPY (
        SELECT * FROM read_parquet([
          'data/interim/gamma_markets_closed.parquet',
          'data/interim/gamma_markets_active.parquet'
        ], union_by_name=true) QUALIFY row_number() OVER (PARTITION BY id ORDER BY id) = 1
      ) TO 'data/interim/gamma_markets.parquet' (FORMAT PARQUET, COMPRESSION ZSTD)
    """)
    print("gamma_markets.parquet done")


if __name__ == "__main__":
    main()
