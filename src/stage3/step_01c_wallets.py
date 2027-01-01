"""Stage 3, step 1c: markets and topics per longshot wallet. Topics T9 follow ACDC's nine categories (decision #80); T7 = vgregoire categories."""
from __future__ import annotations
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stage1"))
import pandas as pd
from common import ROOT, cfg, con, logger
from rules import RX
c = cfg(); db = con(c); log = logger("stage3_step01c"); D = ROOT / "data/interim/stage3"; I = ROOT / c["paths"]["interim"]

def topic9(q, base):
    s = q.lower()
    if base in ("Sports", "Crypto", "Tech"): return base
    if RX["mention"].search(s): return "Mentions"
    if base == "Weather": return "Science"
    if RX["macro_tariffs"].search(s): return "Economy"
    return {"Politics": "Political", "Finance": "Business", "Culture": "Culture"}[base]

m = pd.read_parquet(I / "markets_all.parquet", columns=["market_id", "question", "base_category", "status", "category"])
m["topic9"] = [topic9(q, b) for q, b in zip(m.question, m.base_category)]
v3 = set(pd.read_parquet(ROOT / "data/processed/markets_universe_v3.parquet", columns=["market_id"]).market_id)
m["u1"] = m.status.eq("resolved_1_0"); m["u2"] = m.market_id.isin(v3)
m[["market_id", "topic9", "u1", "u2"]].to_parquet(D / "market_topics.parquet", index=False)
log.info("topics:\n%s", pd.crosstab(m.topic9, m.base_category).to_string())
db.register("mt", m)
db.execute(f"""copy (select wallet, w.market_id, topic9, base_category topic7, u1, u2 from '{I}/wm_A.parquet' w join mt using(market_id)
  semi join (select distinct wallet from '{D}/cand/*.parquet') cw using(wallet)) to '{D}/wallet_markets.parquet' (format parquet)""")
log.info("wallet-market rows: %s", db.sql(f"select count(*), count(distinct wallet) from '{D}/wallet_markets.parquet'").fetchall())
