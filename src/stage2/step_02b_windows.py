"""Stage 2, step 2b (decision #73): statistics for event and placebo windows. Event rows of set B are stored, never printed.
Output: data/interim/stage2/windows.parquet (k = 0 event window, k >= 1 placebo, days = days before the event window end)."""
from __future__ import annotations
import re
import numpy as np, pandas as pd
import step_01b_jump as JB
from step_01_events import INT, PROC, ROOT, MINPL, CASES, log
O = INT / "flows"; ep = JB.ep
ACL = (596, 598, 599, 553, 458, 462)  # story clusters of set A, decision #73
CFG = [(24, 120), (24, 60), (24, 240), (1, 120), (6, 120), (72, 120)]


class Flow:
    """cumulative minute sums per market; w(mid, a, b) = sums over minutes [a, b) (epoch minutes)."""
    COL = ["vol", "fnet", "fgross", "ofi", "ofi_old", "n"]
    def __init__(s, ids):
        import duckdb
        db = duckdb.connect(); db.execute("SET TimeZone='UTC'; SET threads=6"); db.register("k", pd.DataFrame({"market_id": list(ids)}))
        d = db.sql(f"select market_id, (epoch(mi) / 60)::bigint t, vw, {', '.join(s.COL)} from '{O}/min/*.parquet' semi join k using (market_id) order by 1, 2").df()
        s.d = {}; mid = d.market_id.values; cut = np.flatnonzero(np.r_[True, mid[1:] != mid[:-1], True]); t = d.t.values; X = d[s.COL].values.astype(float); vw = d.vw.values
        for a, b in zip(cut[:-1], cut[1:]): s.d[mid[a]] = (t[a:b], np.vstack([np.zeros(len(s.COL)), np.cumsum(X[a:b], 0)]), vw[a:b])
    def w(s, i, a, b):
        t, C, _ = s.d[i]; return C[np.searchsorted(t, b)] - C[np.searchsorted(t, a)]
    def p(s, i, a):
        t, _, v = s.d[i]; j = np.searchsorted(t, a) - 1; return v[j] if j >= 0 else np.nan


def blocks(E):
    """minutes of other jumps (same market / event_id) and of known events on the same topic, as in step 1b."""
    m = pd.read_parquet(INT / "candidates.parquet").set_index("market_id"); ev = m[m.event_id.isin(set(E.event_id))]
    b = pd.concat([pd.read_parquet(f) for f in sorted((INT / "bars").glob("*.parquet"))]); b["mi"] = pd.to_datetime(b.mi, utc=True); b = b[b.market_id.isin(ev.index)].sort_values(["market_id", "mi"]); J = {}
    for i, g in b.groupby("market_id"):
        r = JB.grid(g, m.close_ts[i]); J[i] = [] if r is None else [r[0] + int(k[0]) for k in JB.jumps(r[1], r[2], .20)]
    ser = {e: [j for i in x for j in J.get(i, [])] for e, x in ev.groupby("event_id").groups.items()}
    kn = pd.read_csv(ROOT / "data/raw/events.csv"); kn = kn[kn.t_first_public_utc.notna()]; kt = {k: [ep(t) for t in kn[kn.event_id.str.contains(r)].t_first_public_utc] for k, r in (("iran", "iran|us_strike"), ("maduro|venezuela", "maduro"))}
    out = []
    for r in E.itertuples():
        on = ep(r.t0_jump); bl = {x for x in ser.get(r.event_id, []) + J.get(r.market_id, []) if abs(x - on) > 360}
        for k, v in kt.items():
            if re.search(k, r.question, re.I): bl |= {x for x in v if abs(x - on) > 360}
        out.append(bl)
    return out


def events():
    y = pd.read_parquet(PROC / "stage2_events_verified.parquet").assign(grp="B"); E = pd.read_parquet(PROC / "stage2_events_jump.parquet")
    a = E[E.set == "A"].assign(grp="A"); a["t0_v"] = a.t0; k = E[(E.set == "C") & E.t0_jump.notna()].assign(grp="C"); k["t0_v"] = k.t0_jump
    X = pd.concat([y, a, k], ignore_index=True); X["storyA"] = (X.grp == "B") & X.jcluster.isin(ACL); X["uid"] = X.grp + "_" + X.market_id.astype(str)
    X["main"] = (X.grp == "B") & (X.verified == True) & ~X.storyA & (X.v_n24_120 >= MINPL); return X


def main():
    X = events(); F = Flow(set(X.market_id)); bl = blocks(X); import duckdb; db = duckdb.connect(); db.execute("SET TimeZone='UTC'")
    L = db.sql(f"select market_id, epoch(ts) / 60 t, hash(wallet) h, s, u, py, fresh from '{O}/legs/*.parquet' order by market_id, t, h, s desc, u").df()
    L["first"] = ~L.duplicated(["market_id", "h"]); G = {i: g for i, g in L.groupby("market_id")}; rows = []
    G = {i: (g.t.values, g.h.values, g.s.values, g.u.values, g.py.values, g.fresh.values.astype(bool), g["first"].values) for i, g in G.items()}
    for r, b in zip(X.itertuples(), bl):
        for anc, t0 in (("v", r.t0_v), ("j", r.t0_jump)):
            if pd.isna(t0) or (anc == "j" and r.grp != "B"): continue
            for w, off in CFG + [(6, -420)]:
                e0 = ep(t0) - off
                # falsification window [+1h, +7h] is compared with the 6-hour placebos of the ordinary window
                ends = [e0] + JB.placebo_ends(ep(r.open_ts), ep(t0) - max(off, 120), w, b); g = G.get(r.market_id)
                for k, e in enumerate(ends):
                    a = e - w * 60; v = F.w(r.market_id, a, e); d = dict(uid=r.uid, anc=anc, w=w, off=off, k=k, end=e, days=(e0 - e) / 1440, **dict(zip(F.COL, v)), vol7=F.w(r.market_id, a - 7 * 1440, a)[0], p0=F.p(r.market_id, a), p1=F.p(r.market_id, e))
                    i, j = np.searchsorted(g[0], [a, e]); h, s, u, py, fr, fi = (z[i:j] for z in g[1:]); q = s > 0
                    d["nfw"] = int((fr & fi & q).sum()); d["nfw_no"] = int((fr & fi & ~q).sum()); z = q & fr & (py <= .35)
                    if q.any(): tot = np.bincount(np.unique(h[q], return_inverse=True)[1], u[q]); d["top5"] = np.sort(tot)[-5:].sum() / tot.sum()
                    else: d["top5"] = 0.
                    tot = np.bincount(np.unique(h[z], return_inverse=True)[1], u[z]) if z.any() else np.zeros(1); d["long"] = tot[tot >= 1000].sum(); rows.append(d)
    R = pd.DataFrame(rows); R["ffi"] = np.where(R.vol > 0, R.fnet / R.vol.replace(0, np.nan), 0.); R["ofi_rel"] = np.where(R.vol > 0, R.ofi / R.vol.replace(0, np.nan), 0.); R["dp"] = R.p1 - R.p0; R["nfw_net"] = R.nfw - R.nfw_no
    R.to_parquet(INT / "windows.parquet", index=False); X.to_parquet(INT / "events_step2.parquet", index=False)
    n = R[(R.anc == "v") & (R.w == 24) & (R.off == 120)].groupby("uid").k.max(); B = X[X.grp == "B"]
    assert (B.set_index("uid").v_n24_120 == n[B.uid]).all(); log.info("windows %d; placebo counts match step 1g; main events %d, clusters %d; verified with A stories %d, clusters %d", len(R), X.main.sum(), X[X.main].jcluster.nunique(),
        (B.verified & (B.v_n24_120 >= MINPL)).sum(), B[B.verified & (B.v_n24_120 >= MINPL)].jcluster.nunique())
    # consistency: legs and minute aggregates give the same fresh net flow (placebos only)
    i = X.uid[X.main].iloc[0]; r = R[(R.uid == i) & (R.anc == "v") & (R.w == 24) & (R.off == 120) & (R.k == 2)].iloc[0]; g = G[i[2:]]; q = (g[0] >= r.end - 1440) & (g[0] < r.end); log.info("legs vs minutes: %.4f %.4f", (g[2] * g[3] * g[5])[q].sum(), r.fnet)


if __name__ == "__main__": main()
