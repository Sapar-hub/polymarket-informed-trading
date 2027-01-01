"""Stage 1, step 5.6: group test of an outcome-free profile (decision #57).

Profile G: entry bets, not crypto_short, category in {military_geopolitics, us_politics}, market_type deadline_resolved,
fresh wallet at the position (wallet_age_days < 7, n_prior_markets <= 3, both prior-only), raw entry p <= 0.35,
stake >= $1000, entry side first bought as taker.
S = sum stake (y - p_H0) over the whole group (primary), count version sum (y - p_H0) and ACAT(stake, count) secondary.
H0: every bet wins with prob <= p_H0 (default p_max). Bets of different wallets on one market share its outcome; the market's
YES prob under H0 is the worst admissible value (min p_H0 on the side the statistic favours). Within an event: negRisk law
(mutually exclusive) when negRisk and sum q <= 1, otherwise comonotone over markets (conservative); events independent.
Tails: stake -> exact enumeration if small, else conservative lattice DP; count -> exact DP.
Outputs: reports/tables/group_test{,_null,_power}.csv, reports/tables/group_test_bets_summary.csv
"""
from __future__ import annotations
import sys, math
import numpy as np, pandas as pd
from scipy import stats as sst
from common import ROOT, cfg, con, logger
import tests_lib as TL

c = cfg(); db = con(c); log = logger("stage1_step05e")
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]
TS = c["tests"]; EPS = TS["p_clip"]; SEED = c["seed"]; PP = c["positions"]
mode = sys.argv[1] if len(sys.argv) > 1 else "real"
# unit: "first_event" (corrected primary, decision #58): the first qualifying bet of each event (a stopping time -> under H0
#       y ~ Bern(p_true <= p_max) given the information at that time); "minq" = pre-registered #57 version (all bets, shared
#       market outcome with q = min p_max) -- invalid: it treats the true probability as constant over time (anti-conservative)
UNIT = sys.argv[2] if len(sys.argv) > 2 else "first_event"
SUF = "" if UNIT == "first_event" else "_" + UNIT

_gsf = OUT.parent / "gamma_game_start.parquet"
if _gsf.exists():
    gs = pd.read_parquet(_gsf); gs["start"] = gs.game_start.fillna(gs.event_start)
else:  # null / power modes use profile G only (no sports); real mode needs the game starts
    assert mode != "real", "gamma_game_start.parquet missing (src/ingest/fetch_gamma_game_start.py)"
    gs = pd.DataFrame({"condition_id": pd.Series(dtype=str), "start": pd.Series(dtype="datetime64[ns, UTC]")})
db.register("gs", gs[["condition_id", "start"]])
ALL = db.sql(f"""select p.wallet, p.market_id, p.event_id, coalesce(p.neg_risk, 0)::int8 nr, p.category, p.market_type,
    p.entry_token::int8 tok, least(greatest(p.entry_p, {EPS}), {1 - EPS}) p_raw, least(greatest(p.p_cal_entry, {EPS}), {1 - EPS}) p_cal,
    p.entry_y::int8 y, p.entry_usdc stake, p.entry_first_ts, year(p.entry_first_ts::timestamptz) yr, u.question, u.close_ts, u.planned_end_sii,
    coalesce(case when p.entry_token = 1 then r.first1_taker else r.first2_taker end, false) taker_first,
    coalesce(p.entry_first_ts::timestamptz >= g.start, false) inplay, g.start game_start
  from read_parquet('{PROC}/positions_A/*.parquet') p join '{PROC}/markets_universe.parquet' u using(market_id)
  left join '{OUT}/wm_roles_A.parquet' r using(wallet, market_id)
  left join gs g on g.condition_id = u.condition_id
  where not coalesce(p.crypto_short, false) and p.wallet_age_days < {PP['fresh_age_days']} and p.n_prior_markets <= {PP['fresh_max_markets']}
    and p.entry_p <= {PP['longshot_p']} and p.entry_usdc >= 1000""").df()
ALL["p_max"] = np.maximum(ALL.p_raw, ALL.p_cal)
if ALL.entry_first_ts.dt.tz is None: ALL["entry_first_ts"] = ALL.entry_first_ts.dt.tz_localize("UTC")  # TIMESTAMPTZ_NS arrives naive (UTC)
log.info("fresh longshot >= $1000 bets (all categories): %d", len(ALL))


def profile(cats, deadline=True, taker=True, pregame=False):
    m = ALL.category.isin(cats)
    if deadline: m &= ALL.market_type == "deadline_resolved"
    if taker: m &= ALL.taker_first
    if pregame: m &= ~ALL.inplay
    d = ALL[m]
    if UNIT == "first_event":
        d = d.sort_values(["event_id", "entry_first_ts", "market_id", "wallet"]).drop_duplicates("event_id")
    return d.sort_values(["event_id", "market_id", "wallet"]).reset_index(drop=True)


def _atoms(d, p, w):
    """event-level atoms for statistic sum w (y - p); returns gstart, aprob, aval, awin and per-bet market index."""
    ev = d.event_id.values; mk = d.market_id.values; tok = d.tok.values; nr = d.nr.values
    n = len(d); key_g = np.r_[True, ev[1:] != ev[:-1]]
    gstart = np.r_[np.flatnonzero(key_g), n].astype(np.int64); G = gstart.size - 1
    aprob = np.zeros(n + G); aval = np.zeros(n + G); awin = np.zeros(n + G, np.int64)
    mean = w * p
    for g in range(G):
        a, b = gstart[g], gstart[g + 1]; o = a + g
        mks, inv = np.unique(mk[a:b], return_inverse=True); M = len(mks)
        t = tok[a:b]; ww = w[a:b]; pp = p[a:b]
        vY = np.zeros(M); vN = np.zeros(M); nY = np.zeros(M, np.int64); nN = np.zeros(M, np.int64); q = np.zeros(M)
        for j in range(M):
            s = inv == j; yes = s & (t == 1); no = s & (t == 2)
            vY[j] = ww[yes].sum(); vN[j] = ww[no].sum(); nY[j] = yes.sum(); nN[j] = no.sum()
            if vY[j] >= vN[j]: q[j] = min(1.0, pp[yes].min()) if yes.any() else 0.0
            else: q[j] = max(0.0, 1.0 - pp[no].min())
        base = -mean[a:b].sum()
        if nr[a] == 1 and M >= 2 and q.sum() <= 1.0:
            for j in range(M):  # market j is the YES one
                aprob[o + j] = q[j]; aval[o + j] = base + vY[j] + vN.sum() - vN[j]; awin[o + j] = nY[j] + nN.sum() - nN[j]
            aprob[o + M] = max(0.0, 1.0 - q.sum()); aval[o + M] = base + vN.sum(); awin[o + M] = nN.sum()
        else:
            fav_yes = vY >= vN
            pi = np.where(fav_yes, q, 1 - q)
            hi = np.where(fav_yes, vY, vN); lo = np.where(fav_yes, vN, vY)
            nhi = np.where(fav_yes, nY, nN); nlo = np.where(fav_yes, nN, nY)
            idx = np.argsort(pi); prev = 0.0
            for j in range(M + 1):  # U in [pi_(j-1), pi_(j)): markets of rank >= j get the favoured outcome
                top = pi[idx[j]] if j < M else 1.0
                aprob[o + j] = max(0.0, top - prev); prev = max(prev, top)
                fav = np.zeros(M, bool); fav[idx[j:]] = True
                aval[o + j] = base + hi[fav].sum() + lo[~fav].sum(); awin[o + j] = nhi[fav].sum() + nlo[~fav].sum()
    return gstart, aprob, aval, awin


def group_p(d, y, h="max"):
    p = d[f"p_{h}"].values.astype(float); st = d.stake.values.astype(float); yf = y.astype(float)
    gstart, aps, avs, _ = _atoms(d, p, st)
    _, apn, avn, awn = _atoms(d, p, np.ones(len(d)))
    G = gstart.size - 1; s_obs = float((st * (yf - p)).sum()); wins = int(y.sum())
    var = 0.0; combos = 1.0
    for g in range(G):
        o = gstart[g] + g; na = gstart[g + 1] - gstart[g] + 1
        _, E, V = TL._group_stats(o, na, aps, avs, 0.0); var += V
        combos *= max(1, (aps[o:o + na] > 0).sum())
    if combos <= TS["stake_enum_max"]:
        ps = TL.stake_exact(0, G, gstart, aps, avs, s_obs, TS["stake_enum_max"])
    else:
        ps = TL.stake_lattice(0, G, gstart, aps, avs, s_obs, math.sqrt(var), 1 << 20, 0.01)
    pn = TL.count_exact(0, G, gstart, apn, awn, wins)
    return {"n_bets": len(d), "n_wallets": d.wallet.nunique(), "n_markets": d.market_id.nunique(), "n_events": G,
            "stake": st.sum(), "wins": wins, "exp_wins": float(p.sum()), "S_stake": s_obs, "S_rel": s_obs / st.sum(),
            "sd_stake": math.sqrt(var), "z_stake": s_obs / math.sqrt(var) if var > 0 else np.nan,
            "p_stake": ps, "p_count": pn, "p_acat": float(TL.acat2(max(ps, 1e-300), max(pn, 1e-300)))}


def draw_null_A(d, h, rng):
    """y under H0: per market YES ~ q (the test's worst-case q); negRisk events exclusive if sum q <= 1 (else comonotone),
    others independent across markets."""
    p = d[f"p_{h}"].values; st = d.stake.values
    y = np.zeros(len(d), np.int8)
    for ev, g in d.groupby("event_id", sort=False):
        ii = g.index.values; mks, inv = np.unique(g.market_id.values, return_inverse=True); M = len(mks)
        q = np.zeros(M)
        for j in range(M):
            s = inv == j; yes = s & (g.tok.values == 1); no = s & (g.tok.values == 2)
            vY = st[ii][yes].sum(); vN = st[ii][no].sum()
            q[j] = (min(1.0, p[ii][yes].min()) if yes.any() else 0.0) if vY >= vN else max(0.0, 1.0 - p[ii][no].min())
        if g.nr.values[0] == 1 and M >= 2:
            if q.sum() <= 1:
                k = rng.choice(M + 1, p=np.r_[q, max(0, 1 - q.sum())] / max(1.0, q.sum() + max(0, 1 - q.sum())))
                yes_m = np.arange(M) == k
            else:
                u = rng.random(); yes_m = u < q
        else:
            yes_m = rng.random(M) < q
        y[ii] = np.where(g.tok.values == 1, yes_m[inv], ~yes_m[inv]).astype(np.int8)
    return y


def drop_top(d, h, k):
    p = d[f"p_{h}"].values
    contrib = pd.Series(d.stake.values * (d.y.values - p)).groupby(d.event_id.values).sum().sort_values(ascending=False)
    top = contrib.index[:k]
    return d[~d.event_id.isin(top)].reset_index(drop=True), list(top)


def mode_real():
    MIL, POL = "military_geopolitics", "us_politics"
    specs = [("G", [MIL, POL], {}), ("G_military", [MIL], {}), ("G_us_politics", [POL], {}),
             ("ctrl_sports_pregame", ["sports"], {"pregame": True}), ("ctrl_entertainment", ["entertainment"], {}),
             ("ctrl_sports_all", ["sports"], {}),
             ("G_no_taker_filter", [MIL, POL], {"taker": False}), ("G_any_market_type", [MIL, POL], {"deadline": False})]
    rows = []; summ = []
    for name, cats, kw in specs:
        d = profile(cats, **kw)
        if name.startswith("ctrl") and len(d) < 30:  # decision #57: thin control -> also without the deadline filter
            specs.append((name + "_any_market_type", cats, {**kw, "deadline": False}))
        if not len(d): rows.append({"group": name, "n_bets": 0}); continue
        for h in ("max", "raw", "cal"):
            rows.append({"group": name, "h0": h, "split": "all", **group_p(d, d.y.values, h)})
        for yr, dy in d.groupby("yr"):
            rows.append({"group": name, "h0": "max", "split": f"year_{yr}", **group_p(dy.reset_index(drop=True), dy.y.values, "max")})
        for k in (1, 3):
            dd, top = drop_top(d, "max", k)
            if len(dd): rows.append({"group": name, "h0": "max", "split": f"drop_top{k}_events", "dropped": ";".join(map(str, top)),
                                     **group_p(dd, dd.y.values, "max")})
        if name == "G":
            bs = d.assign(win=d.y, excess=d.stake * (d.y - d.p_max), h_to_close=(d.close_ts - d.entry_first_ts).dt.total_seconds() / 3600)
            ev = bs.groupby(["category", "event_id"]).agg(question=("question", "first"), n_bets=("y", "size"), n_wallets=("wallet", "nunique"),
                                                         stake=("stake", "sum"), wins=("y", "sum"), exp_wins=("p_max", "sum"),
                                                         excess=("excess", "sum"), first_entry=("entry_first_ts", "min"), med_h_to_close=("h_to_close", "median"),
                                                         close=("close_ts", "max")).reset_index().sort_values("excess", ascending=False)
            ev.to_csv(TAB / f"group_test_G_events{SUF}.csv", index=False)
        log.info("%s: %d bets", name, len(d))
    out = pd.DataFrame(rows); out.to_csv(TAB / f"group_test{SUF}.csv", index=False)
    log.info("group test:\n%s", out[[c_ for c_ in ("group", "h0", "split", "n_bets", "n_wallets", "n_events", "stake", "wins", "exp_wins",
                                                   "S_rel", "z_stake", "p_stake", "p_count", "p_acat") if c_ in out]].to_string())


def mode_null():
    rng = np.random.default_rng(SEED + 57)
    d = profile(["military_geopolitics", "us_politics"])
    rows = []
    for r in range(100):
        y = draw_null_A(d, "max", rng)
        rows.append({"rep": r, **group_p(d, y, "max")})
    x = pd.DataFrame(rows); x.to_csv(TAB / f"group_test_null{SUF}.csv", index=False)
    for col in ("p_stake", "p_count", "p_acat"):
        log.info("null %s: share <= 0.05 %.3f, <= 0.10 %.3f, mean %.3f, KS vs U(0,1) p %.3f", col, (x[col] <= 0.05).mean(),
                 (x[col] <= 0.10).mean(), x[col].mean(), sst.kstest(x[col], "uniform").pvalue)


def mode_power():
    rng = np.random.default_rng(SEED + 58)
    d = profile(["military_geopolitics", "us_politics"]); pool = d.reset_index(drop=True)
    rows = []
    for n_orca in tuple(int(x) for x in __import__("os").environ.get("ORCA_N", "50,100,200").split(",")):
        for pi in (0.8, 1.0, "lucky"):
            res = []
            for r in range(200):
                y0 = draw_null_A(d, "max", rng)
                syn = []; ys = []
                for i in range(n_orca):
                    k = int(rng.integers(1, 4)); src = pool.iloc[rng.integers(len(pool), size=k)].copy()
                    src["wallet"] = f"orca{i}"; src["event_id"] = [f"syn{i}_{j}" for j in range(k)]; src["market_id"] = src.event_id
                    src["nr"] = 0; src["stake"] = np.exp(rng.uniform(np.log(2500), np.log(50000), k))
                    inf = rng.random(k) < (0.0 if pi == "lucky" else pi)
                    ys.append(np.where(inf, 1, rng.random(k) < src.p_max.values).astype(np.int8)); syn.append(src)
                dd = pd.concat([d, *syn], ignore_index=True); yy = np.r_[y0, np.concatenate(ys)]
                o = np.lexsort((dd.wallet.values, dd.market_id.values, dd.event_id.values)); dd = dd.iloc[o].reset_index(drop=True); yy = yy[o]
                res.append(group_p(dd, yy, "max"))
            x = pd.DataFrame(res)
            rows.append({"n_orca": n_orca, "pi": pi, "reps": len(x), **{f"power_{t}_0.05": (x[f"p_{t}"] <= 0.05).mean() for t in ("stake", "count", "acat")},
                         **{f"power_{t}_0.01": (x[f"p_{t}"] <= 0.01).mean() for t in ("stake", "count", "acat")}})
            log.info("power %s", rows[-1])
    pd.DataFrame(rows).to_csv(TAB / f"group_test_power{SUF}{__import__('os').environ.get('ORCA_SUF', '')}.csv", index=False)


if __name__ == "__main__":
    {"real": mode_real, "null": mode_null, "power": mode_power}[mode]()
