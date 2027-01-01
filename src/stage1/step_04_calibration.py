"""Stage 1, step 4: market calibration + expanding-window recalibration p -> p_cal.

One record per trades row (variant A), in the frame of token index 0 (sii.token1):
  p0 = price if row token is token1 else 1 - price;  y0 = outcome of token1;  usdc = price * quantity.
Rows are folded into cells (market x 200 price bins x horizon x taker_mm x year) holding exact sums,
so Brier / log-loss / ECE are exact, bootstrap resamples markets (Poisson weights), and the
favourite-longshot logit regression y ~ logit(p) uses cluster-robust (market) SEs.
Recalibration: Platt y ~ a + b*logit(p) per (category, horizon), fit for month m only on
markets with close_ts < start of m; first burn_in months -> p_cal = p.
Outputs: data/interim/stage1/calib_cells.parquet, reports/figures/calibration_*.png,
reports/tables/calibration_metrics.csv, calibration_flb.csv, data/processed/calibrator_by_month.pkl,
p_cal (net position) and p_cal_entry (entry bet) in data/processed/positions_{A,B}/*.parquet
"""
from __future__ import annotations
import os, pickle
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from common import ROOT, cfg, con, trades_sql, logger

c = cfg(); db = con(c); log = logger("stage1_step04"); T = trades_sql(c)
OUT = ROOT / c["paths"]["interim"]; PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]; FIG = ROOT / c["paths"]["figures"]
FIG.mkdir(parents=True, exist_ok=True)
K = c["calibration"]; NB = K["n_bins"]; EPS = 1e-3
HZ_EDGES = K["horizons_hours"]  # [1, 24, 168, 720]
HZ_LABELS = ["<1h", "1-24h", "1-7d", "7-30d", ">30d"]
rng = np.random.default_rng(c["seed"])

# ------------------------------------------------------------------ cells (heavy, cached)
cells_f = OUT / "calib_cells.parquet"
if not cells_f.exists():
    db.execute(f"""create temp table um as select m.market_id, m.token1, m.y1, m.close_ts from '{PROC}/markets_universe.parquet' u
                   join (select market_id, token1, y1, close_ts from '{OUT}/markets_all.parquet') m using(market_id)""")
    db.execute(f"create temp table mmw as select wallet, is_mm_like from '{OUT}/wallets_A.parquet' where is_mm_like")
    hz_case = "case " + " ".join(f"when h < {e} then {i}" for i, e in enumerate(HZ_EDGES)) + f" else {len(HZ_EDGES)} end"
    parts = OUT / "calib_cells_parts"; parts.mkdir(exist_ok=True)
    days = db.sql(f"select distinct year, month, day from {T} order by all").fetchall()
    ddir = parts / "day"; ddir.mkdir(exist_ok=True)
    AGGC = """market_id, yr, hz, taker_mm, pb, any_value(y) y, sum(n) n, sum(sp) sp, sum(sp2) sp2, sum(slp) slp, sum(sl1p) sl1p, sum(slg) slg,
        sum(w) w, sum(wp) wp, sum(wp2) wp2, sum(wlp) wlp, sum(wl1p) wl1p, sum(wlg) wlg"""
    for y, mo in sorted({(a, b) for a, b, _ in days}):
        pf = parts / f"{y}-{mo}.parquet"
        if pf.exists(): continue
        # per day (a month at a time overflowed temp in Dec 2025 - Mar 2026), then fold days into the month part
        for _, _, dd in [x for x in days if x[0] == y and x[1] == mo]:
            df_ = ddir / f"{y}-{mo}-{dd}.parquet"
            if df_.exists(): continue
            db.execute(f"""copy (
              with r as (select t.market_id, um.y1,
                  least(greatest(case when t.prediction_id = um.token1 then t.price else 1 - t.price end, {EPS}), {1-EPS}) p0,
                  t.price * t.quantity usdc, (epoch(um.close_ts) - epoch(t.timestamp::timestamptz))/3600 h,
                  (mmw.wallet is not null) taker_mm, {y} yr
                from (select * from {T} where year={y} and month='{mo}' and day='{dd}') t join um using(market_id) left join mmw on mmw.wallet = t.taker_address)
              select market_id, yr, {hz_case} hz, taker_mm, least(floor(p0*200), 199)::int pb, any_value(y1) y,
                count(*) n, sum(p0) sp, sum(p0*p0) sp2, sum(ln(p0)) slp, sum(ln(1-p0)) sl1p, sum(ln(p0/(1-p0))) slg,
                sum(usdc) w, sum(usdc*p0) wp, sum(usdc*p0*p0) wp2, sum(usdc*ln(p0)) wlp, sum(usdc*ln(1-p0)) wl1p, sum(usdc*ln(p0/(1-p0))) wlg
              from r group by all) to '{df_}' (format parquet)""")
        db.execute(f"copy (select {AGGC} from read_parquet('{ddir}/{y}-{mo}-*.parquet') group by market_id, yr, hz, taker_mm, pb) to '{pf}' (format parquet)")
        for f in ddir.glob(f"{y}-{mo}-*.parquet"): f.unlink()
        log.info("cells %d-%s", y, mo)
    db.execute(f"""copy (select market_id, yr, hz, taker_mm, pb, any_value(y) y, sum(n) n, sum(sp) sp, sum(sp2) sp2, sum(slp) slp, sum(sl1p) sl1p, sum(slg) slg,
        sum(w) w, sum(wp) wp, sum(wp2) wp2, sum(wlp) wlp, sum(wl1p) wl1p, sum(wlg) wlg from read_parquet('{parts}/*.parquet') group by all)
        to '{cells_f}' (format parquet)""")

# load lean (38M cells): every string -> small int code in DuckDB (object strings in pandas took >20 GB)
mkc = db.sql(f"select market_id, category, market_type, strftime(close_ts, '%Y-%m') res_month, yes_no, event_id from '{PROC}/markets_universe.parquet' order by market_id").df()
CATS = sorted(mkc.category.dropna().unique()); MTYPES = sorted(mkc.market_type.dropna().unique()); RMS = sorted(mkc.res_month.dropna().unique())
mkc = mkc.assign(mid=np.arange(len(mkc), dtype=np.int32), cat_c=pd.Categorical(mkc.category, CATS).codes.astype(np.int8),
                 mt_c=pd.Categorical(mkc.market_type, MTYPES).codes.astype(np.int8), rm_c=pd.Categorical(mkc.res_month, RMS).codes.astype(np.int16))
mkc["eid"] = mkc.event_id.astype("category").cat.codes.astype(np.int32)
db.register("mkc", mkc[["market_id", "mid", "cat_c", "mt_c", "rm_c", "yes_no", "eid"]])
cl = db.sql(f"""select mkc.mid, c.yr::int16 yr, c.hz::int8 hz, c.taker_mm, c.pb::int16 pb, (c.pb // {200 // NB})::int8 b20, c.y::int8 y,
    c.n::double n, c.sp, c.sp2, c.slp, c.sl1p, c.slg, c.w, c.wp, c.wp2, c.wlp, c.wl1p, c.wlg, mkc.cat_c, mkc.mt_c, mkc.rm_c, mkc.yes_no, mkc.eid
  from '{cells_f}' c join mkc using(market_id)""").df()
del mkc
cl["category"] = pd.Categorical.from_codes(cl.pop("cat_c"), CATS)
cl["market_type"] = pd.Categorical.from_codes(cl.pop("mt_c"), MTYPES)
cl["res_month"] = pd.Categorical.from_codes(cl.pop("rm_c"), RMS)
cl["ny"] = cl.n * cl.y; cl["wy"] = cl.w * cl.y  # precomputed once: avoids full-frame copies in every slice
log.info("cells: %d rows, %d markets, %d trades, %.3g usdc", len(cl), cl.mid.nunique(), cl.n.sum(), cl.w.sum())

# ------------------------------------------------------------------ metrics
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d; half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return centre - half, centre + half

def reliability(d: pd.DataFrame, wt: str, boot: bool = True) -> pd.DataFrame:
    """20-bin reliability; 95% CI = market-cluster Poisson bootstrap for both weightings (naive Wilson kept for reference)."""
    sw, swp = ("n", "sp") if wt == "n" else ("w", "wp")
    g = d.groupby("b20").agg(W=(sw, "sum"), WP=(swp, "sum"), WY=("ny" if wt == "n" else "wy", "sum"), N=("n", "sum"), NY=("ny", "sum")).reset_index()
    g["p_mean"] = g.WP / g.W; g["y_freq"] = g.WY / g.W
    g["lo_wilson_naive"], g["hi_wilson_naive"] = wilson(g.NY, g.N)
    if boot:
        mb = d.groupby(["mid", "b20"]).agg(W=(sw, "sum"), WY=("ny" if wt == "n" else "wy", "sum")).reset_index()
        codes = mb.mid.values; nm = codes.max() + 1; bins = mb.b20.values
        reps = np.empty((K["bootstrap_reps"], NB))
        for r in range(K["bootstrap_reps"]):
            pw = rng.poisson(1.0, nm)[codes]
            reps[r] = np.bincount(bins, pw * mb.WY.values, NB) / np.maximum(np.bincount(bins, pw * mb.W.values, NB), 1e-12)
        lo, hi = np.nanpercentile(reps, [2.5, 97.5], axis=0)
        g["lo"] = lo[g.b20.values]; g["hi"] = hi[g.b20.values]
    return g

def metrics(d: pd.DataFrame, wt: str) -> dict:
    sw, s1, s2, sl, sl1 = ("n", "sp", "sp2", "slp", "sl1p") if wt == "n" else ("w", "wp", "wp2", "wlp", "wl1p")
    W = d[sw].sum()
    if W <= 0: return {}
    yy = d.y.values; brier = (d[s2].values.sum() - 2 * (yy * d[s1].values).sum() + (yy * d[sw].values).sum()) / W
    ll = -((yy * d[sl].values).sum() + ((1 - yy) * d[sl1].values).sum()) / W
    g = d.groupby("b20").agg(W=(sw, "sum"), WP=(s1, "sum"), WY=("ny" if wt == "n" else "wy", "sum"))
    g = g[g.W > 0]; pk, ok, nk = g.WP / g.W, g.WY / g.W, g.W; obar = g.WY.sum() / W
    return {"weight": wt, "N_trades": int(d.n.sum()), "usdc": d.w.sum(), "n_markets": d.mid.nunique(), "brier": brier, "log_loss": ll,
            "ece": (nk * (pk - ok).abs()).sum() / W, "reliability": (nk * (pk - ok) ** 2).sum() / W,
            "resolution": (nk * (ok - obar) ** 2).sum() / W, "uncertainty": obar * (1 - obar), "base_rate": obar}

def flb(d: pd.DataFrame, wt: str) -> dict:
    """Logistic y ~ a + b*logit(p), grouped cells, Newton; cluster-robust (market) SEs."""
    sw, slg = ("n", "slg") if wt == "n" else ("w", "wlg")
    d = d[d[sw] > 0]
    x = (d[slg] / d[sw]).values; y = d.y.values.astype(float); w = d[sw].values.astype(float)
    if wt == "w": w = w / w.mean()  # scale only; SEs are cluster-robust
    X = np.column_stack([np.ones_like(x), x]); beta = np.array([0.0, 1.0])
    for _ in range(50):
        mu = 1 / (1 + np.exp(-(X @ beta))); H = (X * (w * mu * (1 - mu))[:, None]).T @ X
        step = np.linalg.solve(H, X.T @ (w * (y - mu))); beta += step
        if np.abs(step).max() < 1e-10: break
    mu = 1 / (1 + np.exp(-(X @ beta))); H = (X * (w * mu * (1 - mu))[:, None]).T @ X
    sc = X * (w * (y - mu))[:, None]
    G = np.zeros((d.mid.max() + 1, 2)); np.add.at(G, d.mid.values, sc); G = G[np.abs(G).sum(1) > 0]
    Hi = np.linalg.inv(H); V = Hi @ (G.T @ G) @ Hi * (len(G) / (len(G) - 1)); se = np.sqrt(np.diag(V))
    return {"weight": wt, "intercept": beta[0], "intercept_se": se[0], "slope": beta[1], "slope_se": se[1],
            "slope_ci_lo": beta[1] - 1.96 * se[1], "slope_ci_hi": beta[1] + 1.96 * se[1],
            "z_slope_eq_1": (beta[1] - 1) / se[1], "z_intercept_eq_0": beta[0] / se[0], "n_clusters": len(G)}

def slices():
    # lazy: one subgroup copy alive at a time (materialising all of them took ~5x the cell table in RAM)
    yield "all", "all", cl
    for dim, col, lab in [("category", "category", str), ("horizon", "hz", lambda k: HZ_LABELS[k]), ("market_type", "market_type", str),
                          ("year", "yr", str), ("taker_mm_like", "taker_mm", str)]:
        for k in sorted(cl[col].dropna().unique()):
            yield dim, lab(k), cl[cl[col] == k]
    yield "all_ex_crypto_short", "all", cl[cl.category != "crypto_short"]
    yield "answer_type", "yes_no", cl[cl.yes_no]
    yield "answer_type", "non_yes_no", cl[~cl.yes_no]
    yield "yes_no_ex_crypto_short", "all", cl[cl.yes_no & (cl.category != "crypto_short")]
rows, frows, rel_store = [], [], {}
for dim, val, d in slices():
    for wt in ("n", "w"):
        m = metrics(d, wt)
        if not m: continue
        rows.append({"slice": dim, "value": val, **m})
        frows.append({"slice": dim, "value": val, **flb(d, wt)})
        if dim in ("all", "category", "horizon", "all_ex_crypto_short", "yes_no_ex_crypto_short"):
            rel_store[(dim, val, wt)] = reliability(d, wt)
    log.info("slice %s=%s done", dim, val)
met = pd.DataFrame(rows); fl = pd.DataFrame(frows)
met.to_csv(TAB / "calibration_metrics.csv", index=False); fl.to_csv(TAB / "calibration_flb.csv", index=False)
pd.concat([g.assign(slice=k[0], value=k[1], weight=k[2]) for k, g in rel_store.items()]).to_csv(TAB / "calibration_reliability_bins.csv", index=False)
# before / after the planned-end universe fix (v1 tables kept as *_v1.csv)
if (TAB / "calibration_flb_v1.csv").exists():
    keys = [("all", "all"), ("all_ex_crypto_short", "all"), ("category", "us_politics"), ("category", "macro_tariffs"),
            ("category", "crypto"), ("category", "entertainment"), ("category", "elections"), ("category", "military_geopolitics"),
            ("market_type", "deadline_resolved"), ("market_type", "fixed_date")]
    def pick(m_, f_, tag):
        x = m_.merge(f_, on=["slice", "value", "weight"])
        x = x[[k in keys for k in zip(x.slice, x.value)]]
        return x[["slice", "value", "weight", "n_markets_x" if "n_markets_x" in x else "n_markets", "base_rate", "ece", "intercept", "slope", "slope_ci_lo", "slope_ci_hi"]].add_suffix(tag)
    m1 = pd.read_csv(TAB / "calibration_metrics_v1.csv"); f1 = pd.read_csv(TAB / "calibration_flb_v1.csv")
    ba = pick(m1, f1, "_v1").merge(pick(met, fl, "_v2"), left_on=["slice_v1", "value_v1", "weight_v1"], right_on=["slice_v2", "value_v2", "weight_v2"])
    ba = ba.drop(columns=["slice_v2", "value_v2", "weight_v2"]).rename(columns={"slice_v1": "slice", "value_v1": "value", "weight_v1": "weight"})
    ba.to_csv(TAB / "calibration_before_after.csv", index=False); log.info("before/after:\n%s", ba.round(3).to_string())
log.info("metrics:\n%s", met.round(4).to_string()); log.info("flb:\n%s", fl.round(4).to_string())

# ------------------------------------------------------------------ figures
def rel_axes(ax, items, title):
    ax.plot([0, 1], [0, 1], color="#999", lw=1, ls="--", zorder=1)
    for label, g, color in items:
        ax.plot(g.p_mean, g.y_freq, marker="o", ms=3, lw=1.4, color=color, label=label, zorder=3)
        ax.fill_between(g.p_mean, g.lo, g.hi, color=color, alpha=0.18, lw=0, zorder=2)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_aspect("equal"); ax.set_title(title, fontsize=10)
    ax.set_xlabel("price of token index 0 (bin mean)"); ax.set_ylabel("resolved YES frequency")
    ax.grid(alpha=0.25); ax.legend(fontsize=7, frameon=False, loc="upper left")

PAL = ["#2a6f97", "#c8553d", "#5c946e", "#8e6c8a", "#d4a017", "#4d4d4d", "#e07a5f", "#3d405b", "#81b29a"]
fig, axs = plt.subplots(1, 2, figsize=(10, 5))
rel_axes(axs[0], [("all, count-weighted", rel_store[("all", "all", "n")], PAL[0]), ("all, USDC-weighted", rel_store[("all", "all", "w")], PAL[1])], "All universe trades")
rel_axes(axs[1], [("ex crypto_short, count", rel_store[("all_ex_crypto_short", "all", "n")], PAL[0]),
                  ("ex crypto_short, USDC", rel_store[("all_ex_crypto_short", "all", "w")], PAL[1])], "Excluding crypto_short")
fig.tight_layout(); fig.savefig(FIG / "calibration_overall.png", dpi=150); plt.close(fig)
for dim, fname, vals in [("category", "calibration_by_category.png", sorted(map(str, cl.category.cat.categories))), ("horizon", "calibration_by_horizon.png", HZ_LABELS)]:
    fig, axs = plt.subplots(1, 2, figsize=(11, 5.5))
    for ax, wt, t in zip(axs, ("n", "w"), ("count-weighted (95% market bootstrap)", "USDC-weighted (95% market bootstrap)")):
        rel_axes(ax, [(v, rel_store[(dim, v, wt)], PAL[i % len(PAL)]) for i, v in enumerate(vals) if (dim, v, wt) in rel_store], f"by {dim}: {t}")
    fig.tight_layout(); fig.savefig(FIG / fname, dpi=150); plt.close(fig)
# deviation plot (y_freq - p) makes small biases visible
fig, axs = plt.subplots(1, 2, figsize=(11, 4.5))
for ax, dim, vals in [(axs[0], "category", sorted(map(str, cl.category.cat.categories))), (axs[1], "horizon", HZ_LABELS)]:
    ax.axhline(0, color="#999", lw=1)
    for i, v in enumerate(vals):
        if (dim, v, "n") not in rel_store: continue
        g = rel_store[(dim, v, "n")]; ax.plot(g.p_mean, g.y_freq - g.p_mean, marker="o", ms=3, lw=1.3, color=PAL[i % len(PAL)], label=v)
    ax.set_xlabel("price (bin mean)"); ax.set_ylabel("y_freq - price"); ax.set_title(f"calibration error by {dim} (count-weighted)", fontsize=10)
    ax.grid(alpha=0.25); ax.legend(fontsize=7, frameon=False)
fig.tight_layout(); fig.savefig(FIG / "calibration_deviation.png", dpi=150); plt.close(fig)

# ------------------------------------------------------------------ recalibration (expanding window by month)
def platt(x, y, w):
    X = np.column_stack([np.ones_like(x), x]); beta = np.array([0.0, 1.0])
    for _ in range(50):
        mu = 1 / (1 + np.exp(-(X @ beta))); H = (X * (w * mu * (1 - mu))[:, None]).T @ X + 1e-9 * np.eye(2)
        step = np.linalg.solve(H, X.T @ (w * (y - mu))); beta += step
        if np.abs(step).max() < 1e-9: break
    return beta

# event-weighted Platt (decision #51): every event carries total weight 1, so mega-events (2024 presidential) cannot dominate
inv = 1.0 / cl.groupby("eid").n.transform("sum").values
agg = (cl.assign(n_w=cl.n.values * inv, ny_w=cl.ny.values * inv, slg_w=cl.slg.values * inv)
       .groupby(["res_month", "category", "hz", "pb"], observed=True)
       .agg(n=("n", "sum"), n_w=("n_w", "sum"), ny_w=("ny_w", "sum"), slg_w=("slg_w", "sum")).reset_index())
agg["res_month"] = pd.PeriodIndex(agg.res_month.astype(str), freq="M"); agg["category"] = agg.category.astype(str)
# support of each training cell in EVENTS and resolved markets (trades of one event are not independent; decision #51)
mh = cl.groupby(["res_month", "category", "hz", "mid", "eid", "y"], observed=True).size().reset_index()[["res_month", "category", "hz", "mid", "eid", "y"]]
mh["res_month"] = pd.PeriodIndex(mh.res_month.astype(str), freq="M"); mh["category"] = mh.category.astype(str)
pos_months = pd.period_range("2022-11", "2026-03", freq="M")
burn = set(pos_months[:K["burn_in_months"]])
MIN_N = 2000  # trades
ME, MY, MN = K.get("min_events", 50), K.get("min_yes_markets", 20), K.get("min_no_markets", 20)
B_LO, B_HI = K.get("slope_bounds", [0.2, 5.0]); A_MAX = K.get("intercept_abs_max", 5.0)
def supported(t, s_):
    if t.n.sum() < MIN_N: return False
    mk = s_.drop_duplicates("mid")
    return s_.eid.nunique() >= ME and (mk.y == 1).sum() >= MY and (mk.y == 0).sum() >= MN
def sane(beta):
    return np.all(np.isfinite(beta)) and B_LO <= beta[1] <= B_HI and abs(beta[0]) <= A_MAX
rejected = []
cal = {}
for m in pos_months:
    if m in burn: cal[str(m)] = None; continue
    tr = agg[agg.res_month < m]; sm = mh[mh.res_month < m]
    if not supported(tr, sm): cal[str(m)] = None; continue
    def fit(t):
        # grouped binomial cells -> success / failure rows with frequency weights
        xm = (t.slg_w / t.n_w).values
        x = np.concatenate([xm, xm]); y = np.concatenate([np.ones(len(t)), np.zeros(len(t))])
        w = np.concatenate([t.ny_w.values, (t.n_w - t.ny_w).values]).astype(float); k = w > 1e-15
        return platt(x[k], y[k], w[k])
    params = {}
    bg = fit(tr)
    if sane(bg): params[("__global__", -1)] = bg
    for cat, tc in tr.groupby("category"):
        sc = sm[sm.category == cat]
        if supported(tc, sc):
            b_ = fit(tc)
            if sane(b_): params[(cat, -1)] = b_
            else: rejected.append({"month": str(m), "category": cat, "hz": -1, "a": b_[0], "b": b_[1]})
        for hz, th in tc.groupby("hz"):
            sh = sc[sc.hz == hz]
            if supported(th, sh):
                b_ = fit(th)
                if sane(b_): params[(cat, hz)] = b_
                else: rejected.append({"month": str(m), "category": cat, "hz": hz, "a": b_[0], "b": b_[1]})
    cal[str(m)] = params
    log.info("calibrator %s: %d cells", m, len(params))
with open(PROC / "calibrator_by_month.pkl", "wb") as f:
    pickle.dump({"type": "platt_logit_token0", "hz_edges_h": HZ_EDGES, "min_n": MIN_N, "min_events": ME, "min_yes": MY, "min_no": MN,
                 "slope_bounds": [B_LO, B_HI], "burn_in": sorted(map(str, burn)), "params": cal}, f)
pd.DataFrame(rejected).to_csv(TAB / "calibrator_rejected_fits.csv", index=False)
log.info("calibrator: %d fits rejected as insane (slope/intercept out of bounds)", len(rejected))

rows = []
for m, params in cal.items():
    if params is None: continue
    for (cat, hz), (a, b) in params.items():
        rows.append({"month": m, "category": cat, "hz": hz, "a": a, "b": b})
pt = pd.DataFrame(rows); pt.to_csv(TAB / "calibrator_params.csv", index=False)
db.register("pt", pt)
hz_case = "case " + " ".join(f"when t_entry_to_resolution_h < {e} then {i}" for i, e in enumerate(HZ_EDGES)) + f" else {len(HZ_EDGES)} end"
def cal_sql(tok, p, out):
    # p = price of token `tok`; Platt is fit in the token1 (= Yes) frame -> map in, calibrate, map back
    p1 = f"least(greatest(case when {tok} = 1 then {p} else 1 - {p} end, {EPS}), {1-EPS})"
    q = f"1/(1+exp(-(a + b*ln({p1}/(1-{p1})))))"
    return f"case when a is null then {p} when {tok} = 1 then {q} else 1 - {q} end {out}"
for var in ("A", "B"):
    pdir = PROC / f"positions_{var}"
    if not pdir.exists() or not any(pdir.glob("*.parquet")):
        continue  # variant B positions were deleted (decision #42)
    for f in sorted(pdir.glob("*.parquet")):
        cols = list(db.sql(f"describe select * from '{f}'").df().column_name)
        if "p_cal_entry" in cols and not os.environ.get("STAGE1_FORCE_PCAL"): continue
        keep = [c_ for c_ in cols if c_ not in ("p_cal", "p_cal_entry", "cal_level", "hz_pos")]
        tmp = f.with_suffix(".tmp")
        db.execute(f"""copy (
          with p as (select {', '.join(keep)}, strftime(first_ts::timestamptz, '%Y-%m') ym, {hz_case} hz_pos from '{f}'),
          j as (select p.*, coalesce(c3.a, c2.a, c1.a) a, coalesce(c3.b, c2.b, c1.b) b,
                  case when c3.a is not null then 'category_horizon' when c2.a is not null then 'category' when c1.a is not null then 'global' else 'none_burn_in' end cal_level
                from p left join pt c3 on c3.month = p.ym and c3.category = p.category and c3.hz = p.hz_pos
                       left join pt c2 on c2.month = p.ym and c2.category = p.category and c2.hz = -1
                       left join pt c1 on c1.month = p.ym and c1.category = '__global__')
          select * exclude (ym, a, b), {cal_sql("long_token", "p_entry", "p_cal")}, {cal_sql("entry_token", "entry_p", "p_cal_entry")}
          from j) to '{tmp}' (format parquet)""")
        tmp.replace(f)
    g = f"read_parquet('{pdir}/*.parquet')"
    s_ = db.sql(f"""select cal_level, count(*) n, avg(entry_p) p_entry_bet, avg(p_cal_entry) p_cal_entry, avg(entry_y) y_entry,
        avg(entry_y - entry_p) edge_raw, avg(entry_y - p_cal_entry) edge_cal from {g} group by 1 order by 1""").df()
    log.info("p_cal %s (entry bets):\n%s", var, s_.to_string())
