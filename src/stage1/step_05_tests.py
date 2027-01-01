"""Stage 1, step 5: wallet- and pair-level tests of H0 "the trader knows no more than the market price".

Unit = entry bet (decision #37): wallet x market, side bought first, p = VWAP of that side, stake = its USDC, y = outcome.
Families (decision #45): wallet_main = all markets except crypto_short; wallet_cshort = crypto_short;
  longshot pairs (entry_usdc >= longshot_usdc and entry_p <= longshot_p), main and cshort; each with and without MM-like wallets;
  H0 = p_cal (primary, conservative) and raw p (liberal).
Wallet statistics S = sum w (y - p), w = stake (USDC) or 1 (count), event model (decision #44, tests_lib):
  p_ev_s_*, p_ev_n_* ; PRIMARY = p_acat_cal = ACAT(p_ev_s_cal, p_ev_n_cal) (decision #49).
  p_ind_* (independent bets) only as a diagnostic.
Pair test: p = p_H0 if the bet won, else 1.
Multiple testing (decision #50, mt_lib): BH, Tarone-BH (min attainable p), discrete BH step-up (exact null CDF of the ACAT p
for enumerable wallets on a log grid, F(t) <= t otherwise), Bonferroni, Storey.

Modes: null | validate | power | real   (python step_05_tests.py <mode>)
Outputs: data/interim/stage1/step05/<run>/, reports/tables/{null_simulation_v2,approx_validation,synthetic_power_v2,wallet_tests}.csv,
data/processed/{wallet_findings,pair_findings}.parquet (hashed addresses), reports/figures/null_pvalue_hist_acat.png
"""
from __future__ import annotations
import sys, time, shutil
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats as sst
from common import ROOT, cfg, con, logger
import tests_lib as TL
import mt_lib as MT

c = cfg(); db = con(c); log = logger("stage1_step05")
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]; FIG = ROOT / c["paths"]["figures"]
TS = c["tests"]; PP = c["positions"]; SEED = c["seed"]
EPS = TS["p_clip"]; NMIN = TS["min_positions_wallet"]; QL = TS["q_levels"]
S5 = OUT / "step05"; S5.mkdir(exist_ok=True)
NB = PP["n_wallet_buckets"]
mode = sys.argv[1] if len(sys.argv) > 1 else "null"


# ------------------------------------------------------------------ data
def load_part(b: int, wids=None) -> pd.DataFrame:
    flt = "" if wids is None else "where hash(p.wallet) in (select wid from wsel)"
    if wids is not None:
        db.register("wsel", pd.DataFrame({"wid": np.asarray(wids, dtype=np.uint64)}))
    d = db.sql(f"""select p.wallet, hash(p.wallet) wid, p.market_id, p.event_id, coalesce(p.crypto_short, false) cshort,
        coalesce(p.neg_risk, 0)::int8 nr, u.yes_no, p.category, p.market_type, p.entry_token::int8 tok,
        least(greatest(p.entry_p, {EPS}), {1 - EPS}) p_raw, least(greatest(p.p_cal_entry, {EPS}), {1 - EPS}) p_cal,
        p.entry_y::int8 y, p.entry_usdc stake, coalesce(p.is_mm_like, false) mm, p.is_longshot_entry ls, p.entry_first_ts
      from '{PROC}/positions_A/{b}.parquet' p join (select market_id, yes_no from '{PROC}/markets_universe.parquet') u using(market_id) {flt}
      order by cshort, wid, p.event_id, p.market_id""").df()
    d["fam"] = np.where(d.cshort, "cshort", "main")
    return d


def structure(d: pd.DataFrame):
    """group (wallet, event) and wallet offsets for a frame sorted by fam, wid, event_id."""
    key_w = (d.fam.values != np.roll(d.fam.values, 1)) | (d.wid.values != np.roll(d.wid.values, 1))
    key_g = key_w | (d.event_id.values != np.roll(d.event_id.values, 1))
    key_w[0] = key_g[0] = True
    gstart = np.append(np.flatnonzero(key_g), len(d)).astype(np.int64)
    gfirst = gstart[:-1]
    wfirst_bets = np.flatnonzero(key_w)
    wstart = np.append(np.searchsorted(gfirst, wfirst_bets), len(gfirst)).astype(np.int64)
    return gstart, wstart, wfirst_bets


def pair_tests(d: pd.DataFrame, y: np.ndarray, tag: str) -> pd.DataFrame:
    m = d.ls.values.astype(bool)
    x = d.loc[m, ["wid", "market_id", "event_id", "fam", "mm", "category", "stake", "p_raw", "p_cal"]].copy()
    yy = y[m]
    x["p_max"] = np.maximum(x.p_cal, x.p_raw)
    x["y"] = yy; x["p_pair_cal"] = np.where(yy == 1, x.p_cal, 1.0); x["p_pair_raw"] = np.where(yy == 1, x.p_raw, 1.0)
    x["p_pair_max"] = np.where(yy == 1, x.p_max, 1.0); x["run"] = tag
    return x


def eligible(d: pd.DataFrame) -> pd.DataFrame:
    n = d.groupby(["fam", "wid"]).wid.transform("size")
    return d[n.values >= NMIN].reset_index(drop=True)


def draw_null(d: pd.DataFrame, indep: bool, seed: int) -> np.ndarray:
    """H0 = p_cal draws with exact marginals. null_A (indep): negRisk groups follow the negRisk law when sum q <= 1,
    other negRisk groups comonotone, everything else independent. null_B: the test's own model (comonotone outside negRisk)."""
    gstart, _, _ = structure(d)
    p = d.p_cal.values.astype(float); tok = d.tok.values.astype(np.int8); nr = d.nr.values.astype(np.int8)
    ex = TL.exclusive_flags(gstart, p, tok, nr)
    como = np.ones(gstart.size - 1, np.int8) if not indep else ((nr[gstart[:-1]] == 1) & (ex == 0)).astype(np.int8)
    return TL.draw_outcomes(gstart, p, tok, ex, como, seed)


GRID = np.logspace(-12, np.log10(0.5), TS.get("dbh_grid_points", 300))
WCOLS_SIGNAL = {"acat": "p_acat", "stake": "p_ev_s", "count": "p_ev_n"}
HS_REAL = ("cal", "raw", "max")


def h0_prob(d: pd.DataFrame, h: str) -> np.ndarray:
    """win probability of each bet under H0: cal = p_cal, raw = entry price, max = max(raw, cal) (consensus-conservative, decision #53)."""
    if h == "cal": return d.p_cal.values.astype(float)
    if h == "raw": return d.p_raw.values.astype(float)
    return np.maximum(d.p_cal.values, d.p_raw.values).astype(float)


def wallet_tests(d: pd.DataFrame, y: np.ndarray, tag: str, hs=("cal", "raw"), with_ind=True):
    """wallet-level p-values for frame d (wallets with >= NMIN bets in the family, sorted by fam, wid, event).
    Returns (table, {h: F-grid matrix of the enumerable wallets}); table column frow_<h> points into that matrix (-1: none)."""
    gstart, wstart, wfirst = structure(d)
    W = wstart.size - 1
    bw = np.repeat(np.arange(W), np.diff(np.append(wfirst, len(d))))
    tok = d.tok.values.astype(np.int8); nr = d.nr.values.astype(np.int8); stake = d.stake.values.astype(float)
    yf = y.astype(float); ones = np.ones(len(d))
    ng = np.diff(wstart); gsz = np.diff(gstart); gw = np.repeat(np.arange(W), ng)
    out = pd.DataFrame({"wid": d.wid.values[wfirst], "fam": d.fam.values[wfirst], "mm": d.mm.values[wfirst],
                        "n_bets": np.bincount(bw, minlength=W), "n_events": ng,
                        "n_multi_events": np.bincount(gw, gsz > 1, W).astype(int),
                        "stake": np.bincount(bw, stake, W), "wins": np.bincount(bw, yf, W)})
    grids = {}
    for h in hs:
        p = h0_prob(d, h)
        s_obs = np.bincount(bw, stake * (yf - p), W); n_obs = np.bincount(bw, yf - p, W); wins = out.wins.values.astype(np.int64)
        ex = TL.exclusive_flags(gstart, p, tok, nr)
        ap, avs, _ = TL.build_atoms(gstart, p, stake, tok, ex)
        _, avn, aw = TL.build_atoms(gstart, p, ones, tok, ex)
        pn, ps, zn, zs, meth = TL.wallet_pvalues(wstart, gstart, ap, avs, avn, aw, s_obs, n_obs, wins, TS["exact_max_n"],
                                                 TS["stake_enum_max"], TS["hybrid_combos"], TS["hybrid_share"],
                                                 TS["dp_max_groups"], TS["dp_max_bins"], TS["dp_sd_frac"])
        ms, mn = TL.wallet_minp(wstart, gstart, ap, avs, aw)
        pa = TL.acat_vec(ps, pn)
        exact = np.flatnonzero(meth == 1).astype(np.int64)
        F, pmin_ex = TL.acat_cdf_grid(wstart, gstart, ap, avs, aw, exact, TS["stake_enum_max"], GRID)
        pmin_a = TL.acat_vec(ms, mn); pmin_a[exact] = pmin_ex
        frow = np.full(W, -1, np.int64); frow[exact] = np.arange(exact.size)
        out[f"S_s_{h}"] = s_obs; out[f"S_n_{h}"] = n_obs
        out[f"p_ev_s_{h}"] = ps; out[f"p_ev_n_{h}"] = pn; out[f"p_acat_{h}"] = pa
        out[f"pmin_s_{h}"] = ms; out[f"pmin_n_{h}"] = mn; out[f"pmin_acat_{h}"] = pmin_a
        out[f"z_ev_s_{h}"] = zs; out[f"z_ev_n_{h}"] = zn; out[f"meth_s_{h}"] = meth; out[f"frow_{h}"] = frow
        out[f"n_excl_events_{h}"] = np.bincount(gw, ex, W).astype(int)
        grids[h] = F
        if with_ind:
            gi = np.arange(len(d) + 1, dtype=np.int64); wi = np.append(wfirst, len(d)).astype(np.int64); z0 = np.zeros(len(d), np.int8)
            ap1, avs1, _ = TL.build_atoms(gi, p, stake, tok, z0); _, avn1, aw1 = TL.build_atoms(gi, p, ones, tok, z0)
            pn1, ps1, _, _, _ = TL.wallet_pvalues(wi, gi, ap1, avs1, avn1, aw1, s_obs, n_obs, wins, TS["exact_max_n"], TS["stake_enum_max"],
                                                  TS["hybrid_combos"], TS["hybrid_share"], TS["dp_max_groups"], TS["dp_max_bins"], TS["dp_sd_frac"])
            out[f"p_ind_n_{h}"] = pn1; out[f"p_ind_s_{h}"] = ps1
    out["run"] = tag
    return out, grids


# ------------------------------------------------------------------ run over parts, persistence
def run_parts(fn, name, hs):
    d_out = S5 / name; d_out.mkdir(exist_ok=True)
    for b in range(NB):
        f = d_out / f"wallets_{b}.parquet"
        if f.exists(): continue
        t = time.time(); d = load_part(b)
        wt, grids, pr = fn(d, b)
        for h in hs: np.save(d_out / f"fgrid_{h}_{b}.npy", grids[h])
        pr.to_parquet(d_out / f"pairs_{b}.parquet", index=False); wt.to_parquet(f, index=False)
        log.info("%s part %d: %d bets, %d wallets, %.0fs", name, b, len(d), len(wt), time.time() - t)
    return load_run(name, hs)


def load_run(name, hs):
    d_out = S5 / name; Ws, Fs = [], {h: [] for h in hs}; off = {h: 0 for h in hs}
    for b in range(NB):
        w = pd.read_parquet(d_out / f"wallets_{b}.parquet")
        for h in hs:
            F = np.load(d_out / f"fgrid_{h}_{b}.npy")
            w[f"frow_{h}"] = np.where(w[f"frow_{h}"] >= 0, w[f"frow_{h}"] + off[h], -1); off[h] += F.shape[0]; Fs[h].append(F)
        Ws.append(w)
    W = pd.concat(Ws, ignore_index=True)
    P = pd.concat([pd.read_parquet(d_out / f"pairs_{b}.parquet") for b in range(NB)], ignore_index=True)
    return W, {h: np.concatenate(Fs[h]) for h in hs}, P


# ------------------------------------------------------------------ multiple testing over a family
def procedures_wallets(x: pd.DataFrame, F: np.ndarray, h: str, q: float, tests=("acat", "stake", "count")) -> dict:
    """rejection masks per (test, procedure) for the wallets x (one family / MM subset)."""
    out = {}
    for t in tests:
        pc = f"{WCOLS_SIGNAL[t]}_{h}"; p = x[pc].values
        pm = x[{"acat": f"pmin_acat_{h}", "stake": f"pmin_s_{h}", "count": f"pmin_n_{h}"}[t]].values
        out[(t, "BH")] = MT.bh(p, q)
        out[(t, "TaroneBH")], test_mask = MT.tarone_bh(p, pm, q)
        out[(t, "n_testable_tarone")] = test_mask
        if t == "acat":
            fr = x[f"frow_{h}"].values; ex = np.flatnonzero(fr >= 0)
            out[(t, "DBH")] = MT.dbh_su_grid(p, ex, F[fr[ex]], GRID, q)
    return out


def procedures_pairs(y: pd.DataFrame, h: str, q: float) -> dict:
    p = y[f"p_pair_{h}"].values; a = y[f"p_{h}"].values
    r = {("pair", "BH"): MT.bh(p, q)}
    r[("pair", "TaroneBH")], r[("pair", "n_testable_tarone")] = MT.tarone_bh(p, a, q)
    r[("pair", "DBH")] = MT.dbh_su_pairs(p, a, q)
    return r


def family_rows(W, F, P, run, hs) -> list[dict]:
    rows = []
    for fam in ("main", "cshort"):
        for mmv in ("all", "ex_mm"):
            x = W[(W.fam == fam) & ((mmv == "all") | ~W.mm.values)].reset_index(drop=True)
            y = P[(P.fam == fam) & ((mmv == "all") | ~P.mm.values)].reset_index(drop=True)
            for h in hs:
                base = {"run": run, "mm": mmv, "h0": h}
                for q in QL:
                    for fam_lbl, pr, n in ((f"wallet_{fam}", procedures_wallets(x, F[h], h, q), len(x)),
                                           (f"pair_longshot_{fam}", procedures_pairs(y, h, q), len(y))):
                        for (t, proc), r in pr.items():
                            if proc == "n_testable_tarone": continue
                            rows.append({**base, "family": fam_lbl, "test": t, "procedure": proc, "q": q, "n_tests": n,
                                         "n_testable_tarone": int(pr[(t, "n_testable_tarone")].sum()), "discoveries": int(r.sum())})
                pa = x[f"p_acat_{h}"].values
                if len(pa):
                    rows.append({**base, "family": f"wallet_{fam}", "test": "acat", "procedure": "Bonferroni", "q": 0.05, "n_tests": len(pa),
                                 "discoveries": int((pa <= 0.05 / len(pa)).sum())})
                    rows.append({**base, "family": f"wallet_{fam}", "test": "acat", "procedure": "Storey_q", "q": 0.05, "n_tests": len(pa),
                                 "discoveries": int((MT.storey_q(pa) <= 0.05).sum()), "storey_pi0": MT.storey_pi0(pa)})
                    rows.append({**base, "family": f"wallet_{fam}", "test": "acat", "procedure": "share_p<=0.05", "q": np.nan, "n_tests": len(pa),
                                 "discoveries": float((pa <= 0.05).mean()), "min_p": float(pa.min())})
    return rows


# ------------------------------------------------------------------ modes
def mode_validate():
    """approximations vs exact / MC on real wallet structures (null_A outcomes, H0 = p_cal)."""
    rng = np.random.default_rng(SEED + 7)
    W = pd.concat([pd.read_parquet(x) for x in sorted((S5 / "null_A").glob("wallets_*.parquet"))])
    rows = []
    # (1) stake: 300 wallets with method saddle/hybrid, stratified by n_bets; MC with mc_validate_sims
    cand = W[(W.fam == "main") & (W.meth_s_cal != 1) & (W.p_ev_s_cal < 0.2)]
    bins = [(3, 20), (20, 100), (100, 301), (301, 5000)]
    sel = pd.concat([cand[(cand.n_bets >= lo) & (cand.n_bets < hi)].sample(min(TS["validate_n_wallets"] // 4, ((cand.n_bets >= lo) & (cand.n_bets < hi)).sum()),
                                                                          random_state=SEED) for lo, hi in bins])
    # (2) count: 100 wallets with 1000 <= n <= 2000: saddlepoint (lattice) vs exact DP, and plain normal approx
    sel2 = W[(W.fam == "main") & W.n_bets.between(1000, 2000)].sample(100, random_state=SEED)
    ids = set(sel.wid) | set(sel2.wid); s1, s2 = set(sel.wid), set(sel2.wid)
    for part in range(NB):
        full = load_part(part)
        y = draw_null(full, True, SEED + part)  # the very same draw as null_A, then subset
        e = eligible(full.assign(_y=y)); e = e[e.wid.isin(ids) & (e.fam == "main")].reset_index(drop=True)
        if e.empty: continue
        gstart, wstart, wfirst = structure(e)
        p = e.p_cal.values; tok = e.tok.values.astype(np.int8); stake = e.stake.values
        ex = TL.exclusive_flags(gstart, p, tok, e.nr.values.astype(np.int8))
        ap, avs, _ = TL.build_atoms(gstart, p, stake, tok, ex); _, avn, aw = TL.build_atoms(gstart, p, np.ones(len(e)), tok, ex)
        bw = np.repeat(np.arange(wstart.size - 1), np.diff(np.append(wfirst, len(e))))
        yf = e._y.values.astype(float)
        s_obs = np.bincount(bw, stake * (yf - p)); n_obs = np.bincount(bw, yf - p); wins = np.bincount(bw, yf).astype(np.int64)
        for k_, wid in enumerate(e.wid.values[wfirst]):
            g0, g1 = wstart[k_], wstart[k_ + 1]; n = gstart[g1] - gstart[g0]
            if wid in s1:
                sad, mu_, var_, _ = TL.saddle_tail(g0, g1, gstart, ap, avs, s_obs[k_], False)
                hyb = TL.hybrid_tail(g0, g1, gstart, ap, avs, s_obs[k_], TS["hybrid_combos"], 0.05)
                lat = TL.stake_lattice(g0, g1, gstart, ap, avs, s_obs[k_], np.sqrt(var_), TS["dp_max_bins"], TS["dp_sd_frac"]) \
                    if g1 - g0 <= TS["dp_max_groups"] else np.nan
                mc = TL.mc_tail(g0, g1, gstart, ap, avs, s_obs[k_], TS["mc_validate_sims"], int(rng.integers(1 << 30)))
                prod = lat if g1 - g0 <= TS["dp_max_groups"] else hyb
                rows.append({"check": "stake_vs_mc", "wid": wid, "n_bets": n, "n_events": g1 - g0, "approx_production": prod,
                             "approx_lattice": lat, "approx_saddle": sad, "approx_hybrid": hyb, "reference": mc})
            if wid in s2:
                ex_ = TL.count_exact(g0, g1, gstart, ap, aw, wins[k_])
                sad = TL.saddle_tail(g0, g1, gstart, ap, avn, n_obs[k_], True)
                z = (n_obs[k_] - sad[1]) / np.sqrt(sad[2])
                rows.append({"check": "count_vs_exact", "wid": wid, "n_bets": n, "n_events": g1 - g0, "approx_saddle": sad[0],
                             "approx_normal": sst.norm.sf(z - 0.5 / np.sqrt(sad[2])), "reference": ex_})
        log.info("validate part %d done (%d rows)", part, len(rows))
    v = pd.DataFrame(rows)
    v["wid"] = v.wid.astype(str)
    v.to_csv(TAB / "approx_validation.csv", index=False)
    for chk, g in v.groupby("check"):
        for col in [c_ for c_ in ("approx_production", "approx_lattice", "approx_saddle", "approx_hybrid", "approx_normal") if c_ in g and g[c_].notna().any()]:
            r = np.log10(g[col] / g.reference)
            ok = (g.reference >= 10 / TS["mc_validate_sims"] if chk == "stake_vs_mc" else g.reference > 0) & g[col].notna()
            log.info("%s %s: n=%d (resolvable %d) median |log10| %.3f q90 %.3f; anti-conservative >1.5x %.3f", chk, col, len(g), ok.sum(),
                     np.median(np.abs(r[ok])), np.quantile(np.abs(r[ok]), .9), (r[ok] < -np.log10(1.5)).mean())



def mode_null():
    tabs = []
    for nm, indep in (("null_A", True), ("null_B", False)):
        def fn(d, b, indep=indep, nm=nm):
            y = draw_null(d, indep, SEED + 1000 * (nm == "null_B") + b)
            e = eligible(d.assign(_y=y))
            wt, grids = wallet_tests(e, e._y.values, nm, hs=("cal",))
            return wt, grids, pair_tests(d, y, nm)
        W, F, P = run_parts(fn, nm, ("cal",))
        tabs += family_rows(W, F, P, nm, ("cal",))
        log.info("%s: wallets %d, enumerable %d", nm, len(W), (W.frow_cal >= 0).sum())
    tab = pd.DataFrame(tabs); tab.to_csv(TAB / "null_simulation_v2.csv", index=False)
    piv = tab[tab.procedure.isin(["BH", "TaroneBH", "DBH", "Bonferroni"])].pivot_table(
        index=["run", "family", "mm", "test", "procedure"], columns="q", values="discoveries", aggfunc="first")
    log.info("null v2 discoveries:\n%s", piv.to_string())
    # p-value histogram of ACAT (null_A, main)
    W, _, _ = load_run("null_A", ("cal",)); x = W[W.fam == "main"]
    fig, ax = plt.subplots(figsize=(5, 3.6)); ax.hist(x.p_acat_cal, bins=50, range=(0, 1), color="#2a6f97")
    ax.axhline(len(x) / 50, color="#c8553d", ls="--", lw=1); ax.set_title("null_A main: ACAT p-values", fontsize=9); ax.set_xlabel("p")
    fig.tight_layout(); fig.savefig(FIG / "null_pvalue_hist_acat.png", dpi=140); plt.close(fig)


def _profiles_ordinary(bg_main: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    prof = bg_main.sample(n, random_state=seed)
    parts = []
    for b in range(NB):
        d = load_part(b, prof.wid.values)
        if len(d): parts.append(d[d.fam == "main"])
    return pd.concat(parts, ignore_index=True).sort_values(["wid", "event_id", "market_id"]).reset_index(drop=True)


def _make_insiders(base: pd.DataFrame, pi, rng, stake_mult=1.0, seed=0) -> tuple[pd.DataFrame, np.ndarray]:
    """per (wallet, event): with prob pi the outcome is known -> every bet of the group on the winning side at the real price
    (losing bets switched to the complement at 1 - p), stake x stake_mult; other groups: H0 draws."""
    d = base.copy()
    gstart, _, _ = structure(d)
    inf_g = rng.random(gstart.size - 1) < (0.0 if pi == "lucky" else float(pi))
    inf = np.repeat(inf_g, np.diff(gstart))
    lose = inf & (d.y.values == 0)
    d.loc[lose, "tok"] = 3 - d.loc[lose, "tok"]; d.loc[lose, "p_raw"] = 1 - d.loc[lose, "p_raw"]; d.loc[lose, "p_cal"] = 1 - d.loc[lose, "p_cal"]
    d.loc[inf, "stake"] = d.loc[inf, "stake"] * stake_mult
    y = np.where(inf, 1, draw_null(d, True, seed)).astype(np.int8)
    return d, y


def _make_orca(pool: pd.DataFrame, n: int, pi, rng, seed, id_base: int) -> tuple[pd.DataFrame, np.ndarray]:
    """Orca-like fresh wallets: 1-3 bets on distinct events, p <= longshot_p, stake log-uniform [2.5k, 50k].
    Informed bet = a real longshot bet whose token won; uninformed = any real longshot bet with y drawn under H0."""
    win_pool = pool[pool.y == 1]
    rows = []; ys = []
    for i in range(n):
        k = int(rng.integers(1, 4))
        inf = rng.random(k) < (0.0 if pi == "lucky" else float(pi))
        picks = []
        for j in range(k):
            src = win_pool if inf[j] else pool
            picks.append(src.iloc[int(rng.integers(len(src)))])
        g = pd.DataFrame(picks)
        g = g.drop_duplicates("event_id")
        g["wid"] = np.uint64(id_base + i); g["mm"] = False; g["fam"] = "main"
        g["stake"] = np.exp(rng.uniform(np.log(2500), np.log(50000), len(g)))
        g["_inf"] = inf[:len(g)]
        rows.append(g)
    d = pd.concat(rows, ignore_index=True).sort_values(["wid", "event_id", "market_id"]).reset_index(drop=True)
    y0 = draw_null(d, True, seed)
    y = np.where(d._inf.values, 1, y0).astype(np.int8)
    return d.drop(columns="_inf"), y


def _eval(bgW, bgF, bgP, syn: pd.DataFrame, synF, synP, n_insiders: int, label_col="label", design="", pi=None) -> list[dict]:
    """append synthetic wallets/pairs to the null background, run the procedures, score."""
    rows = []
    x = pd.concat([bgW.assign(label=0, kind="background"), syn], ignore_index=True)
    off = bgF.shape[0]
    x["frow_cal"] = np.where(x.frow_cal.values >= 0, x.frow_cal.values + np.where(x.kind.values == "background", 0, off), -1)
    F = np.concatenate([bgF, synF])
    lab = x[label_col].values
    for q in QL:
        pr = procedures_wallets(x, F, "cal", q)
        for (t, proc), r in pr.items():
            if proc == "n_testable_tarone": continue
            found = r & (lab == 1)
            rows.append({"design": design, "pi": pi, "level": "wallet", "test": t, "procedure": proc, "q": q,
                         "n_insiders": n_insiders, "power": found.sum() / max(n_insiders, 1),
                         "fdr_actual": 1 - lab[r].mean() if r.any() else 0.0,
                         "lucky_found": int((r & (x.kind.values == "lucky")).sum()), "background_found": int((r & (x.kind.values == "background")).sum())})
    # ranking metrics for ACAT
    pa = x.p_acat_cal.values; o = np.argsort(pa, kind="stable"); ls_ = lab[o]
    r0 = {"design": design, "pi": pi, "level": "wallet", "test": "acat", "procedure": "ranking", "q": np.nan, "n_insiders": n_insiders}
    for k in (50, 100, 500):
        r0[f"precision@{k}"] = ls_[:k].mean(); r0[f"recall@{k}"] = ls_[:k].sum() / max(n_insiders, 1)
    r0["pr_auc"] = float((np.cumsum(ls_) / np.arange(1, len(ls_) + 1) * ls_).sum() / max(ls_.sum(), 1))
    rows.append(r0)
    if synP is not None and len(synP):
        y = pd.concat([bgP.assign(label=0, kind="background"), synP], ignore_index=True)
        lab_p = y.label.values
        for q in QL:
            for (t, proc), r in procedures_pairs(y, "cal", q).items():
                if proc == "n_testable_tarone": continue
                wallets_found = y.loc[r & (lab_p == 1), "wid"].nunique()
                rows.append({"design": design, "pi": pi, "level": "pair", "test": "pair", "procedure": proc, "q": q, "n_insiders": n_insiders,
                             "power": wallets_found / max(n_insiders, 1), "fdr_actual": 1 - lab_p[r].mean() if r.any() else 0.0,
                             "lucky_found": int((r & (y.kind.values == "lucky")).sum()), "background_found": int((r & (y.kind.values == "background")).sum())})
    return rows


def mode_power():
    rng = np.random.default_rng(SEED + 11)
    bgW, bgF, bgP = load_run("null_A", ("cal",)); bgF = bgF["cal"]
    bgW = bgW[bgW.fam == "main"].reset_index(drop=True); bgP = bgP[bgP.fam == "main"].reset_index(drop=True)
    nS = TS["synthetic_n"]; rows = []
    # pool of real longshot bets (main family, p <= longshot_p) for the Orca design
    pool = pd.concat([load_part(b).query("fam == 'main' and p_raw <= @PP['longshot_p']") for b in range(0, NB, 4)], ignore_index=True)
    base = _profiles_ordinary(bgW, nS, SEED + 11)
    def score(d, y, kind):
        e = eligible(d.assign(_y=y))
        t, g = wallet_tests(e, e._y.values, kind, hs=("cal",), with_ind=False)
        t["kind"] = kind; t["label"] = int(kind == "insider")
        pr = pair_tests(d.assign(ls=(d.stake >= PP["longshot_usdc"]) & (d.p_raw <= PP["longshot_p"])), y, kind)
        pr["kind"] = kind; pr["label"] = int(kind == "insider")
        return t, g["cal"], pr
    designs = [("ordinary", TS["synthetic_pi"], 1.0), ("ordinary_x5", TS["synthetic_pi"], 5.0), ("orca", [0.8, 1.0], None)]
    allsyn = []
    for design, pis, mult in designs:
        if design == "orca":
            dl, yl = _make_orca(pool, nS, "lucky", rng, SEED + 77, 10**18)
        else:
            dl, yl = _make_insiders(base, "lucky", rng, 1.0, SEED + 66)
        tl, gl, pl = score(dl, yl, "lucky")
        for pi in pis:
            if design == "orca":
                di, yi = _make_orca(pool, nS, pi, rng, SEED + int(100 * pi), 10**18 + 10**6 * int(10 * pi))
            else:
                di, yi = _make_insiders(base, pi, rng, mult, SEED + int(100 * pi) + int(mult))
            ti, gi_, pi_ = score(di, yi, "insider")
            ti["wid"] = ti.wid.astype(np.uint64) + np.uint64(1); pi_["wid"] = pi_.wid.astype(np.uint64) + np.uint64(1)  # keep insiders distinct from lucky
            syn = pd.concat([tl, ti.assign(frow_cal=np.where(ti.frow_cal >= 0, ti.frow_cal + gl.shape[0], -1))], ignore_index=True)
            synF = np.concatenate([gl, gi_]); synP = pd.concat([pl, pi_], ignore_index=True)
            rows += _eval(bgW, bgF, bgP, syn, synF, synP, nS, design=design, pi=pi)
            allsyn.append(ti.assign(design=design, pi=pi, n_bets_profile=ti.n_bets))
            log.info("power %s pi=%s done", design, pi)
    pw = pd.DataFrame(rows); pw.to_csv(TAB / "synthetic_power_v2.csv", index=False)
    pd.concat(allsyn, ignore_index=True).to_parquet(S5 / "synthetic_v2_insiders.parquet", index=False)
    show = pw[(pw.q == 0.05) & pw.procedure.isin(["BH", "TaroneBH", "DBH"])]
    log.info("power v2 (q=0.05):\n%s", show.pivot_table(index=["design", "pi", "level", "test"], columns="procedure",
                                                          values=["power", "fdr_actual"], aggfunc="first").round(3).to_string())
    log.info("ranking:\n%s", pw[pw.procedure == "ranking"].round(3).to_string())


def mode_real():
    import hashlib
    def fn(d, b):
        e = eligible(d)
        wt, grids = wallet_tests(e, e.y.values, "real", hs=HS_REAL)
        wt["wallet"] = e.wallet.values[structure(e)[2]]
        return wt, grids, pair_tests(d, d.y.values, "real").assign(wallet=d.wallet.values[d.ls.values.astype(bool)])
    W, F, P = run_parts(fn, "real", HS_REAL)
    for h in HS_REAL:
        assert (W[f"p_acat_{h}"] > 0).all(), f"p = 0 in real data ({h}) -> data inconsistent with the negRisk law, investigate"
    tab = pd.DataFrame(family_rows(W, F, P, "real", HS_REAL)); tab.to_csv(TAB / "wallet_tests.csv", index=False)
    piv = tab[tab.procedure.isin(["BH", "TaroneBH", "DBH", "Bonferroni"])].pivot_table(
        index=["family", "mm", "h0", "test", "procedure"], columns="q", values="discoveries", aggfunc="first")
    log.info("real discoveries:\n%s", piv.to_string())
    # findings: union over procedures at q = 0.10 for the primary (ACAT), per family and H0; flags per q / procedure
    hsh = lambda a: hashlib.sha256(a.encode()).hexdigest()[:10]
    out = []
    for fam in ("main", "cshort"):
        x = W[W.fam == fam].reset_index(drop=True)
        for h in HS_REAL:
            flags = {}
            for q in QL:
                pr = procedures_wallets(x, F[h], h, q)
                for proc in ("BH", "TaroneBH", "DBH"):
                    flags[f"{h}_{proc}_{q}"] = pr[("acat", proc)]
                for t in ("stake", "count"):
                    flags[f"{h}_{t}_BH_{q}"] = pr[(t, "BH")]
                # ex-MM variant of the primary
                xm = ~x.mm.values; rm = np.zeros(len(x), bool)
                rm[np.flatnonzero(xm)] = procedures_wallets(x[xm].reset_index(drop=True), F[h], h, q, tests=("acat",))[("acat", "DBH")]
                flags[f"{h}_exMM_DBH_{q}"] = rm
            for k, v in flags.items(): x[f"f_{k}"] = v
        anyf = x[[c_ for c_ in x.columns if c_.startswith("f_") and c_.endswith("_0.1")]].any(axis=1)
        out.append(x[anyf])
    Fd = pd.concat(out, ignore_index=True)
    Fd["addr_hash"] = Fd.wallet.map(hsh)
    Fd.to_parquet(OUT / "step05" / "real_findings_with_addresses.parquet", index=False)   # interim only (raw addresses)
    pub = Fd.drop(columns=["wallet"])
    pub.to_parquet(PROC / "wallet_findings.parquet", index=False)
    log.info("findings (any procedure, q<=0.10, cal or raw): %d wallets", len(pub))
    # pairs
    pout = []
    for fam in ("main", "cshort"):
        y = P[P.fam == fam].reset_index(drop=True)
        for h in HS_REAL:
            for q in QL:
                for (t, proc), r in procedures_pairs(y, h, q).items():
                    if proc != "n_testable_tarone": y[f"f_{h}_{proc}_{q}"] = r
        sel = y[[c_ for c_ in y.columns if c_.startswith("f_") and c_.endswith("_0.1")]].any(axis=1)
        pout.append(y[sel])
    Pd = pd.concat(pout, ignore_index=True); Pd["addr_hash"] = Pd.wallet.map(hsh)
    Pd.drop(columns=["wallet"]).to_parquet(PROC / "pair_findings.parquet", index=False)
    log.info("pair findings (q<=0.10): %d", len(Pd))


if __name__ == "__main__":
    free = shutil.disk_usage(ROOT).free / 2**30
    log.info("mode %s, free disk %.1f GB", mode, free)
    if free < 15:
        log.error("less than 15 GB free -> stop"); sys.exit(2)
    {"null": mode_null, "validate": mode_validate, "power": mode_power, "real": mode_real}[mode]()
