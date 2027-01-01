"""Stage 2, step 8 (decision #77): upper bound on the leak share, post hoc check of hits >= $1000, two large hits, who bought YES in the 21 events with a price rise.
Outputs: reports/tables/stage2_{upper_bound,posthoc_1000,two_hits,yes_buyers}.csv"""
from __future__ import annotations
import sys
import numpy as np, pandas as pd, duckdb
from concurrent.futures import ProcessPoolExecutor
from step_01_events import INT, TAB, ROOT, c, log
from step_03_exchange import cl_t
from step_06_gate import sim, draws, tstat
from step_07_open import pool, allp, test
import step_02b_windows as SW
from common import hash_addr
SH = np.round(np.arange(0, .425, .025), 3)


def job(a):
    small, usd, rs, sh, k = a; import step_04_power as P; ev = P.G[0]["main"]; ev = [e for e in ev if e["vol"].mean() < 1e4] if small else ev; return sim(ev, P.G[1]["weak"], usd=usd if sh else 0., share=sh, rs=rs, ns=4000, seed=1000 + k)["e"][0]


def main():
    X = pd.read_parquet(INT / "events_step2.parquet"); X = X[X.main].set_index("uid"); W = pd.read_parquet(INT / "windows.parquet"); m = W[(W.anc == "v") & (W.w == 24) & (W.off == 120) & W.uid.isin(X.index)].join(X[["jcluster"]], on="uid"); pv = m[m.k > 0].groupby("uid").vol.mean(); obs = {}
    for s, u in ((False, X.index), (True, pv.index[pv < 1e4])): r = test(pool(m[m.uid.isin(u)], "ffi"), "tail p_e")[0]; obs[s] = r; log.info("observed, small only = %s: events %d hits %s expected %s t %.4f", s, r["events"], r["hits"], r["expected"], r["t"])
    if "desc" not in sys.argv: bound(obs)
    describe(X, W, m)


def bound(obs):
    J = [(s, u, rs, sh) for s in (False, True) for u in (5e3, 20e3, 100e3) for rs in (0., .25) for sh in SH]
    with ProcessPoolExecutor(5) as ex: R = list(ex.map(job, [(*j, k) for k, j in enumerate(J)], chunksize=4))
    q = pd.DataFrame([dict(small=s, usd=u, react=rs, share=sh, p_le=(t <= obs[s]["t"]).mean()) for (s, u, rs, sh), t in zip(J, R)]); B = []
    for (s, u, rs), g in q.groupby(["small", "usd", "react"]):
        p = np.minimum.accumulate(g.p_le.values); B.append(dict(markets="< $10k per day" if s else "all 110", usd=u, reaction=rs, events=obs[s]["events"], t_obs=obs[s]["t"], upper95=np.interp(-.05, -p, g.share.values), p_at_0=p[0]))
    B = pd.DataFrame(B); B.to_csv(TAB / "stage2_upper_bound.csv", index=False); log.info("upper 95%% bound of the leak share\n%s", B.round(4).to_string())


def describe(X, W, m):
    # post hoc: hit of the main statistic AND fresh net flow >= $1000; the expectation uses the same rule in every window
    ev = pool(m, "ffi"); net = {p["u"]: p["x"] for p in pool(m, "fnet")}; cl = np.unique([e["cl"] for e in ev], return_inverse=True)[1]; I = [((allp(e["x"])[0] <= .05) & (net[e["u"]] >= 1000)).astype(float) for e in ev]; v = np.array([i[0] - i.mean() for i in I]); _, _, t, _ = cl_t(v, cl)
    ID = draws(ev, cl, 20000, np.random.default_rng([c["seed"], 8])); H = np.stack([i[k] for i, k in zip(I, ID)], 1); r = dict(hits=int(sum(i[0] for i in I)), expected=sum(i.mean() for i in I), t=t, p_sim_count=(1 + (H.sum(1) >= sum(i[0] for i in I)).sum()) / 20001, events_ge1000=int(sum(net[e["u"]][0] >= 1000 for e in ev)), expected_ge1000=sum((net[e["u"]] >= 1000).mean() for e in ev)); pd.DataFrame([r]).to_csv(TAB / "stage2_posthoc_1000.csv", index=False); log.info("POST HOC hits with net >= $1000: %s", r)
    # wallets
    db = duckdb.connect(); db.execute("SET TimeZone='UTC'; SET enable_progress_bar=false; SET memory_limit='10GB'; SET threads=5"); e0 = m[m.k == 0].set_index("uid"); two = [u for u in X.index if X.question[u].startswith(("Will Trump meet with Zelenskyy by December", "Will Trump launch a coin"))]; assert len(two) == 2; O = []
    for u in two:
        i = u[2:]; E = e0.loc[u]; x = X.loc[u]; log.info("%s | deadline %s | t0_jump %s | t_news %s | %s | window end %s | placebo net fresh max %.0f, FFI max %.3f", x.question, x.deadline, x.t0_jump, x.t_news_utc, x.source_url, pd.Timestamp(E.end * 60, unit="s"), net[u][1:].max(), m[(m.uid == u) & (m.k > 0)].ffi.max())
        g = db.sql(f"""with l as (select * from '{SW.O}/legs/*.parquet' where market_id = '{i}' and fresh and epoch(ts) / 60 >= {E.end - 1440} and epoch(ts) / 60 < {E.end}),
            a as (select wallet, sum(s * u) net, sum(case when s > 0 then u end) yes_usd, sum(case when s > 0 then u end) / sum(case when s > 0 then u / py end) p_yes, min(ts) t1, max(ts) t2, count(*) n from l group by 1)
            select a.*, f.f first_ts, w.b1_sh, w.b1_usdc, w.b2_sh, w.b2_usdc, w.last_ts, wa.n_markets, wa.usdc total_usdc from a join '{SW.O}/fresh_until.parquet' f using (wallet) left join (select * from '{ROOT}/data/interim/stage1/wm_A.parquet' where market_id = '{i}') w using (wallet)
            left join '{ROOT}/data/interim/stage1/wallets_A.parquet' wa using (wallet) order by net desc""").df()
        g["age_h"] = (g.t1 - g.first_ts).dt.total_seconds() / 3600; g["pnl_market"] = g.b1_sh - g.b1_usdc - g.b2_usdc; g["held_yes_sh"] = g.b1_sh - g.b2_sh; g["wallet"] = g.wallet.map(hash_addr); g["market"] = x.question; O.append(g[["market", "wallet", "net", "yes_usd", "p_yes", "t1", "t2", "n", "age_h", "n_markets", "total_usdc", "b1_usdc", "held_yes_sh", "pnl_market"]])
        t, _, vw = SW.Flow([i]).d[i]; log.info("price by hour before / after window end: %s", [(h, round(float(vw[max(np.searchsorted(t, E.end + 60 * h) - 1, 0)]), 3)) for h in (-24, -18, -12, -9, -6, -3, -1, 0, 1, 2, 3, 4, 6, 12, 24)])
    O = pd.concat(O); O.to_csv(TAB / "stage2_two_hits.csv", index=False); log.info("wallets\n%s", O.drop(columns="market").round(3).to_string())
    # who bought YES in the events with an unusual price rise
    U = [p["u"] for p in pool(m, "dp") if allp(p["x"])[0][0] <= .05]; q = m[m.uid.isin(U)][["uid", "k", "end"]].assign(mk=lambda d: d.uid.str[2:]); db.register("q", q)
    g = db.sql(f"""with w as (select wallet, is_mm_like from '{ROOT}/data/interim/stage1/wallets_A.parquet') select q.uid, q.k, case when fresh then 'fresh' when is_mm_like then 'mm' else 'old' end g, sum(u) usd, count(distinct l.wallet) nw
        from '{SW.O}/legs/*.parquet' l join q on l.market_id = q.mk and epoch(l.ts) / 60 >= q."end" - 1440 and epoch(l.ts) / 60 < q."end" left join w using (wallet) where s > 0 group by all""").df()
    z = g.pivot_table(index=["uid", "k"], columns="g", values=["usd", "nw"], fill_value=0); z.columns = [f"{a}_{b}" for a, b in z.columns]; z = q.set_index(["uid", "k"])[[]].join(z).fillna(0); tot = z[["usd_fresh", "usd_mm", "usd_old"]].sum(axis=1); z["usd_all"] = tot
    for k in ("fresh", "mm", "old"): z[f"share_{k}"] = z[f"usd_{k}"] / tot.replace(0, np.nan)
    a = z.xs(0, level="k"); b = z[z.index.get_level_values("k") > 0]; pb = b.groupby("uid").mean(); pool_b = pd.Series({k: (b[f"usd_{k}"].groupby("uid").mean()).sum() for k in ("fresh", "mm", "old")}); T = pd.DataFrame({k: dict(event_usd=a[f"usd_{k}"].sum(), placebo_usd=pool_b[k], event_share_pooled=a[f"usd_{k}"].sum() / a.usd_all.sum(), placebo_share_pooled=pool_b[k] / pool_b.sum(), event_share_mean=a[f"share_{k}"].mean(), placebo_share_mean=pb[f"share_{k}"].mean(), event_share_median=a[f"share_{k}"].median(), placebo_share_median=pb[f"share_{k}"].median(), wallets_event=a[f"nw_{k}"].median(), wallets_placebo=pb[f"nw_{k}"].median()) for k in ("fresh", "old", "mm")}).T
    T.to_csv(TAB / "stage2_yes_buyers.csv"); log.info("YES buyers, %d events, with buys %d; ratio of YES volume to placebo mean, median %.1f; max event share of pooled volume %.2f\n%s", len(U), (a.usd_all > 0).sum(), (a.usd_all / pb.usd_all).median(), a.usd_all.max() / a.usd_all.sum(), T.round(3).to_string())


if __name__ == "__main__": main()
