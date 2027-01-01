"""Stage 1, step 5b: variant-B (exact-duplicate rows dropped) re-check of the wallet findings (decision #42).

For the wallets flagged at FDR 10% in the real run (any procedure, primary ACAT, H0 p_cal or raw), entry bets are rebuilt
from the raw trades with duplicates removed (same canonical-leg logic as step 2a, same entry-bet rule as step 3,
same calibrator as step 4) and the wallet tests are recomputed. Output: reports/tables/findings_dedup_check.csv
"""
from __future__ import annotations
import sys, hashlib
import numpy as np, pandas as pd
from common import ROOT, cfg, con, trades_sql, logger

sys.argv = sys.argv[:1] + ["none"]
import step_05_tests as S

c = cfg(); db = con(c); log = logger("stage1_step05b"); T = trades_sql(c)
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]
EPS = c["tests"]["p_clip"]; PP = c["positions"]; HZ = c["calibration"]["horizons_hours"]

F = pd.read_parquet(OUT / "step05" / "real_findings_with_addresses.parquet")
wl = pd.DataFrame({"wallet": F.wallet.unique()}); db.register("wl", wl)
log.info("re-checking %d wallets on deduplicated trades", len(wl))
db.execute(f"""create temp table tokmap as select s.id market_id, s.token1 from '{ROOT / c['paths']['sii_markets']}' s
  semi join '{ROOT / c['paths']['vg_markets']}' v on v.market_id::varchar = s.id""")
# per-day cache of deduplicated wallet x market aggregates; each cache dir covers a wallet set (manifest wallets.parquet),
# only wallets not covered yet are scanned (findings change when the calibrator changes)
croot = OUT / "step05" / "dedup_cache"; croot.mkdir(exist_ok=True)
covered = set()
for cd in sorted(croot.iterdir()):
    if (cd / "wallets.parquet").exists() and (cd / "DONE").exists():
        covered |= set(pd.read_parquet(cd / "wallets.parquet").wallet)
need = wl[~wl.wallet.isin(covered)]
if len(need):
    pdir = croot / str(len(list(croot.iterdir()))); pdir.mkdir(exist_ok=True)
    need.to_parquet(pdir / "wallets.parquet", index=False)
    db.register("wl_need", need)
    log.info("scanning trades for %d uncovered wallets -> %s", len(need), pdir)
    for y, mo, dd in db.sql(f"select distinct year, month, day from {T} order by all").fetchall():
        pf = pdir / f"{y}-{mo}-{dd}.parquet"
        if pf.exists():
            continue
        src = f"""(select distinct trade_id, timestamp, market_id, prediction_id, price, quantity, maker_address, taker_address, taker_bought
                  from {T} where year={y} and month='{mo}' and day='{dd}' and (maker_address in (select wallet from wl_need) or taker_address in (select wallet from wl_need)))"""
        db.execute(f"""copy (
          with r as (select t.*, (t.prediction_id = m.token1) t1 from {src} t join tokmap m using(market_id)),
          l as (select taker_address wallet, market_id, timestamp ts, quantity q, (t1 = taker_bought) c1, case when taker_bought then price else 1-price end cp from r
                union all
                select maker_address, market_id, timestamp, quantity, (t1 = (not taker_bought)), case when not taker_bought then price else 1-price end from r)
          select wallet, market_id, sum(case when c1 then q else 0 end) b1_sh, sum(case when c1 then q*cp else 0 end) b1_usdc,
            sum(case when not c1 then q else 0 end) b2_sh, sum(case when not c1 then q*cp else 0 end) b2_usdc,
            min(ts) first_ts, min(case when c1 then ts end) first_b1_ts, min(case when not c1 then ts end) first_b2_ts
          from l where wallet in (select wallet from wl_need) group by all) to '{pf}' (format parquet)""")
        if dd in ("1", "01"): log.info("month %s-%s", y, mo)
    (pdir / "DONE").touch()
db.execute(f"""create or replace view wm0 as select wallet::varchar wallet, market_id::varchar market_id, b1_sh::double b1_sh, b1_usdc::double b1_usdc,
    b2_sh::double b2_sh, b2_usdc::double b2_usdc, first_ts::timestamp first_ts, first_b1_ts::timestamp first_b1_ts, first_b2_ts::timestamp first_b2_ts
  from read_parquet('{croot}/*/*-*-*.parquet', union_by_name = true) where wallet in (select wallet from wl)""")  # empty days: NULL-typed columns
db.register("wf", F[["wallet", "fam"]].drop_duplicates())
pt = pd.read_csv(TAB / "calibrator_params.csv"); db.register("pt", pt)
hz_case = "case " + " ".join(f"when h < {e} then {i}" for i, e in enumerate(HZ)) + f" else {len(HZ)} end"
bpath = OUT / "step05" / "dedup_entry_bets.parquet"
db.execute(f"""copy (
  with w as (select wallet, market_id, sum(b1_sh) b1_sh, sum(b1_usdc) b1_usdc, sum(b2_sh) b2_sh, sum(b2_usdc) b2_usdc, min(first_ts) first_ts,
               min(first_b1_ts) first_b1_ts, min(first_b2_ts) first_b2_ts from wm0 group by all),
  e as (select w.*, case when first_b2_ts is null then 1 when first_b1_ts is null then 2 when first_b1_ts < first_b2_ts then 1
                         when first_b2_ts < first_b1_ts then 2 when b1_sh >= b2_sh then 1 else 2 end tok from w),
  b as (select e.wallet, hash(e.wallet) wid, e.market_id, u.event_id, coalesce(u.crypto_short, false) cshort, coalesce(u.neg_risk, 0)::int8 nr,
          u.yes_no, u.category, u.market_type, e.tok::int8 tok,
          case when e.tok = 1 then b1_usdc / nullif(b1_sh, 0) else b2_usdc / nullif(b2_sh, 0) end p0,
          case when e.tok = 1 then b1_usdc else b2_usdc end stake, case when e.tok = 1 then u.y1 else 1 - u.y1 end y,
          strftime(e.first_ts::timestamptz, '%Y-%m') ym, (epoch(u.close_ts) - epoch(e.first_ts::timestamptz)) / 3600 h
        from e join '{PROC}/markets_universe.parquet' u using(market_id)),
  j as (select b.*, {hz_case} hz, coalesce(c3.a, c2.a, c1.a) a, coalesce(c3.b, c2.b, c1.b) bb from b
          left join pt c3 on c3.month = b.ym and c3.category = b.category and c3.hz = ({hz_case})
          left join pt c2 on c2.month = b.ym and c2.category = b.category and c2.hz = -1
          left join pt c1 on c1.month = b.ym and c1.category = '__global__')
  select j.*, least(greatest(p0, {EPS}), {1 - EPS}) p_raw,
    least(greatest(case when a is null then p0 else
      (case when tok = 1 then 1/(1+exp(-(a + bb*ln(least(greatest(p0,1e-3),1-1e-3)/(1-least(greatest(p0,1e-3),1-1e-3))))))
            else 1 - 1/(1+exp(-(a + bb*ln((1-least(greatest(p0,1e-3),1-1e-3))/least(greatest(p0,1e-3),1-1e-3))))) end) end, {EPS}), {1 - EPS}) p_cal,
    coalesce(wa.is_mm_like, false) mm, (stake >= {PP['longshot_usdc']} and p0 <= {PP['longshot_p']}) ls
  from j left join (select wallet, is_mm_like from '{OUT}/wallets_A.parquet') wa using(wallet)
  where stake > 0 and exists (select 1 from wf where wf.wallet = j.wallet and wf.fam = case when j.cshort then 'cshort' else 'main' end)
  ) to '{bpath}' (format parquet)""")
# tests in chunks of <= 4M bets (crypto_short bots have 1e4-1e5 bets each)
nb = db.sql(f"select wallet, count(*) n from '{bpath}' group by 1 order by 1").df()
chunk_id = (nb.n.cumsum() // 4_000_000).values; out = []
HS = S.HS_REAL
for k in np.unique(chunk_id):
    db.register("wchunk", nb[chunk_id == k][["wallet"]])
    d = db.sql(f"select * from '{bpath}' where wallet in (select wallet from wchunk) order by cshort, wid, event_id, market_id").df()
    d["fam"] = np.where(d.cshort, "cshort", "main"); d["y"] = d.y.astype(np.int8)
    e = S.eligible(d)
    if not len(e): continue
    r, _ = S.wallet_tests(e, e.y.values, "dedup_B", hs=HS, with_ind=False)
    r["wallet"] = e.wallet.values[S.structure(e)[2]]
    out.append(r[["wallet", "fam", "n_bets", "stake"] + [f"p_acat_{h}" for h in HS] + ["p_ev_s_cal", "p_ev_n_cal"]])
    log.info("chunk %d: %d wallets, %d bets", k, len(r), len(e))
res = pd.concat(out, ignore_index=True)
A = F[["wallet", "fam", "n_bets", "stake"] + [f"p_acat_{h}" for h in HS] + ["p_ev_s_cal", "p_ev_n_cal"]]
cmp_ = A.merge(res, on=["wallet", "fam"],
               how="left", suffixes=("_A", "_B"))
# cut-offs of the A run: largest p among A discoveries per family / procedure at q = 0.10 (H0 p_cal)
for fam in ("main", "cshort"):
    for h in HS:
        for proc in ("BH", "TaroneBH", "DBH"):
            col = f"f_{h}_{proc}_0.1"
            cut = F.loc[(F.fam == fam) & F[col], f"p_acat_{h}"].max() if col in F else np.nan
            m = cmp_.fam == fam
            cmp_.loc[m, f"flag_A_{h}_{proc}"] = F.set_index(["wallet", "fam"])[col].reindex(list(zip(cmp_.wallet[m], cmp_.fam[m]))).values if col in F else np.nan
            cmp_.loc[m, f"still_below_cut_{h}_{proc}"] = cmp_.loc[m, f"p_acat_{h}_B"] <= cut
cmp_["log10_ratio_B_A"] = np.log10(cmp_.p_acat_cal_B / cmp_.p_acat_cal_A)
cmp_["addr_hash"] = cmp_.wallet.map(lambda a: hashlib.sha256(a.encode()).hexdigest()[:10])
cmp_.drop(columns="wallet").to_csv(TAB / "findings_dedup_check.csv", index=False)
for h in HS:
    fl = cmp_[f"flag_A_{h}_DBH"] == True
    log.info("dedup check %s: flagged by DBH q=0.10 in A: %d; still below the A cut-off in B: %.3f; median log10(pB/pA) %.3f",
             h, fl.sum(), cmp_.loc[fl, f"still_below_cut_{h}_DBH"].mean(),
             np.log10(cmp_.loc[fl, f"p_acat_{h}_B"] / cmp_.loc[fl, f"p_acat_{h}_A"]).median())
