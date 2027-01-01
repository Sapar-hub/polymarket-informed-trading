"""Stage 2, step 5 (decision #73 p.7): nested case-control, matched sets, size and power on pseudo-cases. Coefficients for the real cases are NOT computed here.
Outputs: data/interim/stage2/cc.parquet, reports/tables/stage2_cc_{counts,power}.csv"""
from __future__ import annotations
import numpy as np, pandas as pd
from scipy import stats
import step_01b_jump as JB
from step_01_events import INT, PROC, TAB, END, H, c, log, classify, deadline
from step_02b_windows import Flow
RNG = np.random.default_rng(c["seed"]); ep = JB.ep


def clogit(X, s, y, g, it=30):
    """conditional logit, one case per set (rows sorted by set s = 0..S-1); cluster-robust sandwich by g (per set)."""
    b = np.zeros(X.shape[1]); S = s.max() + 1; xc = X[y]
    for _ in range(it):
        e = X @ b; e -= np.maximum.reduceat(e, np.flatnonzero(np.r_[True, s[1:] != s[:-1]]))[s]; w = np.exp(e); w /= np.bincount(s, w)[s]; mu = np.stack([np.bincount(s, w * X[:, j], S) for j in range(X.shape[1])], 1); U = xc - mu
        I = (X * w[:, None]).T @ X - mu.T @ mu; d = np.linalg.solve(I + 1e-9 * np.eye(len(b)), U.sum(0)); b = b + np.clip(d, -5, 5)
        if abs(d).max() < 1e-7: break
    V = np.linalg.inv(I + 1e-9 * np.eye(len(b))); k = np.unique(g, return_inverse=True)[1]; n = k.max() + 1; R = np.zeros((n, len(b))); np.add.at(R, k, U); return b, np.sqrt(np.diag(V @ (R.T @ R) @ V) * n / (n - 1))


def build():
    m = pd.read_parquet(PROC / "markets_universe_v3.parquet", columns=["market_id", "event_id", "question", "category", "market_type", "start_ts", "close_ts", "planned_end_sii", "first_trade_ts", "n_wallets", "y_v3", "yes_no"]); m = m[m.yes_no & (m.market_type == "deadline_resolved") & (m.n_wallets >= 50)].copy()
    m["cls"] = m.question.map(classify); m = m[m.cls == "core"]; m["first_trade_ts"] = pd.to_datetime(m.first_trade_ts, utc=True); m["open_ts"] = m[["start_ts", "first_trade_ts"]].max(axis=1); m["dl"] = pd.to_datetime([deadline(q, a, b) for q, a, b in zip(m.question, m.open_ts, m.planned_end_sii)], utc=True); m["dl"] = m.dl.fillna(m.planned_end_sii)
    m = m[m.dl.notna() & m.open_ts.notna() & m.close_ts.notna()].set_index("market_id"); F = Flow(m.index); m = m[m.index.isin(F.d)]; J = []; on = {}
    for i, cl in zip(m.index, m.close_ts.map(ep)):
        t, _, v = F.d[i]; k = t <= cl; t, v = t[k], v[k]
        if len(t) < 2: on[i] = np.zeros(0); continue
        n = t[-1] - t[0] + 1; ix = np.zeros(n, np.int64); ix[t - t[0]] = np.arange(len(t)); np.maximum.accumulate(ix, out=ix); tr = np.zeros(n, bool); tr[t - t[0]] = True
        q = JB.jumps(v[ix].astype(float), tr, .20); on[i] = np.array([t[0] + int(z[0]) for z in q]); J += [(i, t[0] + int(z[0]), z[2]) for z in q]
    m["o"] = m.open_ts.map(ep); m["cl"] = m.close_ts.map(ep); m["dm"] = m.dl.map(ep); J = pd.DataFrame(J, columns=["market_id", "on", "size"]).join(m, on="market_id"); f = [("jumps in core deadline markets", J)]
    J["e"] = J.on - 120; J = J[(J.e - 1440 >= J.o) & (J.dm > J.e)]; f.append(("window inside market life", J)); J = J.sort_values(["event_id", "on"]); g = (J.on - J.groupby("event_id").on.shift() > 360).fillna(True) | J.groupby("event_id").on.shift().isna(); J["blk"] = g.cumsum()
    J = J.sort_values("n_wallets", ascending=False).drop_duplicates("blk"); f.append(("one per event_id and 6 h", J)); J = J.sort_values(["category", "on"]); J["cl6"] = ((J.category != J.category.shift()) | (J.on.diff() > 360)).cumsum()
    ev = pd.read_parquet(INT / "events_step2.parquet"); ev = ev[ev.grp == "B"]; A = ev[ev.storyA]; aw = [(ep(t), k) for t, k in zip(A.t0_jump, A.category)]; J["storyA"] = [any(abs(a - o) <= 360 and k == cc for a, k in aw) for o, cc in zip(J.on, J.category)]
    vm = ev[(ev.verified == True) & ~ev.storyA].set_index("market_id").t0_jump.map(ep); J["news"] = [i in vm.index and abs(vm[i] - o) <= 1 for i, o in zip(J.market_id, J.on)]; C = {k: x for k, x in m.groupby("category")}; rows = []
    def cov(i, e):
        v = F.w(i, e - 1440, e); return (v[1] / v[0] if v[0] > 0 else 0., v[4] / v[0] if v[0] > 0 else 0., F.p(i, e) - F.p(i, e - 1440), np.log1p(v[0]), v[0], v[1], v[2])
    for s, r in enumerate(J.itertuples()):
        x = C[r.category]; ok = (x.o <= r.e - 1440) & (x.cl > r.e) & (x.event_id != r.event_id); T = r.dm - r.e; u = x.dm - r.e; ok &= (u >= T / 2) & (u <= 2 * T); p = F.p(r.market_id, r.e); lv = np.log1p(F.w(r.market_id, r.e - 8 * 1440, r.e - 1440)[0]); k = []
        ids = np.array(x.index[ok], dtype=object); RNG.shuffle(ids)
        for i in ids:
            if len(k) == 20: break
            if not abs(F.p(i, r.e) - p) <= .10: continue
            if abs(np.log1p(F.w(i, r.e - 8 * 1440, r.e - 1440)[0]) - lv) > 1: continue
            if ((on[i] >= r.e - 1440) & (on[i] <= r.on + 1440)).any() or np.isnan(F.p(i, r.e - 1440)): continue
            k.append(i)
        if np.isnan(F.p(r.market_id, r.e - 1440)): continue
        rows += [(s, i, i == r.market_id, *cov(i, r.e)) for i in [r.market_id, *k]]
    K = pd.DataFrame(rows, columns=["set", "market_id", "case", "ffi", "ofi", "dp", "lvol", "vol", "fnet", "fgross"]); J["set"] = np.arange(len(J)); K = K.merge(J[["set", "y_v3", "cl6", "storyA", "news", "category"]], on="set"); K["nc"] = K.groupby("set").case.transform("size") - 1; K.to_parquet(INT / "cc.parquet", index=False); return K, f


SAMPLES = ("all jumps", "YES outcome only", "verified news"); GRID = ((0, 0.), (5e3, .05), (5e3, .1), (20e3, .05), (20e3, .1), (20e3, .2), (100e3, .1)); V = ["ffi", "ofi", "dp", "lvol"]


def power(a):
    """size / power of the conditional logit: the case of every matched set is replaced by a random control."""
    nm, z = a; usd, sh = GRID[z]; K = pd.read_parquet(INT / "cc.parquet"); rng = np.random.default_rng([c["seed"], z, SAMPLES.index(nm)]); q = K.nc >= 4
    if nm == "YES outcome only": q &= K.y_v3 == 1
    if nm == "verified news": q &= K.news
    D = K[q & ~K.storyA & ~K.case].sort_values("set"); s = np.unique(D.set.values, return_inverse=True)[1]; st = np.flatnonzero(np.r_[True, s[1:] != s[:-1]]); n = np.bincount(s); g = D.cl6.values[st]; X0 = D[V].values.astype(float); fs = np.nan_to_num(np.where(D.vol > 0, D.fgross / (2 * D.vol.replace(0, np.nan)), 0.)); vol, net = D.vol.values, D.fnet.values; p = []; bb = []
    for _ in range(200 if usd else 400):
        i = st + (rng.random(len(n)) * n).astype(int); y = np.zeros(len(D), bool); y[i] = True; X = X0.copy(); L = i[rng.random(len(i)) < sh]
        X[L, 0] = (net[L] + usd * (1 - fs[L])) / np.maximum(vol[L] + usd, 1e-9); X[L, 1] *= vol[L] / np.maximum(vol[L] + usd, 1e-9); X[L, 3] = np.log1p(vol[L] + usd)
        b, se = clogit(X, s, y, g); p.append(stats.t.sf(b[0] / se[0], len(set(g)) - 1)); bb.append(b[0])
    return [dict(sample=nm, sets=len(n), clusters=len(set(g)), zero_ffi_controls=(X0[:, 0] == 0).mean(), usd=usd, share=sh, power05=np.mean(np.array(p) < .05), mean_b=np.mean(bb))]


def main():
    K, f = build(); s = K[K.case]; T = [dict(step=n, jumps=len(x), YES=int((x.y_v3 == 1).sum()), NO=int((x.y_v3 == 0).sum())) for n, x in f]
    for n, x in (("no story A", s[~s.storyA]), (">= 3 controls (main)", s[~s.storyA & (s.nc >= 3)]), ("with verified news", s[~s.storyA & (s.nc >= 3) & s.news])): T.append(dict(step=n, jumps=len(x), YES=int((x.y_v3 == 1).sum()), NO=int((x.y_v3 == 0).sum()), clusters=x.cl6.nunique(), median_controls=x.nc.median()))
    T = pd.DataFrame(T); T.to_csv(TAB / "stage2_cc_counts.csv", index=False); log.info("case-control\n%s", T.to_string());
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(5) as ex: R = [r for q in ex.map(power, [(n, z) for n in SAMPLES for z in range(len(GRID))]) for r in q]
    R = pd.DataFrame(R); R.to_csv(TAB / "stage2_cc_power.csv", index=False); log.info("clogit on pseudo-cases\n%s", R.round(3).to_string())


if __name__ == "__main__": main()
