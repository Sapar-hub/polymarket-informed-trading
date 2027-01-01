"""Stage 2, step 7 (decision #75 p.8): opening of set B. Tables only, no interpretation.
Outputs: reports/tables/stage2_open_{tests,secondary,volume,loo,top20,clogit,strict}.csv"""
from __future__ import annotations
import numpy as np, pandas as pd
from scipy import stats
from step_01_events import INT, TAB, c, log
from step_03_exchange import cl_t, residuals
from step_06_gate import draws, tstat
import step_02b_windows as SW
from common import hash_addr


def pool(W, st):
    """per event: values with the event window first, days, cluster."""
    return [dict(u=u, x=v[st].values, day=v.days.round(3).values, cl=v.jcluster.iloc[0]) for u, v in W.sort_values("k").groupby("uid")]


def allp(x):
    n = len(x); s = np.sort(x); r = np.searchsorted(s, x, "right"); l = np.searchsorted(s, x, "left"); return (n - l) / n, (n - r + .5 * (r - l)) / n + 0.  # p_e = (1 + #others >= x) / (1 + n placebos); p_mid


def test(ev, kind, ns=4000, seed=1):
    """observed statistic (event window against its placebos) and its exact randomisation null: the pseudo-event is drawn from all n + 1 windows of the event,
    so the expectation is the same for the observed and simulated statistics (fix of decision #78: it was taken over the n placebos only)."""
    f = (lambda x: allp(x)[0] <= .05) if kind == "tail p_e" else (lambda x: allp(x)[1] <= .05) if kind == "tail p_mid" else (lambda x: .5 - allp(x)[1])
    v = np.array([f(e["x"])[0] - f(e["x"]).mean() for e in ev], float); cl = np.unique([e["cl"] for e in ev], return_inverse=True)[1]; G = cl.max() + 1; m, se, t, pt = cl_t(v, cl); q = stats.t.ppf(.975, G - 1)
    P = [dict(day=e["day"], cl=e["cl"]) for e in ev]; ID = draws(P, cl, ns, np.random.default_rng([c["seed"], 7, seed])); V = np.empty((ns, len(ev)))
    for i, (e, k) in enumerate(zip(ev, ID)): z = f(e["x"]).astype(float); V[:, i] = z[k] - z.mean()
    tn = tstat(V, cl)[0]; return dict(events=len(ev), clusters=G, hits=int(sum(f(e["x"])[0] for e in ev)) if kind != "mean rank" else None, expected=round(sum(f(e["x"]).mean() for e in ev), 2) if kind != "mean rank" else None, effect=m, se=se, lo=m - q * se, hi=m + q * se, t=t, p_sim=(1 + (tn >= t - 1e-9).sum()) / (1 + ns), crit05=np.quantile(tn, .95)), v, cl


def main():
    X = pd.read_parquet(INT / "events_step2.parquet"); X = X[X.grp == "B"].set_index("uid"); W = pd.read_parquet(INT / "windows.parquet"); W = W[W.uid.isin(X.index)].drop(columns=[]).join(X[["jcluster"]], on="uid"); W["n"] = W.groupby(["uid", "anc", "w", "off"]).k.transform("max")
    def sel(q, anc="v", w=24, off=120): return W[(W.anc == anc) & (W.w == w) & (W.off == off) & W.uid.isin(X.index[q]) & (W.n >= 20)]
    crit = pd.read_csv(TAB / "stage2_critical.csv").set_index(["set", "test"]); M = X.main; ver = X.verified == True; R = []; keep = {}
    S = [("MAIN: verified, no A", sel(M)), ("strict, no A", sel(M & (X.jump_minus_news_min >= -60))), ("exact, no A", sel(M & (X.quality == "exact"))), ("verified + disputed, no A", sel((X.quality != "NOT_FOUND") & ~X.storyA)), ("verified with A", sel(ver)), ("NOT_FOUND, t0_jump", sel(X.quality == "NOT_FOUND", "j")), ("all 219, t0_jump", sel(X.index == X.index, "j")), ("all, no A, t0_jump", sel(~X.storyA, "j")),
         ("main, end -60", sel(M, off=60)), ("main, end -240", sel(M, off=240)), ("main, POST [+1h,+7h]", sel(M, w=6, off=-420))]
    for n, w in S:
        for kd in ("tail p_e", "tail p_mid", "mean rank"):
            r, v, cl = test(pool(w, "ffi"), kd); s = "main" if n.startswith("MAIN") else "all219" if n.startswith("all 219") else None
            if s: r["crit_nominal"], r["crit_strict"] = crit.loc[(s, kd), ["crit_nominal", "crit_strict"]]
            R.append(dict(sample=n, test=kd, **r)); keep[(n, kd)] = (v, cl)
    mm = sel(M).copy(); mm["resid"] = residuals(mm)[0]
    for kd in ("tail p_e", "mean rank"): R.append(dict(sample="main, residuals", test=kd, **test(pool(mm, "resid"), kd)[0]))
    pw = sel(M, w=6, off=-420)
    for st in ("nfw", "nfw_net"):
        for kd in ("tail p_e", "mean rank"): R.append(dict(sample=f"main POST, {st}", test=kd, **test(pool(pw, st), kd)[0]))
    R = pd.DataFrame(R); R.to_csv(TAB / "stage2_open_tests.csv", index=False); log.info("OPEN B\n%s", R.round(4).to_string())
    v, cl = keep[("MAIN: verified, no A", "tail p_e")]; rng = np.random.default_rng(c["seed"]); g = [np.flatnonzero(cl == k) for k in range(cl.max() + 1)]; bs = [np.concatenate([v[g[k]] for k in rng.integers(len(g), size=len(g))]).mean() for _ in range(4000)]; log.info("main effect %.4f, cluster bootstrap 95%% CI %s", v.mean(), np.quantile(bs, [.025, .975]).round(4).tolist())
    # secondary family, Holm over 10
    Q = [("mean rank FFI 24h", test(pool(mm, "ffi"), "mean rank")[0])] + [(f"tail FFI {w}h", test(pool(sel(M, w=w), "ffi"), "tail p_e")[0]) for w in (1, 6, 72)] + [(f"tail {st} 24h", test(pool(mm, st), "tail p_e")[0]) for st in ("nfw", "nfw_net", "ofi_rel", "top5", "long", "dp")]
    Q = pd.DataFrame([dict(stat=n, **r) for n, r in Q]).sort_values("p_sim"); Q["p_holm"] = np.minimum(1, np.maximum.accumulate(Q.p_sim.values * np.arange(len(Q), 0, -1))); Q.to_csv(TAB / "stage2_open_secondary.csv", index=False); log.info("secondary\n%s", Q.round(4).to_string())
    e = mm[mm.k == 0]; log.info("zero FFI: event windows %.3f, placebos %.3f; zero volume: %.3f, %.3f", (e.ffi == 0).mean(), (mm[mm.k > 0].ffi == 0).mean(), (e.vol == 0).mean(), (mm[mm.k > 0].vol == 0).mean())
    zz = mm.assign(z=(mm.ffi == 0)).groupby("uid").apply(lambda d: pd.Series(dict(e=d.z[d.k == 0].iloc[0], p=d.z[d.k > 0].mean()))); log.info("zero FFI, mean over events of placebo share: %.3f", zz.p.mean())
    pv = mm[mm.k > 0].groupby("uid").vol.mean(); T = pd.DataFrame(dict(uid=[p["u"] for p in pool(mm, "ffi")], v=v, hit=[allp(p["x"])[0][0] <= .05 for p in pool(mm, "ffi")])); T["cl"] = cl; T["pv"] = T.uid.map(pv); T["bin"] = pd.cut(T.pv, [0, 50, 200, 1000, 10000, 1e12], right=False)
    VB = T.groupby("bin", observed=True).agg(events=("v", "size"), hits=("hit", "sum"), effect=("v", "mean")).reset_index(); VB.to_csv(TAB / "stage2_open_volume.csv", index=False); log.info("by placebo volume per 24 h\n%s", VB.round(3).to_string())
    CB = T.assign(cat=T.uid.map(X.category)).groupby("cat").agg(events=("v", "size"), hits=("hit", "sum"), effect=("v", "mean")); log.info("by category\n%s", CB.round(3).to_string())
    L = pd.DataFrame([dict(cluster=k, question=X.question[T.uid[g[k][0]]], n=len(g[k]), **dict(zip(("effect", "se", "t", "p"), cl_t(np.delete(v, g[k]), np.delete(cl, g[k]))))) for k in range(len(g))]).sort_values("t"); L.to_csv(TAB / "stage2_open_loo.csv", index=False); cr = crit.loc[("main", "tail p_e")]; log.info("LOO: t from %.3f to %.3f; below nominal %d, below strict %d of %d\n%s", L.t.min(), L.t.max(), (L.t < cr.crit_nominal).sum(), (L.t < cr.crit_strict).sum(), len(L), L.head(5).round(3).to_string())
    # top 20 with hashed wallets
    import duckdb
    P = {p["u"]: p for p in pool(mm, "ffi")}; e = e.set_index("uid"); e["p_e"] = [allp(P[u]["x"])[0][0] for u in e.index]; e["p_mid"] = [allp(P[u]["x"])[1][0] for u in e.index]; e["pl_max"] = [P[u]["x"][1:].max() for u in e.index]; e = e.sort_values(["p_e", "ffi"], ascending=[True, False]); O = []; db = duckdb.connect(); db.execute("SET TimeZone='UTC'; SET enable_progress_bar=false")
    lg = db.sql(f"select market_id, epoch(ts) / 60 t, wallet, s * u nu, py, fresh from '{SW.O}/legs/*.parquet' where fresh").df()
    for u in e.index[:20]:
        r = e.loc[u]; q = lg[(lg.market_id == u[2:]) & (lg.t >= r.end - 1440) & (lg.t < r.end)]; w = q.groupby("wallet").agg(net=("nu", "sum")).sort_values("net", ascending=False); w = w[w.net > 0]
        O.append(dict(question=X.question[u][:60], category=X.category[u], quality=X.quality[u], t0=str(X.t0_v[u])[:16], n_placebo=int(r.n), p_e=r.p_e, p_mid=r.p_mid, ffi=r.ffi, placebo_max=r.pl_max, vol=r.vol, fresh_net=r.fnet, new_yes=int(r.nfw), new_no=int(r.nfw_no), p_start=r.p0, p_end=r.p1, fresh_buyers=len(w), top1_share=w.net.iloc[0] / w.net.sum() if len(w) else np.nan, wallets="; ".join(f"{hash_addr(a)} ${n:.0f}" for a, n in w.net.head(3).items())))
    O = pd.DataFrame(O); O.to_csv(TAB / "stage2_open_top20.csv", index=False); log.info("top 20\n%s", O.round(3).to_string())
    log.info("p_e distribution: <=.05 %d, <=.1 %d, <=.2 %d, >.5 %d of %d; BH q=.1 finds %d", (e.p_e <= .05).sum(), (e.p_e <= .1).sum(), (e.p_e <= .2).sum(), (e.p_e > .5).sum(), len(e), sum(np.sort(e.p_e) <= .1 * np.arange(1, len(e) + 1) / len(e)))
    k = X[ver & (X.jump_minus_news_min < -60)]; a = pd.concat([sel(X.index.isin(k.index))]); a = pd.DataFrame([dict(question=X.question[p["u"]], storyA=X.storyA[p["u"]], jump_minus_news=X.jump_minus_news_min[p["u"]], ffi=p["x"][0], p_e=allp(p["x"])[0][0], p_mid=allp(p["x"])[1][0]) for p in pool(a, "ffi")]); a.to_csv(TAB / "stage2_open_strict.csv", index=False); log.info("12 events outside B-strict\n%s", a.round(3).to_string())
    from step_05_casecontrol import clogit
    K = pd.read_parquet(INT / "cc.parquet"); K = K[~K.storyA & (K.nc >= 3)]; r = []
    for n, q in (("all jumps", K.set >= 0), ("YES outcome only", K.y_v3 == 1), ("NO outcome only", K.y_v3 == 0), ("verified news", K.news)):
        D = K[q].sort_values(["set", "case"]); s = np.unique(D.set.values, return_inverse=True)[1]; y = D.case.values.astype(bool); b, se = clogit(D[["ffi", "ofi", "dp", "lvol"]].values.astype(float), s, y, D.cl6.values[y]); G = D.cl6[y].nunique()
        for z, nm in enumerate(("FFI fresh", "OFI others", "dp", "log volume")): r.append(dict(sample=n, sets=int(y.sum()), clusters=G, var=nm, coef=b[z], se=se[z], OR_per_0_1=np.exp(b[z] / 10), z=b[z] / se[z], p_two=2 * stats.t.sf(abs(b[z] / se[z]), G - 1)))
    r = pd.DataFrame(r); r.to_csv(TAB / "stage2_open_clogit.csv", index=False); log.info("conditional logit\n%s", r.round(4).to_string())


if __name__ == "__main__": main()
