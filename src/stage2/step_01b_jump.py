"""Stage 2, step 1b: price-jump anchor t0_jump (decision #69). Prices only, no flows.
Outputs: data/processed/stage2_events_jump.parquet, reports/tables/stage2_jump_{events,counts,anchor_A}.csv, stage2_anchor_order.csv"""
from __future__ import annotations
import sys
import numpy as np, pandas as pd
from numba import njit
import step_01_events as S
from step_01_events import INT, PROC, TAB, H, MINPL, ROOT, c, log

THR = (0.20, 0.15, 0.30); DAY = 1440


@njit(cache=True)
def jumps(P, traded, thr):
    """all non-overlapping jumps on a forward-filled minute grid. Rows: onset, u, size, gap (minutes between trades around the onset)."""
    n = P.size; out = []; u = 1
    while u < n:
        lo = max(0, u - 60); m = P[lo:u].min()
        if P[u] - m < thr: u += 1; continue
        t = lo
        for k in range(u - 1, lo - 1, -1):
            if P[k] == m: t = k; break
        hi = min(n, u + 1 + 360)
        if hi - u - 1 < 10: u += 1; continue
        after = np.median(P[u + 1:hi]); before = np.median(P[max(0, t - 60):t + 1])
        if after < m + .75 * thr or after < before + .75 * thr: u += 1; continue
        # peak of this rise: largest P(v) - min over the 60 minutes before v, while v stays within 60 minutes of u
        best = P[u] - m; bu = u; bm = m
        for v in range(u + 1, min(n, u + 61)):
            mv = P[max(0, v - 60):v].min()
            if P[v] - mv > best: best = P[v] - mv; bu = v; bm = mv
        on = max(0, bu - 60)
        for k in range(bu - 1, max(0, bu - 60) - 1, -1):
            if P[k] <= bm + .1 * best: on = k; break
        a = on
        while a > 0 and not traded[a]: a -= 1
        b = on + 1
        while b < n - 1 and not traded[b]: b += 1
        out.append((float(on), float(bu), best, float(b - a))); u = bu + 60
    return out


def grid(g, close):
    g = g[g.mi <= close]
    if len(g) < 2: return None
    t = g.mi.values.astype("datetime64[m]").astype(np.int64); n = int(t[-1] - t[0]) + 1
    idx = np.zeros(n, np.int64); idx[t - t[0]] = np.arange(len(t)); np.maximum.accumulate(idx, out=idx)
    tr = np.zeros(n, bool); tr[t - t[0]] = True
    return t[0], g.vw.values[idx].astype(float), tr


def placebo_ends(open_ts, end, w, block):
    """ends (epoch min) of admissible placebo windows of w hours; block = jump minutes whose +-24 h must not intersect the window."""
    step = 3 * DAY if w == 72 else DAY; k = int(np.ceil(max(48, w) * 60 / step)); r = []
    while end - k * step - w * 60 >= open_ts + DAY:
        e = end - k * step
        if not any(e - w * 60 < j + DAY and e > j - DAY for j in block): r.append(e)
        k += 1
    return r


ep = lambda t: int(pd.Timestamp(t).timestamp() // 60)
ts = lambda x: pd.Timestamp(int(x) * 60, unit="s", tz="UTC")


def main():
    m = pd.read_parquet(INT / "candidates.parquet").set_index("market_id"); E = pd.read_parquet(PROC / "stage2_events.parquet")
    b = pd.concat([pd.read_parquet(f) for f in sorted((INT / "bars").glob("*.parquet"))]); b["mi"] = pd.to_datetime(b.mi, utc=True)
    b = b[b.market_id.isin(m.index)].sort_values(["market_id", "mi"]); J = {}; GR = {}
    for i, g in b.groupby("market_id"):
        r = grid(g, m.close_ts[i])
        if r is None: continue
        GR[i] = r; J[i] = {th: [(r[0] + int(o), r[0] + int(u), s, int(gp)) for o, u, s, gp in jumps(r[1], r[2], th)] for th in THR}
    ser = {e: [j[0] for i in x for j in J.get(i, {}).get(.20, [])] for e, x in m.groupby("event_id").groups.items()}
    known = pd.read_csv(ROOT / "data/raw/events.csv"); known = known[known.t_first_public_utc.notna()]
    kt = {k: [ep(t) for t in known[known.event_id.str.contains(r)].t_first_public_utc] for k, r in (("iran", "iran|us_strike"), ("maduro|venezuela", "maduro"))}
    rows = []
    for r in E.itertuples():
        d = r._asdict(); d.pop("Index")
        for th in THR:
            sfx = "" if th == .20 else f"_{int(th * 100)}"; js = J.get(r.market_id, {}).get(th, [])
            if not js: d.update({f"t0_jump{sfx}": pd.NaT, f"jump_size{sfx}": np.nan, f"n6{sfx}": 0}); continue
            on, u, s, gp = max(js, key=lambda j: j[2])
            blk = {x for x in ser[r.event_id] + [j[0] for j in J[r.market_id][.20]] if abs(x - on) > 360}
            for k, v in kt.items():
                if pd.Series([r.question]).str.contains(k, case=False, regex=True)[0]: blk |= {x for x in v if abs(x - on) > 360}
            n6 = len(placebo_ends(ep(r.open_ts), on - 60, 6, blk)); d.update({f"t0_jump{sfx}": ts(on), f"jump_size{sfx}": s, f"n6{sfx}": n6})
            if th == .20:
                g = GR[r.market_id]; k = on - 60 - g[0]
                d.update(n_jumps=len(js), gap_min=gp, stale=gp > 60, rise_min=u - on, p_onset=g[1][on - g[0]], p_end_j=g[1][k] if k >= 0 else np.nan,
                         **{f"n{w}": len(placebo_ends(ep(r.open_ts), on - 60, w, blk)) for w in (1, 24, 72)})
        rows.append(d)
    X = pd.DataFrame(rows); X["proxy_lag_h"] = (X.t0_proxy - X.t0_jump) / H; X["jcluster"] = -1; k = 0
    for _, x in X[(X.set != "A") & X.t0_jump.notna()].sort_values("t0_jump").groupby(["set", "category"]):
        X.loc[x.index, "jcluster"] = k + (x.t0_jump.diff() > 6 * H).cumsum(); k = X.jcluster.max() + 1
    X.to_parquet(PROC / "stage2_events_jump.parquet", index=False)
    X["grp"] = np.where(X.set == "B", "B-" + X.cls, X.set); core = X[X.grp == "B-core"]
    keep = ["grp", "case", "event_id", "market_id", "question", "category", "t0_jump", "jump_size", "rise_min", "gap_min", "p_onset", "p_end_j", "t0_proxy", "proxy_lag_h", "n_jumps", "n1", "n6", "n24", "n72", "jcluster", "t0_jump_15", "n6_15", "t0_jump_30", "n6_30"]
    X[keep].sort_values(["grp", "t0_jump"]).to_csv(TAB / "stage2_jump_events.csv", index=False)
    cnt = X.groupby("grp").agg(events=("n6", "size"), jump20=("t0_jump", "count"), ge20=("n6", lambda v: (v >= MINPL).sum()), jump15=("t0_jump_15", "count"),
        ge20_15=("n6_15", lambda v: (v >= MINPL).sum()), jump30=("t0_jump_30", "count"), ge20_30=("n6_30", lambda v: (v >= MINPL).sum())).reset_index()
    cnt.to_csv(TAB / "stage2_jump_counts.csv", index=False); log.info("jump counts\n%s", cnt.to_string())
    y = core[core.n6 >= MINPL]; q = lambda s: s.quantile([.1, .25, .5, .75, .9]).round(2).tolist()
    log.info("B-jump: %d events, %d clusters, stale %d; size %s; rise_min %s; p_onset %s; p_end %s; n6 %s; proxy lag h %s; >24h before proxy %d; n24>=20 %d n72>=20 %d; jumps/market %s",
        len(y), y.jcluster.nunique(), y.stale.sum(), q(y.jump_size), q(y.rise_min), q(y.p_onset), q(y.p_end_j), q(y.n6), q(y.proxy_lag_h), (y.proxy_lag_h > 24).sum(), (y.n24 >= 20).sum(), (y.n72 >= 20).sum(), q(y.n_jumps))
    log.info("category %s year %s", y.category.value_counts().to_dict(), y.t0_jump.dt.year.value_counts().to_dict())
    A = X[X.set == "A"].copy(); A["err_min"] = (A.t0_jump - A.t0).dt.total_seconds() / 60; A["err15"] = (A.t0_jump_15 - A.t0).dt.total_seconds() / 60; A["err30"] = (A.t0_jump_30 - A.t0).dt.total_seconds() / 60
    A = A[["case", "question", "t0", "t0_jump", "err_min", "err15", "err30", "jump_size", "p_onset", "n_jumps", "n6"]]; A.to_csv(TAB / "stage2_jump_anchor_A.csv", index=False); log.info("A\n%s", A.to_string())
    for i in A.index: log.info("%s jumps: %s", A.case[i], [(str(ts(j[0]))[:16], round(j[2], 2)) for j in J[X.market_id[i]][.20]])
    o = y.sample(frac=1, random_state=c["seed"]).head(40)[["market_id", "event_id", "question", "category", "t0_jump", "jump_size", "rise_min", "gap_min", "p_onset", "t0_proxy", "proxy_lag_h"]]
    o.to_csv(TAB / "stage2_anchor_order.csv", index=False); log.info("anchor order\n%s", o[["question", "t0_jump", "jump_size", "gap_min", "p_onset", "proxy_lag_h"]].reset_index(drop=True).to_string())


if __name__ == "__main__": main()
