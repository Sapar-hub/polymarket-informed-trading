"""Stage 2, step 0: stop-loss p-values (p_cx) for the stage-1 wallet findings (decision #67, pre-registered before running).

p_cx = min_{k<s} E[(S* - k)+] / (s - k), S* = comonotone coupling of all bets inside an event, events independent; an upper bound of
P(S >= s) for ANY within-event dependence and any marginals P(win_i) <= p_i. Computed for the stake and the count statistic, then ACAT.
Outputs: reports/tables/wallet_pcx_{counts,wallets}.csv (hashed addresses).
"""
from __future__ import annotations
import sys
sys.argv = sys.argv[:1] + ["real"]
import numpy as np, pandas as pd
from numba import njit, prange
import step_05_tests as T
from common import hash_addr, logger
import tests_lib as TL, mt_lib as MT

log = logger("stage1_step05l"); Q = 0.05; H = "max"; BINS = 1 << 16; TRIM = 1e-40


@njit(cache=True)
def _stoploss(pmf, lo, top, ms):
    """min over grid m < ms of E[(K - m)+] / (ms - m), K on 0..top."""
    if ms <= 0.0: return 1.0
    best = 1.0; A = 0.0; B = 0.0  # A = P(K > m), B = E[K 1{K > m}]
    mmax = int(np.ceil(ms)) - 1
    for m in range(top, -1, -1):
        if m <= mmax:
            r = (B - m * A) / (ms - m)
            if r < best: best = r
        if m >= lo: A += pmf[m]; B += m * pmf[m]
    return max(best, 0.0)


@njit(cache=True)
def _pcx_one(g0, g1, gstart, aprob, aval, s, delta, bins):
    """delta > 0: fixed (integer) grid; delta = 0: grid of `bins` cells over the span. Mass is split between neighbours, mean preserved."""
    ng = g1 - g0; mn = np.zeros(ng); base = 0.0; span = 0.0
    for g in range(g0, g1):
        o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1; a = 1e300; b = -1e300
        for j in range(na):
            if aprob[o + j] > 0.0: a = min(a, aval[o + j]); b = max(b, aval[o + j])
        mn[g - g0] = a; base += a; span += b - a
    if span <= 0.0: return 1.0
    if delta <= 0.0: delta = span / bins
    size = int(span / delta) + 2 * ng + 3
    pmf = np.zeros(size); new = np.zeros(size); pmf[0] = 1.0; top = 0; lo = 0  # support lo..top, cells < TRIM cut
    for g in range(g0, g1):
        o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1; kmax = 0
        for j in range(na):
            if aprob[o + j] > 0.0: kmax = max(kmax, int(np.floor((aval[o + j] - mn[g - g0]) / delta + 1e-9)) + 1)
        new[lo:top + kmax + 1] = 0.0
        for j in range(na):
            pr = aprob[o + j]
            if pr <= 0.0: continue
            x = (aval[o + j] - mn[g - g0]) / delta; k = int(np.floor(x + 1e-9)); f = max(0.0, x - k)
            if f < 1e-9: f = 0.0
            for i in range(lo, top + 1): new[i + k] += pmf[i] * pr * (1.0 - f)
            if f > 0.0:
                for i in range(lo, top + 1): new[i + k + 1] += pmf[i] * pr * f
        pmf, new = new, pmf; top += kmax
        while top > lo and pmf[top] < TRIM: pmf[top] = 0.0; top -= 1
        while lo < top and pmf[lo] < TRIM: pmf[lo] = 0.0; lo += 1
    return max(_stoploss(pmf, lo, top, (s - base) / delta), 1e-30)  # floor far above the total trimmed mass


@njit(parallel=True, cache=True)
def pcx_wallets(wstart, gstart, aprob, avs, avn, s_obs, n_obs, bins):
    W = wstart.size - 1; ps = np.ones(W); pn = np.ones(W)
    for w in prange(W):
        ps[w] = _pcx_one(wstart[w], wstart[w + 1], gstart, aprob, avs, s_obs[w], 0.0, bins)
        pn[w] = _pcx_one(wstart[w], wstart[w + 1], gstart, aprob, avn, n_obs[w], 1.0, bins)
    return ps, pn


def selfcheck():
    """negRisk counterexample of #65 (true tail 0.9): p_cx must be >= 0.9; and a fine-grid comparison on random groups."""
    p = np.full(3, .3); gs = np.array([0, 3]); ap, av, _ = TL.build_atoms(gs, p, np.full(3, 1000.), np.ones(3, np.int8), np.zeros(1, np.int8))
    r = _pcx_one(0, 1, gs, ap, av, 100., 0., BINS); log.info("selfcheck: counterexample p_cx %.3f (true 0.9)", r); assert r >= .9
    rng = np.random.default_rng(1)
    for _ in range(20):
        sz = rng.integers(1, 4, 7); gs = np.r_[0, np.cumsum(sz)].astype(np.int64); n = gs[-1]; p = rng.uniform(.05, .9, n); w = rng.lognormal(5, 1, n)
        ap, av, _ = TL.build_atoms(gs, p, w, np.ones(n, np.int8), np.zeros(7, np.int8))
        s = rng.uniform(.3, .9) * (w * (1 - p)).sum(); v = np.zeros(1); q = np.ones(1)
        for g in range(7):
            o = gs[g] + g; m = sz[g] + 1; v = (v[:, None] + av[o:o + m]).ravel(); q = (q[:, None] * ap[o:o + m]).ravel()
        k = v[v < s - 1e-9]; ex = min(1., min((q * np.maximum(v - kk, 0)).sum() / (s - kk) for kk in np.unique(k)))
        r = _pcx_one(0, 7, gs, ap, av, s, 0., BINS)
        assert ex * (1 - 1e-6) <= r <= ex * 1.02 + 1e-12, (ex, r)
        assert r >= q[v >= s].sum() * (1 - 1e-9)
    log.info("selfcheck: lattice stop-loss matches full enumeration on 20 random wallets")


def main():
    selfcheck()
    W, F, _ = T.load_run("real", (H,)); F = F[H]
    W["wallet"] = W.wallet.astype(str); W["i"] = np.arange(len(W))
    sel = []; thr = {}
    for fam in ("main", "cshort"):
        x = W[W.fam == fam].reset_index(drop=True); r = T.procedures_wallets(x, F, H, Q, tests=("acat",))[("acat", "DBH")]
        thr[fam] = x.p_acat_max[r].max(); s = x[x.p_acat_max <= 100 * thr[fam]]; sel.append(s)
        log.info("%s: DBH 5%% findings %d, threshold %.3g, wallets with p <= 100x: %d (multi-bet events: %d)", fam, r.sum(), thr[fam], len(s),
                 (s.n_multi_events > 0).sum())
    S = pd.concat(sel); res = []
    for b in range(T.NB):
        d = T.eligible(T.load_part(b, S.wid.unique()))
        d = d.merge(S[["fam", "wid"]], on=["fam", "wid"]).sort_values(["fam", "wid", "event_id", "market_id"]).reset_index(drop=True)
        if d.empty: continue
        gs, ws, wf = T.structure(d); p = T.h0_prob(d, H); st = d.stake.values.astype(float); y = d.y.values.astype(float); n = len(d)
        bw = np.repeat(np.arange(ws.size - 1), np.diff(np.append(wf, n))); z = np.zeros(gs.size - 1, np.int8); tok = d.tok.values.astype(np.int8)
        ap, avs, _ = TL.build_atoms(gs, p, st, tok, z); _, avn, _ = TL.build_atoms(gs, p, np.ones(n), tok, z)
        so = np.bincount(bw, st * (y - p)); no = np.bincount(bw, y - p)
        ps, pn = pcx_wallets(ws, gs, ap, avs, avn, so - 1e-9 * (np.abs(so) + 1), no - 1e-9, BINS)
        res.append(pd.DataFrame({"fam": d.fam.values[wf], "wid": d.wid.values[wf], "p_cx_s": ps, "p_cx_n": pn, "S_check": so}))
        log.info("bucket %d: %d wallets, %d bets", b, len(ps), n)
    R = pd.concat(res); R["p_cx"] = TL.acat_vec(np.minimum(R.p_cx_s.values, 1.), np.minimum(R.p_cx_n.values, 1.))
    S = S.merge(R, on=["fam", "wid"], how="left"); assert S.p_cx.notna().all()
    rel = (S.S_check - S.S_s_max).abs() / (S.stake + 1); log.info("statistic reproduced: max rel diff %.2g", rel.max()); assert rel.max() < 1e-6
    lo = S.p_cx < S.p_acat_max * .999; log.info("p_cx below stage-1 p: %d wallets (stage-1 lattice rounds up)", lo.sum())
    W = W.merge(S[["fam", "wid", "p_cx", "p_cx_s", "p_cx_n"]], on=["fam", "wid"], how="left").sort_values("i").reset_index(drop=True)
    multi = (W.n_multi_events > 0).values
    W["p_strict"] = W.p_cx.fillna(W.p_acat_max); W["p_mixed"] = np.where(multi, W.p_strict, W.p_acat_max)
    rows = []
    for fam in ("main", "cshort"):
        for mm in ("all", "ex_mm"):
            x = W[(W.fam == fam) & ((mm == "all") | ~W.mm)]; m = (x.n_multi_events > 0).values
            for var, col, exact in (("stage1", "p_acat_max", x.frow_max >= 0), ("strict", "p_strict", (x.frow_max >= 0) & ~m),
                                    ("mixed", "p_mixed", (x.frow_max >= 0) & ~m)):
                p = x[col].values; ex = np.flatnonzero(exact.values); G = F[x.frow_max.values[ex]]
                rr = {"DBH": MT.dbh_su_grid(p, ex, G, T.GRID, Q), "BH": MT.bh(p, Q), "Bonferroni": p <= Q / len(p)}; del G
                rows.append({"family": fam, "mm": mm, "variant": var, "n_wallets": len(x), **{k: int(v.sum()) for k, v in rr.items()},
                             "DBH_single_bet_events": int((rr["DBH"] & ~m).sum()), "DBH_multi_bet_events": int((rr["DBH"] & m).sum()),
                             "DBH_threshold": p[rr["DBH"]].max() if rr["DBH"].any() else np.nan})
                if mm == "all": W.loc[x.index, f"dbh_{var}"] = rr["DBH"]
                log.info("%s", rows[-1])
    out = pd.DataFrame(rows); out.to_csv(T.TAB / "wallet_pcx_counts.csv", index=False)
    k = W[W.p_cx.notna()].copy(); k["addr_hash"] = k.wallet.map(hash_addr)
    k[["addr_hash", "fam", "mm", "n_bets", "n_events", "n_multi_events", "stake", "wins", "p_ev_s_max", "p_ev_n_max", "p_acat_max", "p_cx_s", "p_cx_n",
       "p_cx", "dbh_stage1", "dbh_strict", "dbh_mixed"]].sort_values(["fam", "p_acat_max"]).to_csv(T.TAB / "wallet_pcx_wallets.csv", index=False)
    f = k[(k.dbh_stage1 == True)]
    log.info("ratio p_cx/p on stage-1 findings:\n%s", (f.p_cx / f.p_acat_max).groupby([f.fam, f.n_multi_events > 0]).describe().to_string())
    log.info("result\n%s", out.to_string())


main()
