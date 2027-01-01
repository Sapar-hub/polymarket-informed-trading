"""Stage 2, step 3 (decisions #72-73): placebo exchangeability, null simulations, falsification, set A. Event windows of set B are NOT used here.
Outputs: reports/tables/stage2_{trend,null,falsification,setA,notfound}.csv, data/interim/stage2/resid.parquet"""
from __future__ import annotations
import numpy as np, pandas as pd
from scipy import stats
from step_01_events import INT, TAB, MINPL, c, log

RNG = np.random.default_rng(c["seed"]); NS = 2000


def midp(x, pl):
    """mean-1/2 mid-rank p-value (large x -> small p)."""
    return ((pl > x).sum() + .5 * ((pl == x).sum() + 1)) / (len(pl) + 1)


def cl_t(v, g, side=1):
    """cluster-robust t of mean(v) against 0; returns mean, se, t, one-sided (or two-sided) p."""
    v = np.asarray(v, float); G = np.unique(g, return_inverse=True)[1]; n = G.max() + 1; m = v.mean(); s = np.bincount(G, v - m); se = np.sqrt((s ** 2).sum() * n / (n - 1)) / len(v); t = m / se
    return m, se, t, stats.t.sf(t, n - 1) if side == 1 else 2 * stats.t.sf(abs(t), n - 1)


def fe_ols(y, X, e, g):
    """OLS with event fixed effects and cluster-robust SE."""
    def dm(a): s = pd.DataFrame(a); return (s - s.groupby(e).transform("mean")).values
    Y = dm(y)[:, 0]; Z = dm(X); A = np.linalg.pinv(Z.T @ Z); b = A @ Z.T @ Y; r = Y - Z @ b; G = np.unique(g, return_inverse=True)[1]; n = G.max() + 1
    S = np.zeros((n, Z.shape[1])); np.add.at(S, G, Z * r[:, None]); V = A @ (S.T @ S) @ A * n / (n - 1); return b, np.sqrt(np.diag(V)), n


def design(R):
    wd = ((R.end // 1440 + 4) % 7).astype(int); return np.column_stack([np.log1p(R.days), np.log1p(R.vol7)] + [(wd == k).astype(float) for k in range(1, 7)])


def residuals(R, x="ffi"):
    """residuals of x for all windows; the regression is fitted on placebos only (event effects cancel in ranks)."""
    P = R[R.k > 0]; b, se, n = fe_ols(P[x].values, design(P), P.uid.values, P.jcluster.values); return R[x].values - design(R) @ b, b, se


def draw(P, rng):
    """pseudo-event per event: one placebo index; events of one story take the same calendar day when possible. P: dict uid -> days array, cl: uid -> cluster."""
    out = {}
    for g in P.values():
        d0 = rng.choice(g[0][1])
        for u, d in g:
            w = np.flatnonzero(d == d0); out[u] = w[0] if len(w) else rng.integers(len(d))
    return out


def main():
    X = pd.read_parquet(INT / "events_step2.parquet"); W = pd.read_parquet(INT / "windows.parquet").merge(X[["uid", "jcluster", "main", "grp", "storyA", "quality"]], on="uid")
    M = W[W.main & (W.anc == "v") & (W.off == 120)]; assert M.uid.nunique() == 110; pl = M[(M.w == 24) & (M.k > 0)].copy()
    log.info("placebos main: %d windows; ffi quantiles %s; zero ffi %.3f, zero volume %.3f; events with >50%% zero ffi placebos %d, all zero %d", len(pl), pl.ffi.quantile([.01, .05, .25, .5, .75, .95, .99]).round(3).tolist(),
        (pl.ffi == 0).mean(), (pl.vol == 0).mean(), (pl.groupby("uid").ffi.agg(lambda v: (v == 0).mean()) > .5).sum(), (pl.groupby("uid").ffi.agg(lambda v: (v == 0).all())).sum())
    # 1. trend rule (placebos only)
    T = []
    for w in (24, 1, 6, 72):
        q = M[(M.w == w) & (M.k > 0)].copy(); q = q[q.groupby("uid").k.transform("size") >= 5]
        for st in ("ffi", "ofi_rel", "nfw", "top5", "long", "dp"):
            y = q.groupby("uid")[st].rank(pct=True).values
            for nm, x in (("ln(1+days)", np.log1p(q.days.values)), ("days/30", q.days.values / 30)):
                b, se, n = fe_ols(y, x[:, None], q.uid.values, q.jcluster.values); T.append(dict(W=w, stat=st, x=nm, coef=b[0], se=se[0], t=b[0] / se[0], p=2 * stats.t.sf(abs(b[0] / se[0]), n - 1), windows=len(q), events=q.uid.nunique()))
    T = pd.DataFrame(T); T.to_csv(TAB / "stage2_trend.csv", index=False); log.info("trend\n%s", T[T.W == 24].round(4).to_string()); r0 = T.iloc[0]; use = "resid" if r0.p < .05 else "raw"; log.info("RULE: trend p = %.4f -> main statistic: %s", r0.p, use)
    A24 = W[(W.anc == "v") & (W.w == 24) & (W.off == 120)].copy(); mm = A24[A24.main].copy(); res, b, se = residuals(mm); log.info("resid model: ln(1+days) %.4f (t %.2f), ln vol7 %.4f (t %.2f)", b[0], b[0] / se[0], b[1], b[1] / se[1]); mm["resid"] = res; mm.to_parquet(INT / "main24.parquet", index=False)
    # 2. null simulations: size of the group test
    N = []; pm = mm[mm.k > 0]; cl = X.set_index("uid").jcluster
    for st in ("ffi", "resid"):
        g = {u: (v[st].values, v.k.values) for u, v in pm.groupby("uid")}; gr = {}
        for u, (_, k) in g.items(): gr.setdefault(cl[u], []).append((u, k))
        us = list(g); cc = cl[us].values; pv = np.array([[midp(g[u][0][i], np.delete(g[u][0], i)) for i in range(len(g[u][0]))] + [np.nan] * (400 - len(g[u][0])) for u in us]); ps = []; ms = []; low = []
        for _ in range(NS):
            k = draw(gr, RNG); z = pv[np.arange(len(us)), [k[u] for u in us]]; m, s, t, p = cl_t(.5 - z, cc); ps.append(p); ms.append(m); low.append((z <= .05).mean())
        ps = np.array(ps); N.append(dict(null="a: random placebo", stat=st, sims=NS, mean=np.mean(ms), sd=np.std(ms), size05=(ps < .05).mean(), size01=(ps < .01).mean(), ks_p=stats.kstest(ps, "uniform").pvalue, share_p05=np.mean(low)))
        last = np.array([midp(g[u][0][np.argmin(g[u][1])], np.delete(g[u][0], np.argmin(g[u][1]))) for u in us]); m, s, t, p = cl_t(.5 - last, cc); N.append(dict(null="c: nearest placebo", stat=st, sims=1, mean=m, sd=s, size05=p, share_p05=(last <= .05).mean()))
        e = mm.assign(q=mm.groupby("uid").k.transform("max")); far = np.array([midp(v[0][np.argmax(v[1])], np.delete(v[0], np.argmax(v[1]))) for v in (g[u] for u in us)]); m, s, t, p = cl_t(.5 - far, cc); N.append(dict(null="farthest placebo", stat=st, sims=1, mean=m, sd=s, size05=p, share_p05=(far <= .05).mean()))
    # b: hour-block permutation inside each market among the hours of its windows (event hours are part of the pool, no event statistic is formed)
    from step_02b_windows import Flow
    F = Flow({u[2:] for u in us}); H = {}; chk = 0.
    for u, v in mm.sort_values("k").groupby("uid"):
        t, C, _ = F.d[u[2:]]; ed = v.end.values[:, None] - 60 * np.arange(24, -1, -1)[None]; Z = np.diff(C[np.searchsorted(t, ed)][:, :, :2], axis=1); H[u] = Z.reshape(-1, 2); chk = max(chk, abs(Z.sum(1)[1:, 1] - v.fnet.values[1:]).max())
    ps = []
    for _ in range(500):
        z = []
        for u in us:
            h = H[u][RNG.permutation(len(H[u]))].reshape(-1, 24, 2).sum(1); f = np.where(h[:, 0] > 0, h[:, 1] / np.maximum(h[:, 0], 1e-9), 0.); z.append(midp(f[0], f[1:]))
        ps.append(cl_t(.5 - np.array(z), cc)[3])
    ps = np.array(ps); N.append(dict(null="b: hour-block shuffle", stat="ffi", sims=500, size05=(ps < .05).mean(), size01=(ps < .01).mean(), ks_p=stats.kstest(ps, "uniform").pvalue)); N = pd.DataFrame(N); N.to_csv(TAB / "stage2_null.csv", index=False)
    log.info("null (rows c / farthest: size05 = p-value of the single test); hour sums match windows: max diff %.4f\n%s", chk, N.round(4).to_string())
    # 3. falsification, sets A and C; 4. set A before the event
    nm = X.set_index("uid").question; S = ["ffi", "ofi_rel", "nfw", "top5", "long", "dp"]; Q = []
    for g, tab, cfg in (("AC", "falsification", [(6, -420)]), ("A", "setA", [(24, 120), (24, 60), (24, 240), (1, 120), (6, 120), (72, 120)]), ("C", "setC", [(24, 120)])):
        Q = []
        for (u, w, off), v in W[W.grp.isin(list(g)) & (W.anc == "v")].groupby(["uid", "w", "off"], sort=False):
            if (w, off) not in cfg: continue
            e = v[v.k == 0].iloc[0]; q = v[v.k > 0]; d = dict(set=u[0], question=nm[u][:48], W=w, end=-off, n=len(q), vol=round(e.vol), fnet=round(e.fnet), nfw=int(e.nfw))
            for s in S: d[f"{s}_x"] = round(e[s], 3) if s != "nfw" else None; d[f"p_{s}"] = round(midp(e[s], q[s].values), 3) if len(q) >= 10 else None
            Q.append(d)
        Q = pd.DataFrame(Q).drop(columns="nfw_x").sort_values(["set", "question"]); Q.to_csv(TAB / f"stage2_{tab}.csv", index=False); log.info("%s\n%s", tab, Q[["set", "question", "W", "end", "n", "vol", "fnet", "nfw", "ffi_x"] + [f"p_{s}" for s in S]].to_string())
    # 5. NOT_FOUND against B-verified (metadata and placebos only)
    B = X[X.grp == "B"].copy(); B["g"] = np.where(B.quality == "NOT_FOUND", "NOT_FOUND", np.where(B.verified, "verified", "disputed")); z = W[(W.grp == "B") & (W.anc == "j") & (W.w == 24) & (W.off == 120) & (W.k > 0)].groupby("uid").vol.median(); B["pl_vol"] = B.uid.map(z)
    q = B.groupby("g").agg(events=("uid", "size"), wallets=("n_wallets", "median"), rows=("n_rows", "median"), placebo_vol24=("pl_vol", "median"), p_onset=("p_onset", "median"), jump=("jump_size", "median"), stale=("gap_min", lambda v: (v > 60).mean()), military=("category", lambda v: (v == "military_geopolitics").mean()), politics=("category", lambda v: (v == "us_politics").mean()), crypto=("category", lambda v: (v == "crypto").mean()), other=("category", lambda v: (v == "other").mean()))
    a, n = B[B.g == "verified"], B[B.g == "NOT_FOUND"]; mw = {k: round(stats.mannwhitneyu(a[k].dropna(), n[k].dropna()).pvalue, 4) for k in ("n_wallets", "pl_vol", "p_onset", "jump_size", "gap_min")}; q.round(3).to_csv(TAB / "stage2_notfound.csv"); log.info("verified vs NOT_FOUND\n%s\nMann-Whitney p %s; category chi2 p %.4f", q.round(3).T.to_string(), mw, stats.chi2_contingency(pd.crosstab(B[B.g != "disputed"].category, B[B.g != "disputed"].g))[1])


if __name__ == "__main__": main()
