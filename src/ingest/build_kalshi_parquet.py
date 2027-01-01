"""Шаг 6: сборка data/interim/kalshi_markets.parquet из постраничных JSON."""
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/kalshi"
OUT = ROOT / "data/interim/kalshi_markets.parquet"


def scalar(v):
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return v


def main():
    files = sorted(RAW.glob("markets_*.json"))
    records = []
    for path in files:
        d = json.loads(path.read_text(encoding="utf-8"))
        records.extend(d.get("markets", []))
    if not records:
        print("NO RECORDS")
        return
    cols = sorted({k for r in records if isinstance(r, dict) for k in r})
    table = pa.Table.from_pylist([{c: scalar(r.get(c)) for c in cols} for r in records])
    pq.write_table(table, OUT, compression="zstd")
    print(f"kalshi_markets.parquet: pages={len(files)} rows={len(records)} cols={len(cols)}")


if __name__ == "__main__":
    main()
