"""Stage 1, step 5d: decomposition of the wallet findings (decision #56): role (taker / maker) and sports in-play.

Main family re-tested (H0 = max, ACAT, DBH / BH / Bonferroni) on bet subsets:
  all            = step 5 real run (reference, recomputed here with the same code)
  taker_first    = entry side first bought as taker
  taker_share05  = taker share of the entry side's shares >= 0.5
  pregame        = sports bets placed at / after game start removed
  taker_pregame  = taker_first and pregame
Per-wallet role / in-play mix of all main bets -> classification of the step-5 findings into
(a) liquidity / spread, (b) speed, (c) private-information candidates, (m) mixed.
Outputs: reports/tables/decomp_{counts,by_category,classes,cshort_timing}.csv, reports/tables/class_c_review.csv (hashed),
data/interim/stage1/step05/decomp/
"""
from __future__ import annotations
import sys, time, hashlib
import numpy as np, pandas as pd
sys.argv = sys.argv[:1] + ["none"]
import step_05_tests as S
from step_05_tests import db, log, OUT, PROC, TAB, EPS, NB, QL, GRID, MT

D = OUT / "step05" / "decomp"; D.mkdir(exist_ok=True)
VARS = ("all", "taker_first", "taker_share05", "pregame", "taker_pregame")
H = "max"
gs = pd.read_parquet(OUT.parent / "gamma_game_start.parquet")
gs["start"] = gs.game_start.fillna(gs.event_start)
db.register("gs", gs[["condition_id", "start"]])
db.execute(f"""create or replace temp table mstart as select u.market_id, g.start game_start from '{PROC}/markets_universe.parquet' u
  join gs g using(condition_id) where u.category = 'sports' and g.start is not null""")


def load(b: int) -> pd.DataFrame:
    d = db.sql(f"""select p.wallet, hash(p.wallet) wid, p.market_id, p.event_id, coalesce(p.crypto_short, false) cshort,
        coalesce(p.neg_risk, 0)::int8 nr, u.yes_no, p.category, p.market_type, p.entry_token::int8 tok,
        least(greatest(p.entry_p, {EPS}), {1 - EPS}) p_raw, least(greatest(p.p_cal_entry, {EPS}), {1 - EPS}) p_cal,
        p.entry_y::int8 y, p.entry_usdc stake, coalesce(p.is_mm_like, false) mm, p.is_longshot_entry ls, p.entry_first_ts,
        coalesce(case when p.entry_token = 1 then r.first1_taker else r.first2_taker end, false) taker_first,
        coalesce(case when p.entry_token = 1 then r.tk1_sh else r.tk2_sh end / nullif(p.entry_shares, 0), 0) taker_share,
        (p.category = 'sports' and ms.game_start is null) start_unknown,
        coalesce(p.entry_first_ts::timestamptz >= ms.game_start, false) inplay
      from '{PROC}/positions_A/{b}.parquet' p join (select market_id, yes_no from '{PROC}/markets_universe.parquet') u using(market_id)
      left join (select * from '{OUT}/wm_roles_A.parquet' where hash(wallet) % {NB} = {b}) r using(wallet, market_id)
      left join mstart ms using(market_id)
      where not coalesce(p.crypto_short, false)
      order by wid, p.event_id, p.market_id""").df()
    d["fam"] = "main"
    return d


def subset(d, v):
    if v == "all": return d
    if v == "taker_first": return d[d.taker_first.values]
    if v == "taker_share05": return d[d.taker_share.values >= 0.5]
    if v == "pregame": return d[~d.inplay.values]
    if v == "taker_pregame": return d[d.taker_first.values & ~d.inplay.values]


for b in range(NB):
    if (D / f"mix_{b}.parquet").exists(): continue
    t = time.time(); d = load(b)
    for v in VARS:
        e = S.eligible(subset(d, v).reset_index(drop=True))
        wt, grids = S.wallet_tests(e, e.y.values, v, hs=(H,), with_ind=False)
        wt["wallet"] = e.wallet.values[S.structure(e)[2]]
        np.save(D / f"fgrid_{v}_{b}.npy", grids[H]); wt.to_parquet(D / f"w_{v}_{b}.parquet", index=False)
    # per-wallet mix over all main bets (stake-weighted)
    st = d.stake.values
    mix = pd.DataFrame({"wallet": d.wallet, "stake": st, "maker_stake": st * (~d.taker_first.values), "inplay_stake": st * d.inplay.values,
                        "unk_stake": st * d.start_unknown.values, "sports_stake": st * (d.category.values == "sports"),
                        "n": 1, "n_taker": d.taker_first.values.astype(int), "n_inplay": d.inplay.values.astype(int)}).groupby("wallet").sum()
    mix.reset_index().to_parquet(D / f"mix_{b}.parquet", index=False)
    log.info("decomp part %d: %d main bets, taker_first %.3f, inplay %.3f, %.0fs", b, len(d), d.taker_first.mean(), d.inplay.mean(), time.time() - t)


def run(v):
    Ws, Fs, off = [], [], 0
    for b in range(NB):
        w = pd.read_parquet(D / f"w_{v}_{b}.parquet"); F = np.load(D / f"fgrid_{v}_{b}.npy")
        w[f"frow_{H}"] = np.where(w[f"frow_{H}"] >= 0, w[f"frow_{H}"] + off, -1); off += F.shape[0]; Ws.append(w); Fs.append(F)
    return pd.concat(Ws, ignore_index=True), np.concatenate(Fs)


hsh = lambda a: hashlib.sha256(a.encode()).hexdigest()[:10]
bets_cat = db.sql(f"""select wallet, category, sum(entry_usdc) s from read_parquet('{PROC}/positions_A/*.parquet')
  where not coalesce(crypto_short, false) group by all""").df()
topcat = bets_cat.sort_values("s", ascending=False).drop_duplicates("wallet").set_index("wallet").category
rows, flags = [], {}
for v in VARS:
    W, F = run(v)
    for mmv in ("all", "ex_mm"):
        x = W[(mmv == "all") | ~W.mm.values].reset_index(drop=True)
        for q in (0.05, 0.10):
            pr = S.procedures_wallets(x, F, H, q, tests=("acat",))
            for proc in ("BH", "DBH"):
                rows.append({"variant": v, "mm": mmv, "q": q, "procedure": proc, "n_tests": len(x), "discoveries": int(pr[("acat", proc)].sum())})
                if mmv == "all" and q == 0.05 and proc == "DBH":
                    flags[v] = set(x.wallet[pr[("acat", "DBH")]])
        pa = x[f"p_acat_{H}"].values
        rows.append({"variant": v, "mm": mmv, "q": 0.05, "procedure": "Bonferroni", "n_tests": len(x), "discoveries": int((pa <= 0.05 / len(pa)).sum())})
cnt = pd.DataFrame(rows); cnt.to_csv(TAB / "decomp_counts.csv", index=False)
log.info("decomposition counts:\n%s", cnt.pivot_table(index=["variant", "mm"], columns=["procedure", "q"], values="discoveries").to_string())

# findings of the step-5 primary (main, max, DBH 5%) and their classes
FA = pd.read_parquet(OUT / "step05" / "real_findings_with_addresses.parquet")
f0 = FA[(FA.fam == "main") & FA[f"f_{H}_DBH_0.05"]][["wallet", "mm", "n_bets", "stake", f"p_acat_{H}", f"p_ev_s_{H}", f"p_ev_n_{H}"]].copy()
mix = pd.concat([pd.read_parquet(D / f"mix_{b}.parquet") for b in range(NB)]).set_index("wallet")
f0 = f0.join(mix[["maker_stake", "inplay_stake", "unk_stake", "sports_stake", "stake"]].rename(columns={"stake": "stake_main"}), on="wallet")
f0["maker_share"] = f0.maker_stake / f0.stake_main; f0["inplay_share"] = f0.inplay_stake / f0.stake_main
for v in VARS[1:]: f0[f"in_{v}"] = f0.wallet.isin(flags[v])
f0["top_category"] = f0.wallet.map(topcat)
cls = np.where(~f0.in_taker_first & (f0.maker_share >= 0.5), "a_liquidity_spread",
      np.where((f0.inplay_share >= 0.5) | ~f0.in_pregame, "b_speed",
      np.where(f0.in_taker_pregame, "c_private_info_candidate", "m_mixed")))
f0["cls"] = cls
f0["addr_hash"] = f0.wallet.map(hsh)
f0.drop(columns="wallet").to_csv(TAB / "decomp_classes.csv", index=False)
log.info("classes:\n%s", pd.crosstab(f0.top_category, f0.cls, margins=True).to_string())
# all-roles vs subsets by category (findings of each variant at DBH 5%)
bc = []
for v in VARS:
    s = pd.Series(sorted(flags[v])); bc.append(s.map(topcat).value_counts().rename(v))
pd.concat(bc, axis=1).fillna(0).astype(int).to_csv(TAB / "decomp_by_category.csv")
log.info("by category:\n%s", pd.concat(bc, axis=1).fillna(0).astype(int).to_string())
