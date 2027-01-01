"""Stage 1, step 5c: descriptive tables of the real-run findings (no interpretation; that is step 5.5 / 6).

Inputs: data/interim/stage1/step05/real_findings_with_addresses.parquet, positions_A (entry bets), reports/tables/wallet_tests.csv.
Outputs: reports/tables/{findings_counts,findings_by_category,findings_signal_source,findings_raw_vs_cal}.csv
"""
from __future__ import annotations
import numpy as np, pandas as pd
from common import ROOT, cfg, con, logger

c = cfg(); db = con(c); log = logger("stage1_step05c")
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]
F = pd.read_parquet(OUT / "step05" / "real_findings_with_addresses.parquet")
T = pd.read_csv(TAB / "wallet_tests.csv")

# 1) counts: family x MM x H0 x procedure x q (primary ACAT and pairs)
cnt = T[T.test.isin(["acat", "pair"]) & T.procedure.isin(["BH", "TaroneBH", "DBH", "Bonferroni"])].pivot_table(
    index=["family", "mm", "h0", "procedure"], columns="q", values="discoveries", aggfunc="first")
ntest = T[(T.test.isin(["acat", "pair"])) & (T.procedure == "BH") & (T.q == 0.05)].set_index(["family", "mm", "h0"])[["n_tests", "n_testable_tarone"]]
cnt = cnt.reset_index().merge(ntest.reset_index(), on=["family", "mm", "h0"], how="left")
cnt.to_csv(TAB / "findings_counts.csv", index=False)

# entry-bet PnL and categories of the flagged wallets (their bets in the family where they were flagged)
db.register("fw", F[["wallet", "fam"]].drop_duplicates())
bets = db.sql(f"""select p.wallet, case when coalesce(p.crypto_short, false) then 'cshort' else 'main' end fam, p.category, p.market_type,
    p.entry_usdc stake, p.entry_shares * p.entry_y - p.entry_usdc pnl, p.entry_p, p.p_cal_entry, p.entry_y
  from read_parquet('{PROC}/positions_A/*.parquet') p join fw on fw.wallet = p.wallet
    and fw.fam = case when coalesce(p.crypto_short, false) then 'cshort' else 'main' end""").df()
agg = bets.groupby(["wallet", "fam"]).agg(stake_total=("stake", "sum"), pnl_entry=("pnl", "sum"), n_bets=("stake", "size")).reset_index()
topcat = (bets.groupby(["wallet", "fam", "category"]).stake.sum().reset_index().sort_values("stake", ascending=False)
          .drop_duplicates(["wallet", "fam"]).rename(columns={"category": "top_category", "stake": "top_cat_stake"}))
F2 = F.merge(agg, on=["wallet", "fam"], how="left", suffixes=("", "_pos")).merge(topcat, on=["wallet", "fam"], how="left")
F2["top_cat_share"] = F2.top_cat_stake / F2.stake_total

def sel(h, proc, q): return F2[f"f_{h}_{proc}_{q}"]
rows = []; srcs = []; cats = []
for fam in ("main", "cshort"):
    for h in ("cal", "raw", "max"):
        for proc in ("BH", "TaroneBH", "DBH"):
            for q in (0.01, 0.05, 0.1):
                x = F2[(F2.fam == fam) & sel(h, proc, q)]
                if not len(x): continue
                st, ct = x[f"f_{h}_stake_BH_{q}"], x[f"f_{h}_count_BH_{q}"]
                rows.append({"family": fam, "h0": h, "procedure": proc, "q": q, "n_wallets": len(x), "share_mm": x.mm.mean(),
                             "signal_stake_only": int((st & ~ct).sum()), "signal_count_only": int((ct & ~st).sum()),
                             "signal_both": int((st & ct).sum()), "signal_neither_alone": int((~st & ~ct).sum()),
                             "n_bets_median": x.n_bets.median(), "stake_total_usd": x.stake_total.sum(), "pnl_entry_total_usd": x.pnl_entry.sum(),
                             "pnl_entry_median_usd": x.pnl_entry.median(), "pnl_entry_total_ex_mm_usd": x.loc[~x.mm, "pnl_entry"].sum(),
                             "n_ex_mm": int((~x.mm).sum())})
                if proc == "DBH" and q == 0.05:
                    cats.append(x.groupby("top_category").agg(n_wallets=("wid", "size"), pnl_entry=("pnl_entry", "sum"), stake=("stake_total", "sum"))
                                .reset_index().assign(family=fam, h0=h))
pd.DataFrame(rows).to_csv(TAB / "findings_signal_source.csv", index=False)
pd.concat(cats).to_csv(TAB / "findings_by_category.csv", index=False)

# 3) raw-vs-cal: flagged under raw p but not under p_cal (and vice versa), DBH q = 0.05 and BH q = 0.05
rv = []
for proc in ("BH", "DBH"):
    for fam in ("main", "cshort"):
        x = F2[F2.fam == fam]
        r, cl = sel("raw", proc, 0.05)[F2.fam == fam], sel("cal", proc, 0.05)[F2.fam == fam]
        for lab, m in (("raw_not_cal", r & ~cl), ("cal_not_raw", cl & ~r), ("both", r & cl)):
            g = x[m.values]
            for cat, gg in g.groupby("top_category"):
                rv.append({"procedure": proc, "family": fam, "set": lab, "top_category": cat, "n_wallets": len(gg),
                           "share_mm": gg.mm.mean(), "pnl_entry_total_usd": gg.pnl_entry.sum()})
pd.DataFrame(rv).to_csv(TAB / "findings_raw_vs_cal.csv", index=False)
log.info("done: %d flagged wallet-family rows", len(F2))
