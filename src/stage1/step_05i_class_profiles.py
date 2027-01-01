"""Stage 1, step 5.5 (descriptive only, decision #60): profiles of the findings by class (a)/(b)/(c)/(m) and crypto_short.
Output: reports/tables/class_profiles.csv"""
from __future__ import annotations
import hashlib
import numpy as np, pandas as pd
from common import ROOT, cfg, con

c = cfg(); db = con(c)
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]
FA = pd.read_parquet(OUT / "step05" / "real_findings_with_addresses.parquet")
FA["addr_hash"] = FA.wallet.map(lambda a: hashlib.sha256(a.encode()).hexdigest()[:10])
cls = pd.read_csv(TAB / "decomp_classes.csv")[["addr_hash", "cls", "top_category"]]
m = FA[(FA.fam == "main") & FA["f_max_DBH_0.05"]][["wallet", "addr_hash"]].merge(cls, on="addr_hash")
cs = FA[(FA.fam == "cshort") & FA["f_max_DBH_0.05"]][["wallet", "addr_hash"]].assign(cls="cshort_liquidity_maker", top_category="crypto_short")
W = pd.concat([m, cs], ignore_index=True); db.register("W", W[["wallet", "cls"]])
x = db.sql(f"""with b as (select p.wallet, W.cls, p.entry_usdc s, p.entry_p, p.category, p.entry_first_ts::timestamptz ts, p.wallet_age_days,
      coalesce(case when p.entry_token = 1 then r.first1_taker else r.first2_taker end, false) tk, p.entry_shares * p.entry_y - p.entry_usdc pnl
    from read_parquet('{PROC}/positions_A/*.parquet') p join W using(wallet) left join '{OUT}/wm_roles_A.parquet' r using(wallet, market_id)
    where coalesce(p.crypto_short, false) = (W.cls = 'cshort_liquidity_maker'))
  select b.wallet, any_value(cls) cls, count(*) n_markets, sum(s) stake, sum(pnl) pnl, max(wallet_age_days) age_days_at_last_bet,
    (epoch(max(ts)) - epoch(min(ts))) / 86400 active_days, avg(tk::int) taker_share_bets, sum(s * tk::int) / sum(s) taker_share_stake,
    avg((entry_p <= 0.35)::int) longshot_share_bets, median(entry_p) med_p, any_value(w.is_mm_like) mm
  from b left join '{OUT}/wallets_A.parquet' w using(wallet) group by b.wallet""").df()
x = x.merge(W[["wallet", "top_category"]], on="wallet")
agg = x.groupby("cls").agg(n_wallets=("wallet", "size"), med_n_markets=("n_markets", "median"), med_active_days=("active_days", "median"),
                           med_age_days=("age_days_at_last_bet", "median"), med_taker_share=("taker_share_stake", "median"),
                           med_longshot_share=("longshot_share_bets", "median"), med_entry_p=("med_p", "median"), share_mm=("mm", "mean"),
                           stake=("stake", "sum"), pnl=("pnl", "sum"), med_pnl=("pnl", "median"),
                           top_categories=("top_category", lambda v: ", ".join(f"{k} {n}" for k, n in v.value_counts().head(4).items())))
agg.to_csv(TAB / "class_profiles.csv")
pd.set_option("display.width", 250); print(agg.T.to_string())
