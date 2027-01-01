"""Stage 2, step 6 (decision #75 p.1-5): audit against the key, critical values of the tail test, falsification for FFI and NFW. Event windows of set B are not used.
Outputs: reports/tables/stage2_{audit_result,critical,falsification_group,power_volume}.csv"""
from __future__ import annotations
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from scipy import stats
from step_01_events import INT, TAB, c, log
SAME = {3: "другая новость: ключ — сообщения 23.07 о возможном уходе; аудит — отставка 07.09", 8: "другая новость: ключ — суд назвал дату решения 01.04; аудит — само решение 04.04", 10: "другая новость: ключ — повышение для Канады 11.03; аудит — объявление пошлины 09.02 (известно заранее)"}


def pvals(sv, orig, new):
    """(p_e, p_mid) of new against the pool sv without the drawn window orig."""
    n = len(sv); r = np.searchsorted(sv, new, "right"); l = np.searchsorted(sv, new, "left"); gt = n - r - (orig > new); eq = r - l - (orig == new); return (1 + gt + eq) / n, (gt + .5 * (eq + 1)) / n


def tstat(V, cl):
    """cluster t for every row of V (sims x events)."""
    m = V.shape[1]; g = cl.max() + 1; mu = V.mean(1); R = np.zeros((len(V), g)); np.add.at(R.T, cl, (V - mu[:, None]).T); se = np.sqrt((R ** 2).sum(1) * g / (g - 1)) / m; return np.where(se > 0, mu / np.where(se > 0, se, 1), 0.), mu, se


def draws(ev, cl, ns, rng):
    g = cl.max() + 1; day = np.empty((ns, g)); out = []
    for k in range(g): day[:, k] = rng.choice(ev[np.flatnonzero(cl == k)[0]]["day"], ns)
    for i, e in enumerate(ev):
        idx = rng.integers(len(e["day"]), size=ns); o = np.argsort(e["day"]); q = np.clip(np.searchsorted(e["day"][o], day[:, cl[i]]), 0, len(o) - 1); out.append(np.where(np.isclose(e["day"][o][q], day[:, cl[i]]), o[q], idx))
    return out


def sim(ev, D, usd=0., share=0., rs=0., ns=20000, seed=0):
    rng = np.random.default_rng([c["seed"], 6, seed]); cl = np.unique([e["cl"] for e in ev], return_inverse=True)[1]; ID = draws(ev, cl, ns, rng); V = {k: np.empty((ns, len(ev)), np.float32) for k in ("e", "mid", "rank")}
    for i, (e, idx) in enumerate(zip(ev, ID)):
        f = np.where(e["vol"] > 0, e["net"] / np.where(e["vol"] > 0, e["vol"], 1), 0.); v, x = e["vol"][idx], e["net"][idx]; sv = np.sort(f); hit = np.zeros(ns, bool)
        if rs: b = rng.random(ns) < rs; z = D[rng.integers(len(D), size=ns)]; s = e["vol"].mean() / z[:, 3]; v = v + b * z[:, 0] * s; x = x + b * z[:, 1] * s; hit |= b
        if usd: b = rng.random(ns) < share; v = v + b * usd; x = x + b * usd * (1 - e["fs"][idx]); hit |= b
        n = np.where(hit, np.where(v > 0, x / np.where(v > 0, v, 1), 0.), f[idx]); pe, pm = pvals(sv, f[idx], n); a, b = pvals(sv, f, f); V["e"][:, i] = (pe <= .05) - (a <= .05).mean(); V["mid"][:, i] = (pm <= .05) - (b <= .05).mean(); V["rank"][:, i] = .5 - pm
    return {k: tstat(v, cl)[:2] for k, v in V.items()}


def job(a):
    kw, key = a; import step_04_power as P; ev = P.G[0][key[0]]; D = P.G[1]["weak"]
    if key[1] is not None: lo, hi = key[1]; m = np.array([e["vol"].mean() for e in ev]); pool = [e for e, v in zip(ev, m) if lo <= v < hi]; rng = np.random.default_rng(key[2]); ev = [{**pool[i], "cl": k} for k, i in enumerate(rng.integers(len(pool), size=110))]
    return sim(ev, D, **kw)


def main():
    X = pd.read_parquet(INT / "events_step2.parquet"); X["market_id"] = X.market_id.astype(str); a = pd.read_csv(INT / "stage2_audit_answers.csv").merge(pd.read_csv(INT / "audit_key.csv", dtype={"market_id": str})[["id", "market_id"]], on="id").merge(X[X.grp == "B"][["market_id", "question", "t0_v", "t_news_utc", "main", "storyA"]], on="market_id")
    a["t_audit"] = pd.to_datetime(a.t_audit_utc, utc=True, format="ISO8601"); a["counted"] = a.quality.isin(["exact", "upper_bound"]); a["same_news"] = ~a.id.isin(SAME); a["audit_minus_window_end_min"] = ((a.t_audit - a.t0_v).dt.total_seconds() / 60 + 120).round(); a["audit_minus_news_min"] = ((a.t_audit - a.t_news_utc).dt.total_seconds() / 60).round()
    a["error"] = a.counted & a.same_news & (a.audit_minus_window_end_min < 0); a["comment"] = a.id.map(SAME).fillna(""); a[["id", "question", "quality", "counted", "same_news", "audit_minus_window_end_min", "audit_minus_news_min", "error", "main", "storyA", "comment", "notes"]].to_csv(TAB / "stage2_audit_result.csv", index=False)
    log.info("audit\n%s\ncounted %d, same news %d, errors %d", a[["id", "quality", "counted", "same_news", "audit_minus_window_end_min", "audit_minus_news_min", "error", "main", "storyA"]].to_string(), a.counted.sum(), (a.counted & a.same_news).sum(), a.error.sum())
    M = X[X.main]; assert not M.storyA.any() and not M.market_id.isin(["1180303", "916732", "661699"]).any(); log.info("Khamenei / set A stories in main: 0 of %d", len(M))
    base = [("H0", {}), ("weak25", dict(rs=.25)), ("leak10 20k", dict(usd=20e3, share=.10)), ("leak10 20k + weak25", dict(usd=20e3, share=.10, rs=.25)), ("leak15 20k", dict(usd=20e3, share=.15)), ("leak20 20k", dict(usd=20e3, share=.20)), ("leak5 20k", dict(usd=20e3, share=.05)), ("weak10", dict(rs=.10)), ("weak45", dict(rs=.45))]
    J = [((dict(kw, seed=i), (s, None, 0)), (s, n)) for s in ("main", "all219") for i, (n, kw) in enumerate(base)]; B = [(0, 50), (50, 200), (200, 1000), (1000, 10000), (10000, 1e12)]
    J += [((dict(usd=u, share=.10, ns=4000, seed=50 + k), ("all219", b, k)), ("vol", (b, u))) for k, b in enumerate(B) for u in (5e3, 20e3, 100e3)]; J += [((dict(ns=4000, seed=70 + k), ("all219", b, k)), ("vol", (b, 0))) for k, b in enumerate(B)]
    with ProcessPoolExecutor(4) as ex: R = dict(zip([k for _, k in J], ex.map(job, [j for j, _ in J])))
    rows = []
    for s in ("main", "all219"):
        for v in ("e", "mid", "rank"):
            nom, strict = (np.quantile(R[(s, n)][v][0], .95) for n in ("H0", "weak25")); d = dict(set=s, test={"e": "tail p_e", "mid": "tail p_mid", "rank": "mean rank"}[v], crit_nominal=nom, crit_strict=strict)
            for n, _ in base: t = R[(s, n)][v][0]; d[f"{n} | nom"] = (t > nom).mean(); d[f"{n} | strict"] = (t > strict).mean()
            rows.append(d)
    T = pd.DataFrame(rows); T.to_csv(TAB / "stage2_critical.csv", index=False); log.info("critical values and rejection rates\n%s", T.round(3).T.to_string()); rows = []
    import step_04_power as P; mv = np.array([e["vol"].mean() for e in P.G[0]["all219"]]); mm = np.array([e["vol"].mean() for e in P.G[0]["main"]])
    for b in B:
        nom = np.quantile(R[("vol", (b, 0))]["e"][0], .95); rows.append(dict(vol24_from=b[0], vol24_to=b[1], events_219=int(((mv >= b[0]) & (mv < b[1])).sum()), events_main=int(((mm >= b[0]) & (mm < b[1])).sum()), **{f"power_{int(u / 1e3)}k": (R[("vol", (b, u))]["e"][0] > nom).mean() for u in (5e3, 20e3, 100e3)}, **{f"hit_{int(u / 1e3)}k": None for u in ()}))
    T = pd.DataFrame(rows); T.to_csv(TAB / "stage2_power_volume.csv", index=False); log.info("power of the tail test (110 events drawn from one volume class, leak in 10%%)\n%s", T.round(3).to_string())
    from step_03_exchange import midp
    W = pd.read_parquet(INT / "windows.parquet"); W = W[(W.off == -420) & W.uid.str[0].isin(["A", "C"])]; r = []
    for u, v in W.groupby("uid"):
        e, q = v[v.k == 0].iloc[0], v[v.k > 0]
        if len(q) >= 10: r.append(dict(set=u[0], uid=u, **{s: midp(e[s], q[s].values) for s in ("ffi", "nfw", "nfw_net")}, ffi_x=e.ffi, nfw_x=e.nfw, nfw_no=e.nfw_no))
    r = pd.DataFrame(r); r.to_csv(TAB / "stage2_falsification_group.csv", index=False); log.info("falsification [+1h, +7h], mid-p\n%s", r.round(3).to_string())


if __name__ == "__main__": main()
