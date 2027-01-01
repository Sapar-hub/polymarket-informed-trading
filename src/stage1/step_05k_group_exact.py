"""Stage 1, step 5.6 v4: G-exact and e-value for profile G on universe v3 (decision #65, pre-registered 15.12 before running).

G-exact: within an event every bet is coupled comonotonically (one U, bet i wins iff U < p_i, side and market ignored); events
independent; S = sum stake (y - p). p_como = P(S* >= s): lattice DP over events, atom values rounded UP (upper bound), 2^22 bins;
cross-check with saddlepoint + exact enumeration of dominant events (tests_lib.hybrid_tail).
p_cx = min_{k<s} E[(S'-k)+]/(s-k): stop-loss bound, valid under ANY within-event dependence (S <=_icx S* <= S' pointwise).
e-value: X_e = T_e / L_e (L_e = sum stake p), events ordered by last close, aGRAPA lambda in [0, 0.5], p_e = min(1, 1/sup K).
Usage (UNIV=v3): step_05k_group_exact.py [real|null|power]
Outputs: reports/tables/group_exact_u3{,_loo,_null,_power,_ceiling,_pc_ranks}.csv
"""
from __future__ import annotations
import os, sys
os.environ.setdefault("UNIV", "v3")
mode = sys.argv[1] if len(sys.argv) > 1 else "real"
sys.argv = sys.argv[:1] + ["real"]  # step_05j reads argv[1] at import
import numpy as np, pandas as pd
from numba import njit
from scipy import stats as sst
import step_05j_group_test_v3 as J
import tests_lib as TL

log = J.log; TAB = J.TAB; SEED = J.SEED; SUF = J.SUF
MIL, POL = J.MIL, J.POL
NBINS = 1 << 22; HYB_COMBOS = 200_000; HYB_SHARE = 0.05; LAM_MAX = 0.5


def atoms(ev, p, w):
    """comonotone atoms per event. ev must be grouped (contiguous). Returns gstart, aprob, aval (layout o = gstart[g] + g)."""
    n = len(ev); o = np.lexsort((p, ev)); ev = ev[o]; p = p[o]; w = w[o]
    first = np.r_[True, ev[1:] != ev[:-1]]; gstart = np.r_[np.flatnonzero(first), n].astype(np.int64); G = gstart.size - 1
    gid = np.cumsum(first) - 1
    size = np.diff(gstart); na = size + 1
    aprob = np.zeros(n + G); aval = np.zeros(n + G)
    wp = np.bincount(gid, w * p, G)
    # suffix sums of w within event: suf[i] = sum_{k >= i in event} w_k
    cs = np.cumsum(w[::-1])[::-1]; endcs = np.r_[cs[gstart[1:-1]], 0.0][gid] if G > 1 else np.zeros(n)
    suf = cs - endcs
    # atom j of event g (j = 0..n_g): U in [p_(j), p_(j+1)) -> bets of rank > j (1-based ranks j+1..n) win
    # atom position: o_g + j; for j < n_g value = suf[gstart+j] - wp; for j = n_g value = -wp
    pos_bet = np.arange(n) + gid  # atom index for j = rank0 (0-based rank of bet within event)
    rank0 = np.arange(n) - gstart[gid]
    pprev = np.where(rank0 == 0, 0.0, np.r_[0.0, p[:-1]])
    aprob[pos_bet] = p - pprev; aval[pos_bet] = suf - wp[gid]
    last = gstart[1:] + np.arange(G)  # j = n_g
    aprob[last] = 1.0 - p[gstart[1:] - 1]; aval[last] = -wp
    return gstart, np.maximum(aprob, 0.0), aval


@njit(cache=True)
def _lattice(gstart, aprob, aval, delta, base_mn, size):
    G = gstart.size - 1
    pmf = np.zeros(size); new = np.zeros(size); pmf[0] = 1.0; top = 0
    for g in range(G):
        o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1; mn = base_mn[g]
        kmax = 0
        for j in range(na):
            if aprob[o + j] > 0.0:
                kj = int(np.ceil((aval[o + j] - mn) / delta - 1e-12))
                if kj > kmax: kmax = kj
        for x in range(top + kmax + 1): new[x] = 0.0
        for j in range(na):
            pr = aprob[o + j]
            if pr <= 0.0: continue
            kj = int(np.ceil((aval[o + j] - mn) / delta - 1e-12))
            for x in range(top + 1): new[x + kj] += pmf[x] * pr
        tmp = pmf; pmf = new; new = tmp; top += kmax
    return pmf[:top + 1]


class Lattice:
    """distribution of S' >= S* (rounded-up lattice); tail and stop-loss bound for any s."""
    def __init__(self, gstart, aprob, aval):
        G = gstart.size - 1; mn = np.zeros(G); span = 0.0
        for g in range(G):
            o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1; a = aval[o:o + na][aprob[o:o + na] > 0]
            mn[g] = a.min(); span += a.max() - a.min()
        self.delta = max(span / (NBINS - G - 2), 1e-9); size = int(span / self.delta) + G + 2
        self.base = mn.sum(); self.pmf = _lattice(gstart, aprob, aval, self.delta, mn, size)
        k = np.arange(self.pmf.size, dtype=float)
        self.A = np.r_[np.cumsum(self.pmf[::-1])[::-1], 0.0]        # A[m] = P(K >= m)
        self.B = np.r_[np.cumsum((k * self.pmf)[::-1])[::-1], 0.0]  # B[m] = E[K 1{K >= m}]
        self.mean = self.base + self.delta * (k * self.pmf).sum()

    def tail(self, s):
        m = int(np.ceil((s - self.base) / self.delta - 1e-9)); m = min(max(m, 0), self.pmf.size)
        return float(min(1.0, self.A[m]))

    def stoploss(self, s):
        """min over grid k < s of E[(S'-k)+]/(s-k)."""
        ms = (s - self.base) / self.delta
        if ms <= 0: return 1.0
        mmax = min(int(np.ceil(ms)) - 1, self.pmf.size - 1)
        if mmax < 0: return 1.0
        m = np.arange(mmax + 1)
        sl = self.delta * (self.B[m + 1] - m * self.A[m + 1])  # E[(K - m)+] * delta
        r = sl / (self.delta * (ms - m))
        return float(min(1.0, r.min()))


def group_inputs(d, y, h):
    p = d[f"p_{h}"].values.astype(float); w = d.stake.values.astype(float)
    ev = pd.factorize(d.event_id)[0]
    return ev, p, w, float((w * (y - p)).sum())


def p_hybrid(gstart, aprob, aval, s):
    return float(TL.hybrid_tail(0, gstart.size - 1, gstart, aprob, aval, s, HYB_COMBOS, HYB_SHARE))


def evalue(d, y, h):
    p = d[f"p_{h}"].values; w = d.stake.values
    g = pd.DataFrame({"e": d.event_id.values, "T": w * (y - p), "L": w * p, "cl": pd.to_datetime(d.close_ts.values, utc=True)})
    e = g.groupby("e").agg(T=("T", "sum"), L=("L", "sum"), cl=("cl", "max")).reset_index().sort_values(["cl", "e"])
    X = (e["T"] / e["L"]).values
    logK = 0.0; best = 0.0; sx = 0.0; n = 0; lam_used = np.zeros(X.size)
    for t, x in enumerate(X):
        mu = sx / (1 + n)
        var = (1.0 + ((X[:t] - mu) ** 2).sum()) / (1 + n)
        lam = min(max(mu / (var + mu * mu), 0.0), LAM_MAX); lam_used[t] = lam
        logK += np.log1p(lam * x); best = max(best, logK)
        sx += x; n += 1
    return {"K_final": float(np.exp(logK)), "K_sup": float(np.exp(best)), "p_e": float(min(1.0, np.exp(-best))),
            "lam_mean": float(lam_used.mean()), "n_events_e": int(X.size)}


def full(d, y, h, lattice=True):
    ev, p, w, s = group_inputs(d, y, h)
    gs, ap, av = atoms(ev, p, w)
    var = sum(TL._group_stats(gs[g] + g, gs[g + 1] - gs[g] + 1, ap, av, 0.0)[2] for g in range(gs.size - 1))
    out = {"n_bets": len(d), "n_events": gs.size - 1, "stake": w.sum(), "wins": int(y.sum()), "exp_wins": float(p.sum()),
           "S": s, "S_rel": s / w.sum(), "sd_como": float(np.sqrt(var)), "p_hybrid": p_hybrid(gs, ap, av, s)}
    if lattice:
        L = Lattice(gs, ap, av); out.update(p_como=L.tail(s), p_cx=L.stoploss(s), lattice_delta=L.delta, lattice_mean=L.mean)
    out.update(evalue(d, y, h))
    return out


def gcrypto_any():
    return J.profile(["crypto"], deadline=False)


def mode_real():
    rows = []; loo = []
    specs = [("G", J.profile([MIL, POL])), ("G_no_taker_filter", J.profile([MIL, POL], taker=False)),
             ("G_military", J.profile([MIL])), ("G_us_politics", J.profile([POL])), ("Gcrypto_any_type", gcrypto_any())]
    for name, d in specs:
        for h in ("max", "cal"):
            r = full(d, d.y.values, h); rows.append({"group": name, "h0": h, **r}); log.info("%s %s %s", name, h, r)
            if name in ("G", "G_no_taker_filter"):
                T = J.cluster_T(d, d.y.values, h); top = T.abs().sort_values(ascending=False).index[:5]
                for i, e in enumerate(list(top) + [None]):
                    dd = d[~d.event_id.isin(top)] if e is None else d[d.event_id != e]
                    loo.append({"group": name, "h0": h, "rank_abs": 0 if e is None else i + 1,
                                "dropped": ";".join(map(str, top)) if e is None else e, "T_e": T[top].sum() if e is None else T[e],
                                "question": "all top-5" if e is None else d.loc[d.event_id == e, "question"].iloc[0],
                                **full(dd.reset_index(drop=True), dd.y.values, h)})
    out = pd.DataFrame(rows); out.to_csv(TAB / f"group_exact{SUF}.csv", index=False)
    pd.DataFrame(loo).to_csv(TAB / f"group_exact{SUF}_loo.csv", index=False)
    cols = ["group", "h0", "n_bets", "n_events", "S_rel", "p_como", "p_hybrid", "p_cx", "K_final", "K_sup", "p_e"]
    log.info("G-exact:\n%s", out[cols].to_string())
    log.info("LOO:\n%s", pd.DataFrame(loo)[["group", "h0", "rank_abs", "dropped", "T_e", "S_rel", "p_como", "p_cx", "p_e"]].to_string())
    ceiling(specs)


def ceiling(specs):
    """per event of G and Gcrypto_any_type: exact comonotone p of T_e alone vs normal approximations; ceiling = min p."""
    rows = []
    for name, d in specs:
        if name not in ("G", "Gcrypto_any_type"): continue
        for h in ("max", "cal"):
            for e, g in d.groupby("event_id"):
                p = g[f"p_{h}"].values; w = g.stake.values; y = g.y.values; T = float((w * (y - p)).sum())
                gs, ap, av = atoms(np.zeros(len(g), int), p.astype(float), w.astype(float))
                v_como = float((ap * av ** 2).sum() - (ap * av).sum() ** 2); v_ind = float((w ** 2 * p * (1 - p)).sum())
                tol = 1e-9 * (np.abs(av).max() + 1)
                rows.append({"group": name, "h0": h, "event_id": e, "question": g.question.iloc[0], "n_bets": len(g), "wins": int(y.sum()),
                             "stake": w.sum(), "T_e": T, "p_exact_como": float(ap[av >= T - tol].sum()),
                             "p_norm_como_var": float(sst.norm.sf(T / np.sqrt(v_como))) if v_como > 0 else np.nan,
                             "p_norm_indep_var": float(sst.norm.sf(T / np.sqrt(v_ind))) if v_ind > 0 else np.nan,
                             "ceiling_min_p": float(p.min()), "e_factor_max": float(1 + LAM_MAX * (w * (1 - p)).sum() / (w * p).sum())})
    x = pd.DataFrame(rows)
    x["rank_T"] = x.groupby(["group", "h0"]).T_e.rank(ascending=False, method="min").astype(int)
    x["n_events_profile"] = x.groupby(["group", "h0"]).event_id.transform("size")
    x.sort_values(["group", "h0", "rank_T"]).to_csv(TAB / f"group_exact{SUF}_ceiling.csv", index=False)
    pc = {"iran_strike_2026_02_28": ("G", 114242), "maduro_2026_01_03": ("G", 16180), "zachxbt_2026_02_26": ("Gcrypto_any_type", 225752)}
    r = []
    for case, (grp, e) in pc.items():
        s = x[(x.group == grp) & (x.event_id.astype(str) == str(e))]
        for _, q in s.iterrows(): r.append({"case": case, **q.to_dict()})
    # other Iran events of the same episode in G (ranks reported by #64)
    pd.DataFrame(r).to_csv(TAB / f"group_exact{SUF}_pc_ranks.csv", index=False)
    log.info("PC ranks/ceiling:\n%s", pd.DataFrame(r)[["case", "group", "h0", "event_id", "n_bets", "wins", "T_e", "rank_T", "n_events_profile",
                                                         "p_exact_como", "p_norm_como_var", "p_norm_indep_var", "ceiling_min_p"]].to_string())


def mode_null():
    d = J.profile([MIL, POL]); rows = []
    for h in ("max", "cal"):
        ev, p, w, _ = group_inputs(d, d.y.values, h); gs, ap, av = atoms(ev, p, w); L = Lattice(gs, ap, av)
        rng = np.random.default_rng(SEED + 650 + (h == "cal"))
        for r in range(1000):
            y = J.draw_null_M(d, h, rng); s = float((w * (y - p)).sum())
            rows.append({"h0": h, "rep": r, "S": s, "p_como": L.tail(s), "p_cx": L.stoploss(s), "p_hybrid": p_hybrid(gs, ap, av, s),
                         **evalue(d, y, h)})
        x = pd.DataFrame(rows); x = x[x.h0 == h]
        for col in ("p_como", "p_cx", "p_hybrid", "p_e"):
            log.info("null_M %s %s: <=0.05 %.3f, <=0.01 %.3f, mean %.3f", h, col, (x[col] <= 0.05).mean(), (x[col] <= 0.01).mean(), x[col].mean())
    pd.DataFrame(rows).to_csv(TAB / f"group_exact{SUF}_null.csv", index=False)


def mode_power():
    d = J.profile([MIL, POL]); E = d.event_id.unique(); rng = np.random.default_rng(SEED + 65); rows = []
    for h in ("max", "cal"):
        ph = d[f"p_{h}"].values
        for place in ("spread", "one_event"):
            for n in (5, 10, 20, 50):
                for pi in (0.8, 1.0, 0.0):
                    res = []
                    for r in range(200):
                        y0 = J.draw_null_M(d, h, rng)
                        k = rng.integers(1, 4, n); K = int(k.sum())
                        ps = ph[rng.integers(len(d), size=K)]; st = np.exp(rng.uniform(np.log(2500), np.log(50000), K))
                        ys = np.where(rng.random(K) < pi, 1, (rng.random(K) < ps).astype(int))
                        evs = np.concatenate([rng.choice(E, kk, replace=False) for kk in k]) if place == "spread" else np.repeat(rng.choice(E), K)
                        cl = pd.to_datetime(d.groupby("event_id").close_ts.max().reindex(evs).values, utc=True)
                        syn = pd.DataFrame({"event_id": evs, "stake": st, f"p_{h}": ps, "y": ys, "close_ts": cl})
                        dd = pd.concat([d[["event_id", "stake", f"p_{h}", "close_ts"]].assign(y=y0), syn], ignore_index=True)
                        yy = dd.y.values.astype(float)
                        ev, p, w, s = group_inputs(dd, yy, h); gs, ap, av = atoms(ev, p, w)
                        res.append((p_hybrid(gs, ap, av, s), evalue(dd, yy, h)["p_e"], s))
                    x = np.array(res)
                    rows.append({"h0": h, "placement": place, "n_orca": n, "pi": pi, "reps": len(x),
                                 "power_como_0.05": (x[:, 0] <= 0.05).mean(), "power_e_0.05": (x[:, 1] <= 0.05).mean(),
                                 "power_como_0.01": (x[:, 0] <= 0.01).mean(), "mean_S": x[:, 2].mean()})
                    log.info("power %s", rows[-1])
    pd.DataFrame(rows).to_csv(TAB / f"group_exact{SUF}_power.csv", index=False)


if __name__ == "__main__":
    {"real": mode_real, "null": mode_null, "power": mode_power}[mode]()
