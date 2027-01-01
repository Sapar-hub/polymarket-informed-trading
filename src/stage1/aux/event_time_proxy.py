"""Market proxy of event times (decision #61, item 1): for each case in data/raw/events.csv, YES-resolved markets matching keywords
that close in [lo, hi]; per market the first 10-minute bucket whose YES VWAP >= 0.9 and never < 0.8 afterwards (until close).
Proxy of the event = earliest such bucket over its markets. Output: reports/tables/event_time_proxy{,_markets}.csv"""
from __future__ import annotations
import pandas as pd
from common import ROOT, cfg, con, logger

c = cfg(); db = con(c); log = logger("aux_event_time_proxy"); TAB = ROOT / c["paths"]["tables"]; PROC = ROOT / c["paths"]["processed"]
TR = ROOT / c["paths"]["trades_glob"]
SPEC = {  # keywords (SQL on question) and close window; deliberately broad, the market list is printed for review
    "iran_strike_2025_06_13": ("question ilike '%israel%' and question ilike '%iran%'", "2025-06-12", "2025-06-20"),
    "us_strike_2025_06_21": ("question ilike '%iran%' and (question ilike '%us %' or question ilike '%u.s.%' or question ilike '%united states%' or question ilike '%trump%')", "2025-06-21", "2025-06-29"),
    "iran_strike_2026_02_28": ("(question ilike '%iran%' or question ilike '%khamenei%')", "2026-02-27", "2026-03-07"),
    "maduro_2026_01_03": ("(question ilike '%maduro%' or question ilike '%venezuela%')", "2026-01-02", "2026-01-10"),
    "tariff_pause_2025_04_09": ("question ilike '%tariff%' and (question ilike '%pause%' or question ilike '%reduce%')", "2025-04-08", "2025-04-17"),
    "china_tariff_2025_10_10": ("question ilike '%tariff%' and question ilike '%china%'", "2025-10-09", "2025-10-31"),
    "zachxbt_2026_02_26": ("(question ilike '%zachxbt%' or question ilike '%axiom%')", "2026-02-25", "2026-03-05"),
    "iran_moratorium_2026": ("question ilike '%iran%'", "2026-03-22", "2026-03-31"),
}
rows = []
for ev, (kw, lo, hi) in SPEC.items():
    mk = db.sql(f"""select market_id, event_id, question, close_ts from '{PROC}/markets_universe.parquet'
        where y1 = 1 and {kw} and close_ts >= '{lo}'::timestamptz and close_ts < '{hi}'::timestamptz""").df()
    if not len(mk): log.info("%s: no markets", ev); continue
    db.register("mk", mk)
    lo_ts = pd.Timestamp(lo, tz="UTC") - pd.Timedelta(days=10)
    x = db.sql(f"""with t as (select market_id, time_bucket(interval 10 minute, "timestamp"::timestamptz) b,
            case when outcome = 'Yes' then price when outcome = 'No' then 1 - price end py, price * quantity v
          from read_parquet('{TR}', hive_partitioning = 1) where market_id in (select market_id from mk)
            and "timestamp"::timestamptz >= '{lo_ts}'::timestamptz and "timestamp"::timestamptz < '{hi}'::timestamptz + interval 1 day
            and outcome in ('Yes', 'No')),
        bk as (select market_id, b, sum(py * v) / sum(v) vw from t group by 1, 2),
        s as (select *, min(vw) over (partition by market_id order by b rows between current row and unbounded following) fut_min from bk)
        select market_id, min(b) cross_ts from s where vw >= 0.9 and fut_min >= 0.8 group by 1""").df()
    m = mk.merge(x, on="market_id", how="left"); m["case"] = ev; rows.append(m)
    log.info("%s\n%s", ev, m.sort_values("cross_ts")[["event_id", "question", "close_ts", "cross_ts"]].head(25).to_string())
M = pd.concat(rows); M.to_csv(TAB / "event_time_proxy_markets.csv", index=False)
