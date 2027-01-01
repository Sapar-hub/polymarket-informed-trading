"""Stage 1, step 5d(c): crypto_short findings = latency arbitrage? Entry time before the scheduled end, entry price, role.

Findings = crypto_short wallets flagged by the primary (H0 max, ACAT, DBH 5%); rest = other crypto_short wallets with >= 3 bets.
Output: reports/tables/decomp_cshort_timing.csv
"""
from __future__ import annotations
import numpy as np, pandas as pd
from common import ROOT, cfg, con, logger

c = cfg(); db = con(c); log = logger("stage1_step05f")
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]
F = pd.read_parquet(OUT / "step05" / "real_findings_with_addresses.parquet")
fw = pd.DataFrame({"wallet": F.loc[(F.fam == "cshort") & F["f_max_DBH_0.05"], "wallet"].unique()}); db.register("fw", fw)
q = f"""with b as (select p.wallet, p.entry_usdc stake, p.entry_p p, p.entry_y y,
      (epoch(coalesce(u.planned_end_sii, u.close_ts)) - epoch(p.entry_first_ts::timestamptz)) / 60 min_to_end,
      coalesce(case when p.entry_token = 1 then r.first1_taker else r.first2_taker end, false) taker,
      exists (select 1 from fw where fw.wallet = p.wallet) finding
    from read_parquet('{PROC}/positions_A/*.parquet') p join '{PROC}/markets_universe.parquet' u using(market_id)
    left join '{OUT}/wm_roles_A.parquet' r using(wallet, market_id)
    where coalesce(p.crypto_short, false)),
  e as (select * from b where wallet in (select wallet from b group by 1 having count(*) >= 3))
  select finding, count(*) n_bets, count(distinct wallet) n_wallets, sum(stake) stake,
    quantile_cont(min_to_end, [0.1, 0.25, 0.5, 0.75, 0.9]) q_min_to_end,
    sum(stake * (min_to_end <= 1)::int) / sum(stake) stake_share_last1m, sum(stake * (min_to_end <= 2)::int) / sum(stake) stake_share_last2m,
    sum(stake * (min_to_end <= 5)::int) / sum(stake) stake_share_last5m, sum(stake * (min_to_end < 0)::int) / sum(stake) stake_share_after_end,
    avg(p) mean_p, sum(stake * p) / sum(stake) stake_w_p, sum(stake * (p >= 0.9)::int) / sum(stake) stake_share_p_ge_09,
    sum(stake * taker::int) / sum(stake) taker_stake_share, avg(y) win_rate, sum(stake * (y - p)) / sum(stake) excess_per_usdc
  from e group by 1 order by 1"""
r = db.sql(q).df()
r["q_min_to_end"] = r.q_min_to_end.map(lambda v: "/".join(f"{x:.1f}" for x in v))
r.to_csv(TAB / "decomp_cshort_timing.csv", index=False)
log.info("crypto_short timing:\n%s", r.T.to_string())
