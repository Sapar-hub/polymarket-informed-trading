"""Stage 1, step 5d(d): manual-review table of class (c) findings (decision #56): wallet summary + its top-3 bets by excess.
Output: reports/tables/class_c_review.csv (hashed addresses)."""
from __future__ import annotations
import hashlib
import numpy as np, pandas as pd
from common import ROOT, cfg, con

c = cfg(); db = con(c)
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]
cls = pd.read_csv(TAB / "decomp_classes.csv")
FA = pd.read_parquet(OUT / "step05" / "real_findings_with_addresses.parquet")
FA["addr_hash"] = FA.wallet.map(lambda a: hashlib.sha256(a.encode()).hexdigest()[:10])
cc = cls[cls.cls == "c_private_info_candidate"].merge(FA[["addr_hash", "wallet"]].drop_duplicates(), on="addr_hash")
db.register("cw", cc[["wallet"]])
b = db.sql(f"""select p.wallet, u.question, p.category, p.entry_p, p.p_cal_entry, p.entry_usdc stake, p.entry_y y,
    (epoch(u.close_ts) - epoch(p.entry_first_ts::timestamptz)) / 3600 h_to_close, p.entry_first_ts
  from read_parquet('{PROC}/positions_A/*.parquet') p join '{PROC}/markets_universe.parquet' u using(market_id)
  where p.wallet in (select wallet from cw) and not coalesce(p.crypto_short, false)""").df()
b["p_max"] = np.maximum(b.entry_p, b.p_cal_entry); b["excess"] = b.stake * (b.y - b.p_max)
summ = b.groupby("wallet").agg(n_bets=("y", "size"), stake=("stake", "sum"), wins=("y", "sum"), exp_wins=("p_max", "sum"),
                               excess=("excess", "sum"), med_p=("entry_p", "median"), med_h_to_close=("h_to_close", "median"),
                               first=("entry_first_ts", "min"), last=("entry_first_ts", "max"))
top = b.sort_values("excess", ascending=False).groupby("wallet").head(3)
top = top.merge(summ.add_prefix("w_"), left_on="wallet", right_index=True).merge(
    cc[["wallet", "addr_hash", "top_category", "p_acat_max", "maker_share", "inplay_share"]], on="wallet")
top.drop(columns="wallet").sort_values(["w_excess", "excess"], ascending=False).to_csv(TAB / "class_c_review.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
print(top[["addr_hash", "top_category", "w_n_bets", "w_stake", "w_wins", "w_exp_wins", "w_excess", "w_med_p", "w_med_h_to_close", "p_acat_max"]]
      .drop_duplicates("addr_hash").sort_values("w_excess", ascending=False).to_string(index=False))
print(top[["addr_hash", "question", "category", "entry_p", "stake", "y", "h_to_close", "excess"]].to_string(index=False))
