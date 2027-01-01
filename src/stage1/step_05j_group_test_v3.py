"""Stage 1, step 5.6 v3: clustered group test of profile G over ALL its bets (decision #61, pre-registered 11.12 before running).

Units: every entry bet of profile G (filters as in #57/#58, no "first in event" rule), each with its own p (H0 p_max primary; p_cal, p_raw).
T_e = sum over the event's bets of stake * (y - p). Under H0 E[T_e] <= 0, events independent.
t = sum T_e / sqrt(sum T_e^2) (one-sided); p_norm = 1 - Phi(t) (primary); p_wcb = wild cluster bootstrap, Rademacher signs per cluster, B = 9999.
Secondary clusters: category x ISO week of market close. Leave-one-event-out: top-5 events by |T_e|, one at a time and all five.
Null checks: null_A (law of #57, q = min p per market; E[T_e] < 0) and null_M (exact zero mean, one U per event), 1000 reps each.
Usage: step_05j_group_test_v3.py [real|null]
Outputs: reports/tables/group_test_v3.csv, group_test_v3_events.csv, group_test_v3_loo.csv, group_test_v3_null.csv
"""
from __future__ import annotations
import sys
import numpy as np, pandas as pd
from scipy import stats as sst
from common import ROOT, cfg, con, logger

c = cfg(); db = con(c); log = logger("stage1_step05j")
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]
EPS = c["tests"]["p_clip"]; SEED = c["seed"]; PP = c["positions"]
B = 9999
mode = sys.argv[1] if len(sys.argv) > 1 else "real"
import os  # decision #63: UNIV=v3 -> universe v3 (positions_A + positions_A_v3add, markets_universe_v3, roles of both); outputs *_u3
U3 = os.environ.get("UNIV", "v2") == "v3"; SUF = "_u3" if U3 else ""
POS = f"['{PROC}/positions_A/*.parquet', '{PROC}/positions_A_v3add/*.parquet']" if U3 else f"'{PROC}/positions_A/*.parquet'"
MKU = f"{PROC}/markets_universe_v3.parquet" if U3 else f"{PROC}/markets_universe.parquet"
ROLES = (f"(select * from '{OUT}/wm_roles_A.parquet' union all select * from '{OUT}/wm_roles_A_v3add.parquet')" if U3
         else f"'{OUT}/wm_roles_A.parquet'")
MIL, POL = "military_geopolitics", "us_politics"

gs = pd.read_parquet(OUT.parent / "gamma_game_start.parquet"); gs["start"] = gs.game_start.fillna(gs.event_start)
db.register("gs", gs[["condition_id", "start"]])
ALL = db.sql(f"""select p.wallet, p.market_id, p.event_id, coalesce(p.neg_risk, 0)::int8 nr, p.category, p.market_type,
    p.entry_token::int8 tok, least(greatest(p.entry_p, {EPS}), {1 - EPS}) p_raw, least(greatest(p.p_cal_entry, {EPS}), {1 - EPS}) p_cal,
    p.entry_y::int8 y, p.entry_usdc stake, p.entry_first_ts, u.question, u.close_ts,
    coalesce(case when p.entry_token = 1 then r.first1_taker else r.first2_taker end, false) taker_first,
    coalesce(p.entry_first_ts::timestamptz >= g.start, false) inplay
  from read_parquet({POS}) p join '{MKU}' u using(market_id)
  left join {ROLES} r using(wallet, market_id)
  left join gs g on g.condition_id = u.condition_id
  where not coalesce(p.crypto_short, false) and p.wallet_age_days < {PP['fresh_age_days']} and p.n_prior_markets <= {PP['fresh_max_markets']}
    and p.entry_p <= {PP['longshot_p']} and p.entry_usdc >= 1000""").df()
ALL["p_max"] = np.maximum(ALL.p_raw, ALL.p_cal)
ALL["close_ts"] = pd.to_datetime(ALL.close_ts, utc=True)
iso = ALL.close_ts.dt.isocalendar()
ALL["week_cl"] = ALL.category + "_" + iso.year.astype(str) + "w" + iso.week.astype(str)
log.info("fresh longshot >= $1000 bets (all categories): %d", len(ALL))


def profile(cats, deadline=True, taker=True, pregame=False):
    m = ALL.category.isin(cats)
    if deadline: m &= ALL.market_type == "deadline_resolved"
    if taker: m &= ALL.taker_first
    if pregame: m &= ~ALL.inplay
    return ALL[m].sort_values(["event_id", "market_id", "wallet"]).reset_index(drop=True)


def cluster_T(d, y, h, cl="event_id"):
    x = d.stake.values * (y - d[f"p_{h}"].values)
    return pd.Series(x).groupby(d[cl].values).sum()


def tstat(T, rng, b=B):
    T = np.asarray(T, float); den = np.sqrt((T ** 2).sum())
    if den == 0: return np.nan, np.nan, np.nan
    t = T.sum() / den
    ge = 0; left = b
    while left > 0:  # chunks keep the sign matrix small for control groups with thousands of events
        k = min(left, max(1, 2_000_000 // T.size)); s = rng.integers(0, 2, (k, T.size), dtype=np.int8) * 2 - 1
        ge += int(((s @ T) / den >= t - 1e-12).sum()); left -= k
    return t, float(sst.norm.sf(t)), (1 + ge) / (b + 1)


def summary(d, y, h, rng, cl="event_id"):
    T = cluster_T(d, y, h, cl); p = d[f"p_{h}"].values
    t, pn, pw = tstat(T.values, rng)
    return {"n_bets": len(d), "n_wallets": d.wallet.nunique(), "n_events": d.event_id.nunique(), "n_clusters": T.size,
            "stake": d.stake.sum(), "wins": int(y.sum()), "exp_wins": float(p.sum()), "S": float(T.sum()), "S_rel": float(T.sum() / d.stake.sum()),
            "t": t, "p_norm": pn, "p_wcb": pw, "top_cluster_share_of_S": float(T.max() / T.sum()) if T.sum() > 0 else np.nan}


def mode_real():
    rng = np.random.default_rng(SEED + 61)
    specs = [("G", [MIL, POL], {}), ("G_military", [MIL], {}), ("G_us_politics", [POL], {}),
             ("ctrl_sports_pregame", ["sports"], {"pregame": True}), ("ctrl_entertainment", ["entertainment"], {}),
             ("ctrl_sports_all", ["sports"], {}), ("G_no_taker_filter", [MIL, POL], {"taker": False}),
             ("G_any_market_type", [MIL, POL], {"deadline": False}),
             ("ctrl_sports_pregame_any_market_type", ["sports"], {"pregame": True, "deadline": False}),
             ("ctrl_entertainment_any_market_type", ["entertainment"], {"deadline": False}),
             ("Gcrypto", ["crypto"], {}), ("Gcrypto_no_taker_filter", ["crypto"], {"taker": False})]  # #63: rank of the Axiom event
    rows = []; loo = []
    for name, cats, kw in specs:
        d = profile(cats, **kw)
        if not len(d): rows.append({"group": name, "n_bets": 0}); continue
        for h in ("max", "cal", "raw"):
            rows.append({"group": name, "h0": h, "cluster": "event", **summary(d, d.y.values, h, rng)})
        rows.append({"group": name, "h0": "max", "cluster": "category_week", **summary(d, d.y.values, "max", rng, "week_cl")})
        if name in ("G", "G_military", "G_us_politics", "G_no_taker_filter"):
            for h in ("max", "cal"):
                T = cluster_T(d, d.y.values, h); top = T.abs().sort_values(ascending=False).index[:5]
                for i, e in enumerate(top):
                    dd = d[d.event_id != e]
                    loo.append({"group": name, "h0": h, "dropped": e, "rank_abs": i + 1, "T_e": T[e],
                                "question": d.loc[d.event_id == e, "question"].iloc[0], **summary(dd, dd.y.values, h, rng)})
                dd = d[~d.event_id.isin(top)]
                loo.append({"group": name, "h0": h, "dropped": ";".join(top), "rank_abs": 0, "T_e": T[top].sum(),
                            "question": "all top-5", **summary(dd, dd.y.values, h, rng)})
        if name in ("G", "G_no_taker_filter", "Gcrypto", "Gcrypto_no_taker_filter"):
            ev = (d.assign(x_max=d.stake * (d.y - d.p_max), x_cal=d.stake * (d.y - d.p_cal))
                  .groupby(["category", "event_id"]).agg(question=("question", "first"), n_bets=("y", "size"), n_wallets=("wallet", "nunique"),
                                                          stake=("stake", "sum"), wins=("y", "sum"), exp_wins=("p_max", "sum"),
                                                          T_max=("x_max", "sum"), T_cal=("x_cal", "sum"), first_entry=("entry_first_ts", "min"),
                                                          last_close=("close_ts", "max")).reset_index())
            ev["rank_T_max"] = ev.T_max.rank(ascending=False, method="min").astype(int)
            ev["pct_T_max"] = ev.T_max.rank(pct=True)
            ev["rank_T_cal"] = ev.T_cal.rank(ascending=False, method="min").astype(int)
            ev.sort_values("T_max", ascending=False).to_csv(TAB / f"group_test_v3_events{SUF}{'' if name == 'G' else '_' + name}.csv", index=False)
        log.info("%s: %d bets, %d events", name, len(d), d.event_id.nunique())
    out = pd.DataFrame(rows); out.to_csv(TAB / f"group_test_v3{SUF}.csv", index=False)
    pd.DataFrame(loo).to_csv(TAB / f"group_test_v3_loo{SUF}.csv", index=False)
    log.info("v3:\n%s", out[[k for k in ("group", "h0", "cluster", "n_bets", "n_events", "n_clusters", "stake", "wins", "exp_wins", "S_rel", "t",
                                         "p_norm", "p_wcb", "top_cluster_share_of_S") if k in out]].to_string())
    log.info("LOO:\n%s", pd.DataFrame(loo)[["group", "h0", "rank_abs", "dropped", "T_e", "question", "S_rel", "t", "p_norm", "p_wcb"]].to_string())


def draw_null_A(d, h, rng):  # as step_05e: per market YES ~ q (worst-case q = min p on the favoured side)
    p = d[f"p_{h}"].values; st = d.stake.values; y = np.zeros(len(d), np.int8)
    for ev, g in d.groupby("event_id", sort=False):
        ii = g.index.values; mks, inv = np.unique(g.market_id.values, return_inverse=True); M = len(mks); q = np.zeros(M)
        for j in range(M):
            s = inv == j; yes = s & (g.tok.values == 1); no = s & (g.tok.values == 2)
            vY = st[ii][yes].sum(); vN = st[ii][no].sum()
            q[j] = (min(1.0, p[ii][yes].min()) if yes.any() else 0.0) if vY >= vN else max(0.0, 1.0 - p[ii][no].min())
        if g.nr.values[0] == 1 and M >= 2:
            if q.sum() <= 1:
                k = rng.choice(M + 1, p=np.r_[q, max(0, 1 - q.sum())] / max(1.0, q.sum() + max(0, 1 - q.sum()))); yes_m = np.arange(M) == k
            else:
                yes_m = rng.random() < q
        else:
            yes_m = rng.random(M) < q
        y[ii] = np.where(g.tok.values == 1, yes_m[inv], ~yes_m[inv]).astype(np.int8)
    return y


def draw_null_M(d, h, rng):  # exact zero mean per bet, one uniform per event (comonotone within the event)
    p = d[f"p_{h}"].values; codes, uniq = pd.factorize(d.event_id); u = rng.random(len(uniq))[codes]
    return np.where(d.tok.values == 1, u < p, u > 1 - p).astype(np.int8)


def mode_null():
    d = profile([MIL, POL]); rows = []
    for law, f in (("null_A", draw_null_A), ("null_M", draw_null_M)):
        rng = np.random.default_rng(SEED + 610 + len(law))
        for r in range(1000):
            y = f(d, "max", rng); T = cluster_T(d, y, "max")
            t, pn, pw = tstat(T.values, rng)
            rows.append({"law": law, "rep": r, "S": T.sum(), "t": t, "p_norm": pn, "p_wcb": pw})
        x = pd.DataFrame(rows); x = x[x.law == law]
        for col in ("p_norm", "p_wcb"):
            log.info("%s %s: share <= 0.05 %.3f, <= 0.01 %.3f, <= 0.10 %.3f, mean S %.0f", law, col, (x[col] <= 0.05).mean(),
                     (x[col] <= 0.01).mean(), (x[col] <= 0.10).mean(), x.S.mean())
    pd.DataFrame(rows).to_csv(TAB / f"group_test_v3_null{SUF}.csv", index=False)


def mode_power():
    """#63: background = real G bets with y ~ null_M under H0 h; synthetic Orca bets join (a) distinct random G events, (b) one random event."""
    d = profile([MIL, POL]); E = d.event_id.unique(); rng = np.random.default_rng(SEED + 63); rows = []
    for h in ("max", "cal"):
        ph = d[f"p_{h}"].values
        for place in ("spread", "one_event"):
            for n in (5, 10, 20, 50):
                for pi in (0.8, 1.0, 0.0):
                    res = []
                    for r in range(200):
                        y0 = draw_null_M(d, h, rng); T = cluster_T(d, y0, h)
                        k = rng.integers(1, 4, n); K = int(k.sum())
                        ps = ph[rng.integers(len(d), size=K)]; st = np.exp(rng.uniform(np.log(2500), np.log(50000), K))
                        ys = np.where(rng.random(K) < pi, 1, (rng.random(K) < ps).astype(int))
                        if place == "spread": ev = np.concatenate([rng.choice(E, kk, replace=False) for kk in k])
                        else: ev = np.repeat(rng.choice(E), K)
                        T = T.add(pd.Series(st * (ys - ps)).groupby(ev).sum(), fill_value=0)
                        t, pn, pw = tstat(T.values, rng, b=999)
                        res.append((pn, pw, T.sum()))
                    x = np.array(res)
                    rows.append({"h0": h, "placement": place, "n_orca": n, "pi": pi, "reps": len(x),
                                 "power_norm_0.05": (x[:, 0] <= 0.05).mean(), "power_wcb_0.05": (x[:, 1] <= 0.05).mean(),
                                 "power_norm_0.01": (x[:, 0] <= 0.01).mean(), "mean_S": x[:, 2].mean()})
                    log.info("power %s", rows[-1])
    pd.DataFrame(rows).to_csv(TAB / f"group_test_v3_power{SUF}.csv", index=False)


if __name__ == "__main__":
    {"real": mode_real, "null": mode_null, "power": mode_power}[mode]()
