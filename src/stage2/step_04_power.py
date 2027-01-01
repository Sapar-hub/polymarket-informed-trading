"""Stage 2, step 4 (decision #72 p.6, #73 p.6, 8): power and false positives of the group tests. Pseudo-events are placebo windows; event windows of set B are not used.
Output: reports/tables/stage2_power.csv"""
from __future__ import annotations
import sys
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from scipy import stats
from step_01_events import INT, TAB, MINPL, c, log
import step_02b_windows as SW
from step_01b_jump import ep
NS = 1000


def setup():
    X = pd.read_parquet(INT / "events_step2.parquet"); W = pd.read_parquet(INT / "windows.parquet"); W = W[(W.w == 24) & (W.off == 120) & (W.k > 0) & W.uid.str.startswith("B_")]
    sets = {"main": (X[X.main], "v"), "all219": (X[(X.grp == "B")], "j")}; S = {}
    for n, (x, anc) in sets.items():
        P = W[(W.anc == anc) & W.uid.isin(x.uid)]; P = P[P.groupby("uid").k.transform("max") >= MINPL]; cl = x.set_index("uid").jcluster; ev = []
        for u, v in P.groupby("uid"): ev.append(dict(u=u, cl=cl[u], day=v.days.round(3).values, vol=v.vol.values, net=v.fnet.values, fs=np.where(v.vol > 0, v.fgross / (2 * v.vol.replace(0, np.nan)), v.fgross.sum() / max(2 * v.vol.sum(), 1e-9)), nfw=v.nfw.values.astype(float)))
        S[n] = ev
    # reaction donors: real flow AFTER the news (never the pre-news event window)
    B = X[(X.grp == "B") & X.t_news_utc.notna()]; F = SW.Flow(set(B.market_id)); mean = W[W.anc == "j"].groupby("uid")[["vol", "nfw"]].mean(); D = {"weak": [], "full": []}
    import duckdb
    L = duckdb.sql(f"select market_id, epoch(ts) / 60 t, hash(wallet) h, s, fresh from '{SW.O}/legs/*.parquet'").df().sort_values(["market_id", "t"]); L["first"] = ~L.duplicated(["market_id", "h"]); L = L[L["first"] & L.fresh.astype(bool) & (L.s > 0)]; T = {i: g.t.values for i, g in L.groupby("market_id")}
    for r in B.itertuples():
        if r.uid not in mean.index or mean.vol[r.uid] <= 0: continue
        a, j = ep(r.t_news_utc), ep(r.t0_jump)
        for k, ok, x, y in (("weak", r.jump_minus_news_min > 120, max(a, j - 120 - 1440), j - 120), ("full", bool(r.verified), a, a + 360)):
            if ok and y > x:
                f = F.w(r.market_id, x, y); t = T.get(r.market_id, np.zeros(0)); D[k].append((f[0], f[1], np.searchsorted(t, y) - np.searchsorted(t, x), mean.vol[r.uid], mean.nfw[r.uid]))
    return S, {k: np.array(v, float) for k, v in D.items()}


def rank(sv, orig, new):
    """mid-rank p of new against the event's placebos without the drawn one."""
    n = len(sv); r = np.searchsorted(sv, new, "right"); l = np.searchsorted(sv, new, "left"); gt = n - r - (orig > new); eq = r - l - (orig == new); return (gt + .5 * (eq + 1)) / n


def run(a):
    name, stat, usd, nw, share, kind, rs, seed = a; ev, D = G[0][name], G[1]; rng = np.random.default_rng([c["seed"], seed]); ns = NS; m = len(ev); Z = np.empty((ns, m)); E05 = np.empty(m); cl = np.unique([e["cl"] for e in ev], return_inverse=True)[1]; g = cl.max() + 1
    leak = rng.random((ns, m)) < share; reac = rng.random((ns, m)) < rs; first = [np.flatnonzero(cl == k)[0] for k in range(g)]; day = np.empty((ns, g))
    for k in range(g): day[:, k] = rng.choice(ev[first[k]]["day"], ns)
    for i, e in enumerate(ev):
        n = len(e["day"]); idx = rng.integers(n, size=ns); d = day[:, cl[i]]; o = np.argsort(e["day"]); q = np.clip(np.searchsorted(e["day"][o], d), 0, n - 1); hit = np.isclose(e["day"][o][q], d); idx = np.where(hit, o[q], idx)
        v, f, w = e["vol"][idx], e["net"][idx], e["nfw"][idx]; v2, f2, w2 = v.copy(), f.copy(), w.copy()
        if rs > 0:
            z = D[kind][rng.integers(len(D[kind]), size=ns)]; s = e["vol"].mean() / z[:, 3]; b = reac[:, i]; v2 += b * z[:, 0] * s; f2 += b * z[:, 1] * s; w2 += b * np.round(z[:, 2] * np.where(z[:, 4] > 0, e["nfw"].mean() / np.where(z[:, 4] > 0, z[:, 4], 1), 1))
        b = leak[:, i]; v2 += b * usd; f2 += b * usd * (1 - e["fs"][idx]); w2 += b * nw
        ffi = lambda v, f: np.where(v > 0, f / np.where(v > 0, v, 1), 0.); all_ = ffi(e["vol"], e["net"]) if stat == "ffi" else e["nfw"]; x0, x = (all_[idx], np.where(leak[:, i] | reac[:, i], ffi(v2, f2), all_[idx])) if stat == "ffi" else (w, w2)
        sv = np.sort(all_); Z[:, i] = rank(sv, x0, x); E05[i] = (rank(sv, all_, all_) <= .05).mean()
    def t(V):
        mu = V.mean(1); R = np.zeros((ns, g)); np.add.at(R.T, cl, (V - mu[:, None]).T); se = np.sqrt((R ** 2).sum(1) * g / (g - 1)) / m; return stats.t.sf(mu / np.where(se > 0, se, np.inf), g - 1), mu
    p, mu = t(.5 - Z); pt, _ = t((Z <= .05) - E05); pe = Z + .5 / np.array([len(e["day"]) for e in ev]); o = np.sort(pe, 1); bh = o <= .05 * np.arange(1, m + 1) / m; k = np.where(bh.any(1), m - np.argmax(bh[:, ::-1], 1), 0)
    return dict(set=name, stat=stat, usd=usd, wallets=nw, share=share, reaction=kind if rs else "-", react_share=rs, events=m, clusters=g, mean_shift=mu.mean(), sd=mu.std(), rank_test=(p < .05).mean(), tail_test=(pt < .05).mean(), bh_any=(k > 0).mean())


G = setup()
if __name__ == "__main__":
    for k, d in G[1].items(): log.info("reaction donors %s: %d; share with net fresh flow > 0: %.2f, < 0: %.2f; ffi quartiles %s", k, len(d), (d[:, 1] > 0).mean(), (d[:, 1] < 0).mean(), np.quantile(np.where(d[:, 0] > 0, d[:, 1] / np.maximum(d[:, 0], 1e-9), 0), [.1, .25, .5, .75, .9]).round(3).tolist())
    J = []
    for s in ("main", "all219"):
        for st in ("ffi", "nfw"):
            J.append((s, st, 0, 0, 0., "weak", 0.))
            for kd in ("weak", "full"):
                for rs in (.10, .25, .45): J += [(s, st, 0, 0, 0., kd, rs), (s, st, 20e3, 5, .10, kd, rs)]
            for sh in (.05, .10, .20): J += [(s, st, u, n, sh, "weak", 0.) for u, n in (((5e3, 5), (20e3, 5), (100e3, 5)) if st == "ffi" else ((20e3, 3), (20e3, 5), (20e3, 10)))]
            J += [(s, st, 20e3, 5, sh, "weak", 0.) for sh in (.075, .125, .15, .175)] + [(s, st, 1e9, 1000, .10, "weak", 0.)]
    J += [("main", "ffi", u, 5, .10, "weak", 0.) for u in (500., 1e3, 2e3)]
    with ProcessPoolExecutor(5) as ex: R = pd.DataFrame(ex.map(run, [(*j, i) for i, j in enumerate(J)], chunksize=2))
    R.to_csv(TAB / "stage2_power.csv", index=False); pd.set_option("display.width", 250); log.info("power\n%s", R.drop(columns=["events", "clusters"]).round(3).to_string())
