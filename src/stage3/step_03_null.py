"""Stage 3, step 3-4 (decision #80): Orca counts under random outcomes. Real bets, prices, market and topic counts; only outcomes change.
Laws: J one outcome per market (q = mean implied P(YES) of its longshots), negRisk one winner or none, other markets of an event comonotone;
J1 q from the first longshot; I like J but non-negRisk markets independent; M exact marginal per bet, one U per event.
Outputs: reports/tables/orca_null{,_checks}.csv, data/interim/stage3/null_draws.parquet"""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stage1"))
import numpy as np, pandas as pd
from numba import njit
from common import ROOT, cfg, con, logger
c = cfg(); log = logger("stage3_step03"); D = ROOT / "data/interim/stage3"; TAB = ROOT / c["paths"]["tables"]; R = 1000
var = (D / "main_variant.txt").read_text(); BINS = ["all", "1", "2", "3-5", "6+"]

@njit(cache=True)
def sim(law, seed, R, ev_start, q, nr, bm, tok, p, be, wal, W, elig, mil, nall, nmil):
    np.random.seed(seed); E = ev_start.size - 1; ym = np.zeros(q.size, np.bool_); u = np.zeros(E)
    out = np.zeros((R, 2, 5)); wins = np.zeros((R, 2))
    for r in range(R):
        for e in range(E):
            a, b = ev_start[e], ev_start[e + 1]; u[e] = np.random.random()
            if law == 3: continue
            if nr[a] and b - a > 1:
                s = 0.0
                for m in range(a, b): s += q[m]
                x = u[e] * max(1.0, s); cum = 0.0; w = -1
                for m in range(a, b):
                    cum += q[m]
                    if x < cum: w = m; break
                for m in range(a, b): ym[m] = m == w
            else:
                for m in range(a, b): ym[m] = (u[e] if law == 0 else np.random.random()) < q[m]
        k = np.zeros(W); km = np.zeros(W)
        for i in range(bm.size):
            if law == 3: y = u[be[i]] < p[i] if tok[i] == 1 else u[be[i]] > 1 - p[i]
            else: y = ym[bm[i]] == (tok[i] == 1)
            if y:
                k[wal[i]] += 1; wins[r, 0] += 1
                if mil[i]: km[wal[i]] += 1; wins[r, 1] += 1
        count(k, nall, elig, out[r, 0]); count(km, nmil, elig, out[r, 1])
    return out, wins

@njit(cache=True)
def count(k, n, elig, o):
    for w in range(k.size):
        if elig[w] and n[w] > 0 and k[w] >= 0.75 * n[w]:
            o[0] += 1; o[1 if n[w] == 1 else 2 if n[w] == 2 else 3 if n[w] <= 5 else 4] += 1

def run_sample(d, wmk, u, R=R):
    """d: bets with outcomes; wmk: all wallet x market rows of the sample; u: label. Returns (rows, checks, draws)."""
    rows, chk, draws = [], [], []
    d = d.sort_values(["hr", "wallet", "market_id", "tok"], kind="stable").reset_index(drop=True); assert d.win.notna().all()
    g = wmk.groupby("wallet"); wal, wn = pd.factorize(d.wallet); W = len(wn)
    elig = ((g.market_id.nunique().reindex(wn) <= 100) & (g.topic9.nunique().reindex(wn) <= 2)).values
    mil = d.mil.values; nall = np.bincount(wal, minlength=W); nmil = np.bincount(wal, mil, W).astype(np.int64)
    real = np.zeros((2, 5)); w = d.win.values
    count(np.bincount(wal, w, W), nall, elig, real[0]); count(np.bincount(wal, w * mil, W), nmil, elig, real[1])
    ne = np.zeros((2, 5))
    count(nall.astype(float), nall, elig, ne[0]); count(nmil.astype(float), nmil, elig, ne[1])  # all eligible wallets
    d["evn"] = d.event_id.fillna("m" + d.market_id) + "|" + d.neg_risk.fillna(0).astype(int).astype(str)
    mk = d.groupby("market_id").evn.first().reset_index().sort_values(["evn", "market_id"]).reset_index(drop=True)
    ei = pd.factorize(mk.evn)[0]; est = np.r_[0, np.flatnonzero(np.diff(ei)) + 1, len(mk)]
    pos = pd.Series(mk.index, index=mk.market_id); bm = pos.loc[d.market_id].values; be = ei[bm]; nr = mk.evn.str.endswith("|1").values
    for h in ("raw", "cal"):
        p = d.p.values if h == "raw" else np.clip(d.p_cal.values, 1e-4, 1 - 1e-4); imp = np.where(d.tok == 1, p, 1 - p)
        qm = pd.Series(imp).groupby(bm).mean().values; qf = pd.Series(imp).groupby(bm).first().values
        for i, law in enumerate(("J", "J1", "I", "M")):
            q = qf if law == "J1" else qm; code = {"J": 0, "J1": 0, "I": 1, "M": 3}[law]
            o, wi = sim(code, c["seed"] + 800 + i, R, est, q, nr, bm, d.tok.values.astype(np.int64), p, be, wal, W, elig, mil, nall, nmil)
            s = np.add.reduceat(q, est[:-1]); multi = nr[est[:-1]] & (np.diff(est) > 1)
            chk.append({"universe": u, "h0": h, "law": law, "sum_p": p.sum(), "mean_wins": wi[:, 0].mean(), "real_wins": w.sum(), "sum_p_mil": p[mil].sum(),
                        "mean_wins_mil": wi[:, 1].mean(), "real_wins_mil": w[mil].sum(), "negrisk_events": int(multi.sum()), "negrisk_sumq_gt1": int((multi & (s > 1)).sum())})
            for a, sc in enumerate(("all", "military")):
                for j, bn in enumerate(BINS):
                    x = o[:, a, j]; lo, hi = np.percentile(x, [2.5, 97.5])
                    rows.append({"universe": u, "h0": h, "law": law, "set": sc, "longshots": bn, "eligible_wallets": int(ne[a, j]), "real": int(real[a, j]), "null_mean": x.mean(),
                                 "null_lo": lo, "null_hi": hi, "share_runs_ge_real": (x >= real[a, j]).mean(), "null_to_real": x.mean() / real[a, j] if real[a, j] else np.nan})
            draws.append(pd.DataFrame({"universe": u, "h0": h, "law": law, "run": range(R), "orca": o[:, 0, 0], "orca_mil": o[:, 1, 0]}))
    return rows, chk, draws

if __name__ == "__main__":
    B = pd.read_parquet(D / "bets.parquet"); B = B[B["var"] == var]; wm = pd.read_parquet(D / "wallet_markets.parquet")
    rows, chk, draws = [], [], []
    for u in ("u1", "u2"):
        for acc, new in zip((rows, chk, draws), run_sample(B[B[u]], wm[wm[u]], u)): acc.extend(new)
    t = pd.DataFrame(rows); t.to_csv(TAB / "orca_null.csv", index=False); k = pd.DataFrame(chk); k.to_csv(TAB / "orca_null_checks.csv", index=False)
    pd.concat(draws).to_parquet(D / "null_draws.parquet", index=False)
    log.info("checks:\n%s", k.round(0).to_string()); log.info("J, main:\n%s", t[t.law == "J"].round(3).to_string())
    log.info("laws, totals:\n%s", t[(t.longshots == "all") & (t.law != "J")].round(3).to_string())
