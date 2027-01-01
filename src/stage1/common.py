"""Shared helpers for stage 1: config, DuckDB connection, logging, address hashing."""
from __future__ import annotations
import hashlib, logging, os, sys
from pathlib import Path
import duckdb, yaml

ROOT = Path(__file__).resolve().parents[2]

def cfg() -> dict:
    return yaml.safe_load((ROOT / "config.yaml").read_text())

def con(c: dict | None = None) -> duckdb.DuckDBPyConnection:
    c = c or cfg()
    db = duckdb.connect()
    # env overrides let a light step run next to a heavy one without exceeding RAM
    c = {**c, 'duckdb': {**c['duckdb'], 'memory_limit': os.environ.get('STAGE1_MEM', c['duckdb']['memory_limit']),
                         'threads': int(os.environ.get('STAGE1_THREADS', c['duckdb']['threads']))}}
    db.execute(f"SET threads={c['duckdb']['threads']}; SET memory_limit='{c['duckdb']['memory_limit']}'; SET TimeZone='UTC'; SET temp_directory='{ROOT / 'data/interim/duckdb_tmp'}'; SET preserve_insertion_order=false; SET max_temp_directory_size='{c["duckdb"]["max_temp"]}'")
    return db

def trades_sql(c: dict) -> str:
    return f"read_parquet('{ROOT / c['paths']['trades_glob']}', hive_partitioning=true)"

def logger(name: str) -> logging.Logger:
    (ROOT / "logs").mkdir(exist_ok=True)
    log = logging.getLogger(name); log.setLevel(logging.INFO)
    if not log.handlers:
        fmt = logging.Formatter("%(asctime)s %(name)s %(message)s")
        for h in (logging.StreamHandler(sys.stdout), logging.FileHandler(ROOT / "logs" / f"{name}.log")):
            h.setFormatter(fmt); log.addHandler(h)
    return log

def hash_addr(a: str) -> str:
    return hashlib.sha256(a.lower().encode()).hexdigest()[:10]
