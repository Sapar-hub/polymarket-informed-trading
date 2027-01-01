"""Stage 1, step 2c: universe v3 (decision #63).

Outcome: in-sample winner as before; otherwise SII: exact 1/0, or for a closed market token-0 price >= 0.99 -> YES, <= 0.01 -> NO
(the SII snapshot keeps the last price, not the payout; checked against Gamma). Coverage date C = 2026-08-31.
Market in v3 if planned end (SII end_date) <= C and (vgregoire expiration <= C or missing), outcome known, >= 20 wallets.
Outputs: data/processed/markets_universe_v3.parquet, data/interim/stage1/markets_all_v3add.parquet (input of step_03 for the added
markets: in_universe := added, y1 := v3 outcome), reports/tables/universe_v3_added.csv, universe_v3_unknown.csv
"""
from __future__ import annotations
import numpy as np, pandas as pd
from common import ROOT, cfg, con, logger

c = cfg(); db = con(c); log = logger("stage1_step02c")
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]
C = pd.Timestamp("2026-08-31 23:59:59", tz="UTC"); MINW = c["universe"]["min_unique_wallets"]
SII = ROOT / c["paths"]["sii_markets"]

m = pd.read_parquet(OUT / "markets_all.parquet")
s = db.sql(f"""select id market_id, closed, try_cast(json_extract_string(replace(outcome_prices, '''', '"'), '$[0]') as double) p0
    from '{SII}'""").df()
m = m.merge(s, on="market_id", how="left")
y_sii = np.where((m.closed == 1) & (m.p0 >= 0.99), 1.0, np.where((m.closed == 1) & (m.p0 <= 0.01), 0.0, np.nan))
m["y_v3"] = np.where(m.status.eq("resolved_1_0"), m.y1, y_sii)
m.loc[m.status.isin(["fifty_fifty", "inconsistent"]), "y_v3"] = np.nan
m["planned_le_C"] = (m.planned_end_sii <= C) & (m.end_ts.isna() | (m.end_ts <= C))
m["in_universe_v3"] = m.planned_le_C & m.y_v3.notna() & (m.n_wallets >= MINW)
m["added_v3"] = m.in_universe_v3 & ~m.in_universe.fillna(False)
lost = m.in_universe.fillna(False) & ~m.in_universe_v3
log.info("v2 %d, v3 %d, added %d, v2 markets not in v3 %d", m.in_universe.sum(), m.in_universe_v3.sum(), m.added_v3.sum(), lost.sum())
if lost.any():
    log.info("v2 not in v3 (y1 vs y_v3 / planned):\n%s", m[lost][["market_id", "status", "y1", "y_v3", "planned_end_sii", "end_ts"]].head(20).to_string())

unk = m[m.planned_le_C & m.y_v3.isna() & (m.n_wallets >= MINW)]
unk.groupby(["category", "status"]).size().rename("n").reset_index().to_csv(TAB / "universe_v3_unknown.csv", index=False)
log.info("planned <= C, >= %d wallets, outcome unknown: %d (by status %s)", MINW, len(unk), unk.status.value_counts().to_dict())

# bias check: YES share, added vs base, deadline markets; inside added: resolved in sample vs after
m["res_in_sample"] = m.status.eq("resolved_1_0")
a = m[m.in_universe_v3].assign(set=np.where(m.added_v3[m.in_universe_v3], "added", "base"))
tab = (a.groupby(["category", "market_type", "set"]).agg(n=("market_id", "size"), yes=("y_v3", "mean"), res_in_sample=("res_in_sample", "mean"))
       .unstack("set"))
tab.columns = [f"{x}_{y}" for x, y in tab.columns]; tab = tab.reset_index()
tab.to_csv(TAB / "universe_v3_added.csv", index=False)
dl = a[a.market_type == "deadline_resolved"]
chk = dl.groupby(["set", "res_in_sample"]).agg(n=("market_id", "size"), yes=("y_v3", "mean")).reset_index()
chk.to_csv(TAB / "universe_v3_yes_check.csv", index=False)
log.info("deadline markets YES share:\n%s", chk.to_string())
log.info("added by category:\n%s", a[a.set == "added"].groupby("category").agg(n=("market_id", "size"), yes=("y_v3", "mean"),
                                                                                 in_sample=("res_in_sample", "mean")).to_string())

uni3 = m[m.in_universe_v3].copy(); uni3["y1"] = uni3.y_v3; uni3["in_universe"] = True
uni3.drop(columns=["closed", "p0"]).to_parquet(PROC / "markets_universe_v3.parquet", index=False)
add = m.copy(); add["y1"] = np.where(add.added_v3, add.y_v3, add.y1); add["in_universe"] = add.added_v3
add.drop(columns=["closed", "p0"]).to_parquet(OUT / "markets_all_v3add.parquet", index=False)
