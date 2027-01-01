"""Stage 3, step 7 (decision #82): random-outcome runs (laws of #80) for the betting unit chosen in step 6.
Samples: markets closed by 15.03.2026 (ACDC April window) and all of U1. Outputs: reports/tables/orca_null_unit{,_checks}.csv"""
from __future__ import annotations
import sys
import pandas as pd
from step_03_null import D, TAB, log, run_sample
v = (D / "chosen_unit.txt").read_text(); B = pd.read_parquet(D / "units.parquet"); B = B[B["var"] == v]
wm = pd.read_parquet(D / "wallet_markets.parquet"); wm = wm[wm.u1]
mk = pd.read_parquet(D.parent / "stage1/markets_all.parquet", columns=["market_id", "close_ts"])
cut = set(mk[mk.close_ts <= pd.Timestamp("2026-03-15 23:59:59", tz="UTC")].market_id)
rows, chk = [], []
for lab, d, w in (("april_window", B[B.cut], wm[wm.market_id.isin(cut)]), ("u1_full", B, wm)):
    r, k, _ = run_sample(d, w, lab); rows += r; chk += k
t = pd.DataFrame(rows); t.insert(0, "unit", v); t.to_csv(TAB / "orca_null_unit.csv", index=False)
k = pd.DataFrame(chk); k.to_csv(TAB / "orca_null_unit_checks.csv", index=False)
log.info("unit %s, J and M:\n%s", v, t[t.law.isin(["J", "M"])].round(3).to_string()); log.info("checks:\n%s", k[k.law.isin(["J", "M"])].round(0).to_string())
