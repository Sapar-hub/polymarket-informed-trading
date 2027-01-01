"""Шаг 7 (пересборка): кандидаты рынков из SII-WANGZJ markets.parquet.

Только список, без выбора. Окна ±60 дней от ориентировочной даты события
(для событий с размытой датой используется расширенный интервал из задания).
"""
import re
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
MARKETS = ROOT / "data/raw/sii/markets.parquet"
OUT = ROOT / "data/interim/event_market_candidates.csv"

# event_id -> (ключевые слова в question, начало окна, конец окна)
RULES = {
    "iran_strike_2025_06_13": (["iran", "iranian", "israel", "israeli", "strike", "strikes"], "2025-04-14", "2025-08-12"),
    "us_strike_2025_06_21": (["iran", "iranian", "strike", "strikes", "nuclear"], "2025-04-22", "2025-08-20"),
    "iran_strike_2026_02_28": (["iran", "iranian", "strike", "strikes"], "2025-12-30", "2026-04-29"),
    "maduro_2026_01_03": (["maduro", "venezuela", "venezuelan"], "2025-11-04", "2026-03-04"),
    "tariff_pause_2025_04_09": (["tariff", "tariffs", "trade war"], "2025-02-08", "2025-06-08"),
    "china_tariff_2025_10_10": (["china", "chinese", "tariff", "tariffs"], "2025-08-11", "2025-12-09"),
    "zachxbt_2026_02_26": (["zachxbt", "hack", "hacked", "hacker", "exploit"], "2025-12-28", "2026-04-27"),
    "iran_moratorium_2026": (["iran", "iranian", "ceasefire", "moratorium"], "2026-01-01", "2026-06-30"),
    "cbs_interview_2026_03_09": (["cbs", "oil", "crude", "iran"], "2026-01-08", "2026-05-08"),
    "iran_post_2026_03_23": (["iran", "iranian", "oil", "crude"], "2026-01-22", "2026-05-22"),
}


def main():
    con = duckdb.connect()
    rows = []
    for event_id, (keywords, lo, hi) in RULES.items():
        # Словесные границы, чтобы "iran" не ловилось внутри "Tirante".
        pattern = "|".join(r"\b" + re.escape(k).replace(r"\ ", r"\s+") + r"\b" for k in keywords)
        conds = "regexp_matches(question, '" + pattern.replace("'", "''") + "')"
        q = f"""
            SELECT '{event_id}' AS event_id, id AS market_id, question, end_date AS endDate
            FROM read_parquet('{MARKETS}')
            WHERE ({conds})
              AND end_date BETWEEN TIMESTAMPTZ '{lo}' AND TIMESTAMPTZ '{hi}'
            ORDER BY question
        """
        got = con.sql(q).fetchall()
        rows.extend(got)
        print(event_id, len(got))
    con.execute("""
        CREATE TABLE candidates(event_id VARCHAR, market_id VARCHAR, question VARCHAR, endDate TIMESTAMPTZ)
    """)
    if rows:
        con.executemany("INSERT INTO candidates VALUES (?,?,?,?)", rows)
    con.sql(f"COPY candidates TO '{OUT}' (FORMAT CSV, HEADER)")
    print(f"TOTAL {len(rows)} -> {OUT}")


if __name__ == "__main__":
    main()
