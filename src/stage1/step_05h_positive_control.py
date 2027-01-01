"""Stage 1, step 5.7: positive control on known cases (decision #60): iran_strike_2026_02_28, maduro_2026_01_03.

Anchor t0: t_first_public_utc from data/raw/events.csv (decision #61), else a market proxy = first 10-minute bucket where the YES VWAP of the
event's markets is >= 0.9 and never falls below 0.8 afterwards (an UPPER bound of the public moment).
Bets: entry bets on YES (entry token = index 0) of the event's markets (military_geopolitics, resolved YES, matching keywords,
close within 7 days after t0) with first entry in [t0 - 72 h, t0). For every bet: why it is or is not a profile-G unit.
Outputs: reports/tables/pc_{case}_bets.csv, pc_{case}_top20.csv, pc_{case}_wallets.csv (hashed), pc_summary.csv
"""
from __future__ import annotations
import hashlib
import numpy as np, pandas as pd
from common import ROOT, cfg, con, logger

c = cfg(); db = con(c); log = logger("stage1_step05h")
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]; PP = c["positions"]
import os  # decision #63: UNIV=v3 -> universe v3, outputs pc_*_u3
U3 = os.environ.get("UNIV", "v2") == "v3"; SUF = "_u3" if U3 else ""
POS = f"['{PROC}/positions_A/*.parquet', '{PROC}/positions_A_v3add/*.parquet']" if U3 else f"'{PROC}/positions_A/*.parquet'"
MKU = f"{PROC}/markets_universe_v3.parquet" if U3 else f"{PROC}/markets_universe.parquet"
ROLES = (f"(select * from '{OUT}/wm_roles_A.parquet' union all select * from '{OUT}/wm_roles_A_v3add.parquet')" if U3
         else f"'{OUT}/wm_roles_A.parquet'")
hsh = lambda a: hashlib.sha256(a.encode()).hexdigest()[:10]
CASES = {
    "iran_strike_2026_02_28": {"kw": "(question ilike '%iran%' or question ilike '%khamenei%')", "lo": "2026-02-25", "hi": "2026-03-03",
                               "proxy": "2026-02-28 06:20:00+00"},
    "maduro_2026_01_03": {"kw": "(question ilike '%maduro%' or question ilike '%venezuela%')", "lo": "2025-12-31", "hi": "2026-01-06",
                          "proxy": "2026-01-03 06:20:00+00"},
}
if U3:
    CASES["zachxbt_2026_02_26"] = {"kw": "(question ilike '%axiom%' or question ilike '%zachxbt%' or event_title ilike '%zachxbt%')",
                                   "proxy": "2026-02-26 13:40:00+00", "cat": "crypto"}
WIN_H = 72
EV = pd.read_csv(ROOT / "data/raw/events.csv").set_index("event_id")
summ = []
for case, s in CASES.items():
    tf = EV.loc[case, "t_first_public_utc"]  # decision #61: source time when filled, else the market proxy
    t0 = pd.Timestamp(tf) if isinstance(tf, str) and tf else pd.Timestamp(s["proxy"]); t0_src = "events.csv" if isinstance(tf, str) and tf else "market_proxy"
    mk = db.sql(f"""select market_id, event_id, question, market_type, close_ts from '{MKU}'
        where in_universe and category = '{s.get("cat", "military_geopolitics")}' and y1 = 1 and {s['kw']}
          and close_ts >= '{t0}'::timestamptz and close_ts < '{t0}'::timestamptz + interval 7 day""").df()
    db.register("mk", mk)
    # first profile-G unit per event (any time, any side): needed for the "not first in event" reason
    ev = db.sql(f"""select p.event_id, min(p.entry_first_ts::timestamptz) first_g_ts
        from read_parquet({POS}) p left join {ROLES} r using(wallet, market_id)
        where p.event_id in (select event_id from mk) and p.wallet_age_days < {PP['fresh_age_days']} and p.n_prior_markets <= {PP['fresh_max_markets']}
          and p.entry_p <= {PP['longshot_p']} and p.entry_usdc >= 1000 and p.market_type = 'deadline_resolved'
          and coalesce(case when p.entry_token = 1 then r.first1_taker else r.first2_taker end, false)
        group by 1""").df()
    b = db.sql(f"""select p.wallet, p.market_id, p.event_id, mk.question, mk.market_type, p.entry_p, p.p_cal_entry, p.entry_usdc stake,
        p.entry_shares, p.entry_y y, p.pnl_total, p.wallet_age_days, p.n_prior_markets, p.entry_first_ts::timestamptz ts,
        coalesce(case when p.entry_token = 1 then r.first1_taker else r.first2_taker end, false) taker_first
      from read_parquet({POS}) p join mk using(market_id)
      left join {ROLES} r using(wallet, market_id)
      where p.entry_token = 1 and p.entry_first_ts::timestamptz >= '{t0}'::timestamptz - interval {WIN_H} hour
        and p.entry_first_ts::timestamptz < '{t0}'::timestamptz""").df()
    b = b.merge(ev, on="event_id", how="left")
    b["h_before_t0"] = (t0 - b.ts).dt.total_seconds() / 3600
    b["pnl_entry"] = b.entry_shares * b.y - b.stake
    b["fresh_age"] = b.wallet_age_days < PP["fresh_age_days"]; b["fresh_markets"] = b.n_prior_markets <= PP["fresh_max_markets"]
    b["p_ok"] = b.entry_p <= PP["longshot_p"]; b["stake_ok"] = b.stake >= 1000; b["deadline"] = b.market_type == "deadline_resolved"
    b["in_profile"] = b.fresh_age & b.fresh_markets & b.p_ok & b.stake_ok & b.taker_first & b.deadline
    b["first_in_event"] = b.in_profile & (b.ts <= b.first_g_ts)
    reasons = []
    for r in b.itertuples():
        x = [n for n, ok in (("age>=7d", r.fresh_age), ("prior_markets>3", r.fresh_markets), ("p>0.35", r.p_ok), ("stake<1000", r.stake_ok),
                             ("maker_first", r.taker_first), ("fixed_date_market", r.deadline)) if not ok]
        if not x and not r.first_in_event: x = [f"not_first_in_event(first G unit {r.first_g_ts:%Y-%m-%d})"]
        reasons.append(";".join(x) if x else "G_unit")
    b["g_status"] = reasons
    b["addr_hash"] = b.wallet.map(hsh)
    pub = b.drop(columns="wallet").sort_values("pnl_entry", ascending=False)
    pub.to_csv(TAB / f"pc_{case}_bets{SUF}.csv", index=False)
    pub.head(20).to_csv(TAB / f"pc_{case}_top20{SUF}.csv", index=False)
    w = b.groupby("addr_hash").agg(n_bets=("y", "size"), stake=("stake", "sum"), pnl_entry=("pnl_entry", "sum"),
                                   age_days=("wallet_age_days", "min"), prior_markets=("n_prior_markets", "min"),
                                   min_p=("entry_p", "min"), max_h_before=("h_before_t0", "max"), min_h_before=("h_before_t0", "min"),
                                   taker=("taker_first", "mean"), status=("g_status", lambda v: " | ".join(sorted(set(v))))).sort_values("pnl_entry", ascending=False)
    w.to_csv(TAB / f"pc_{case}_wallets{SUF}.csv")
    new = w[w.age_days < 7]
    summ.append({"case": case, "t0_utc": str(t0), "t0_source": t0_src, "proxy_utc": s["proxy"], "n_markets": len(mk), "n_events": mk.event_id.nunique(), "yes_bets_72h": len(b),
                 "wallets": b.wallet.nunique(), "stake": b.stake.sum(), "pnl_entry": b.pnl_entry.sum(),
                 "new_wallets(age<7d)": len(new), "new_wallets_pnl": new.pnl_entry.sum(),
                 "new_wallets_pnl_ge_10k": int((new.pnl_entry >= 1e4).sum()), "pnl_of_those": new.loc[new.pnl_entry >= 1e4, "pnl_entry"].sum(),
                 "in_profile_bets": int(b.in_profile.sum()), "G_units": int(b.first_in_event.sum())})
    log.info("%s: markets\n%s", case, mk[["market_id", "event_id", "question", "market_type"]].to_string())
    log.info("%s: status counts\n%s", case, b.g_status.str.split(";").explode().value_counts().to_string())
    log.info("%s top wallets\n%s", case, w.head(20).to_string())
pd.DataFrame(summ).to_csv(TAB / f"pc_summary{SUF}.csv", index=False)
log.info("summary\n%s", pd.DataFrame(summ).T.to_string())
