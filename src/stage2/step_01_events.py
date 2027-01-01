"""Stage 2, step 1: event sets A / B / C and placebo counts (decision #68). Uses market metadata and YES prices only, no flows.
Modes: bars (minute YES VWAP per candidate market, one file per month, resumable) | lists
Outputs: data/interim/stage2/{candidates,bars/*}.parquet, data/processed/stage2_events.parquet, reports/tables/stage2_*.csv"""
from __future__ import annotations
import sys, re
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stage1"))
from common import ROOT, cfg, con, logger
import rules

c = cfg(); log = logger("stage2_step01"); PROC = ROOT / "data/processed"; INT = ROOT / "data/interim/stage2"; TAB = ROOT / "reports/tables"
END = pd.Timestamp(c["sample_end_utc"]); H = pd.Timedelta(hours=1); MINPL = 20
CASES = {"iran_strike_2026_02_28": "114242", "maduro_2026_01_03": "16180", "zachxbt_2026_02_26": "225752",
         "us_strike_2025_06_21": "21902", "iran_strike_2025_06_13": "21903"}
MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
MRE = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
# order matters: first match wins
CLS = [("non_event", r"\bexactly\b|\bfewer\b|\bless than\b|\bat most\b|\bremain|\bstay\b|\bbetween \d|\bno [a-z ]+ (by|before|in)\b|\bnot\b.*\b(by|before|in)\b|\bsurvive|\b0 times\b|\bno endorsement\b|\bnone\b|\bnothing\b|\bneither\b|\brefrain|≤|\b\d+ times\b|\bbetween \$?\d|\bcontinue|\bstill\b|\bsell 0\b|\b\d[\d.,]*%? ?(-|–|to) ?\$?\d[\d.,]*"),
       ("scheduled", r"\bfed\b.*\b(cut|hike|rate|rates|decision)|\brates?\b.*\b(cut|hike)|\brate (cut|hike)|\bbps\b|\binflation\b|\bcpi\b|\bgdp\b|\bunemployment\b|\bpayrolls?\b|"
                     r"\bearnings\b|\bwins? (the|by|more|most)\b|\bwin\b.*\b(season|seat|state|election|primary|nomination|medal)|\bseed\b|\bregular season\b|\bpopular vote\b|\bopening weekend\b|\bsurvivor\b|\bvoted off\b|\beliminated\b|\bsentenced?\b|\bmeeting\b.*\b(fed|fomc)\b|\bjobs report\b|\brecession\b"),
       ("price_touch", r"\b(hit|hits|dip|dips|reach|reaches|above|below|close|closes|over|under|flip|flips|surpass|cross|crosses)\b.*(\$|\b\d+k\b)|\ball[- ]time high\b|\bath\b|\bmarket cap\b|\bfdv\b|\blargest company\b|\bdepeg|"
                       r"\b(spx|s&p 500|nasdaq|vix|yield|gas|oil|gold|silver|index)\b.*\b(hit|hits|reach|dip|close)\b|\b52-week\b|\bflips?\b.*\b(eth|btc|bitcoin|ethereum|solana|fees)\b"),
       ("metric", r"\bpolls?\b|\bpolling\b|\bodds\b|\bapproval\b|\bnate silver\b|\bsilver bulletin\b|\bviews\b|\bsubscribers\b|\bfollowers\b|\bstreams\b|\bspotify\b|\bbillboard\b|\bbox office\b|\bgross|\brotten\b|\bmindshare\b|"
                  r"\b(at least|more than|over) [\d,.]+\b|\b[\d,.]+[kmb]?\+|\bholdings?\b|\bhold(s|ing)?\b.*\bbtc\b|\btop ai model\b|\barena\b|#\d+\b|\bnetflix\b|\bsearched\b|\b\d+ or more\b|\b\d+(st|nd|rd|th)? most\b|\btop (us|global|song|movie|show|album|artist)\b|\bfree app\b|\bhow many\b|\bgas prices?\b|\bhome value\b|\bdaily (fees|revenue)\b")]
NAT = (r"\bearthquakes?\b|\bhurricanes?\b|\btropical storm|\bnamed storms?\b|\blandfall\b|\bvolcan|\berupt|\btornado|\bmeasles\b|\bbird flu\b|\bh5n1\b|\bpandemic\b|\bsnowfall\b|\bsnow in\b|\binches of (snow|rain)|"
       r"\basteroid\b|\bmeteor\b|\bgeomagnetic\b|\bsolar (flare|storm)|\bwildfires?\b|\bhottest\b|\bmagnitude\b|\btsunami\b|\bheat ?wave\b|\barctic sea ice\b")
NAT_EX = r"\bsay\b|\bsan jose\b|\bgross\b|\bexactly\b|\bfewer\b|\bless than\b|\bbetween\b|\d ?(-|–) ?\d|\bvaccin|\bmention|\b(highest|lowest) temperature\b|\bfdv\b|\bcarolina hurricanes\b|\bvs\.?\b|\bwin\b|\bsays\b|\bdeclare|\barson|\bcontain"


def deadline(q, start, plan):
    """deadline from the question text (exclusive UTC bound, end of day ET = next day 05:00Z); None if not parseable."""
    s = q.lower(); ref = start if pd.notna(start) else plan
    if pd.isna(ref): return None
    y = re.search(r"\b(20[2-3]\d)\b", s); yr = int(y.group(1)) if y else None
    def mk(mo, d, before=False):
        Y = yr or (ref.year if (mo, d) >= (ref.month, ref.day) else ref.year + 1)
        try: t = pd.Timestamp(Y, mo, d, 5, tz="UTC")
        except ValueError: return None
        return t if before else t + pd.Timedelta(days=1)
    m = re.search(rf"\b(by|before|on)\s+{MRE}\s+(\d{{1,2}})\b(?!\d)", s)
    if m: return mk(MON[m.group(2)], int(m.group(3)), m.group(1) == "before")
    m = re.search(rf"\b(by end of|by the end of|in|by|before|this|end of)\s+{MRE}\b", s)
    if m and not re.search(rf"\b{m.group(2)}[a-z]*\.?\s+\d{{1,2}}\b(?!\d)", s):
        mo = MON[m.group(2)]
        if m.group(1) == "before": return mk(mo, 1, True)
        Y = yr or (ref.year if mo >= ref.month else ref.year + 1)
        return pd.Timestamp(Y, mo, 1, 5, tz="UTC") + pd.offsets.MonthBegin(1)
    m = re.search(r"\b(before|in|by end of|by the end of|by)\s+(20[2-3]\d)\b", s)
    if m: return pd.Timestamp(int(m.group(2)) + (m.group(1) not in ("before", "by")), 1, 1, 5, tz="UTC")
    return None


def classify(q):
    s = q.lower()
    if rules.RX["mention"].search(s) or re.search(r"\b(say|tweet|post)\b", s): return "mention"
    for k, r in CLS:
        if re.search(r, s): return k
    return "core"


def candidates():
    m = pd.read_parquet(PROC / "markets_universe_v3.parquet", columns=["market_id", "event_id", "question", "base_category", "category", "market_type",
        "start_ts", "close_ts", "end_ts", "planned_end_sii", "first_trade_ts", "last_trade_ts", "n_wallets", "n_rows", "y_v3", "yes_no", "token1"])
    for k in ("first_trade_ts", "last_trade_ts"): m[k] = pd.to_datetime(m[k], utc=True)
    m = m[m.yes_no & (m.y_v3 == 1) & (m.close_ts <= END)].copy(); s = m.question.str.lower()
    m["natural"] = s.str.contains(NAT, regex=True) & ~s.str.contains(NAT_EX, regex=True) & ~m.base_category.isin(["Sports", "Crypto"])
    m["is_A"] = m.event_id.isin(CASES.values())
    m = m[(m.n_wallets >= 50) & ((m.market_type == "deadline_resolved") | m.natural | m.is_A)].copy()
    m["cls"] = m.question.map(classify); m["open_ts"] = m[["start_ts", "first_trade_ts"]].max(axis=1)
    m["dl_q"] = pd.to_datetime([deadline(q, a, b) for q, a, b in zip(m.question, m.open_ts, m.planned_end_sii)], utc=True)
    m["deadline"] = m.dl_q.fillna(m.planned_end_sii)
    m.to_parquet(INT / "candidates.parquet", index=False)
    ok = m.dl_q.notna(); df = (m.dl_q - m.planned_end_sii).dt.total_seconds() / 86400
    log.info("candidates %d markets, %d events; deadline parsed %.1f%%; |parsed - SII| <= 2 d: %.1f%%, > 7 d: %.1f%%", len(m), m.event_id.nunique(),
             100 * ok.mean(), 100 * (df[ok].abs() <= 2).mean(), 100 * (df[ok].abs() > 7).mean())
    return m


def bars():
    m = candidates(); out = INT / "bars"; out.mkdir(exist_ok=True); db = con(c); db.register("mk", m[["market_id", "token1"]])
    for d in sorted((ROOT / "data/raw/vgregoire/trades").glob("year=*/month=*")):
        f = out / f"{d.parent.name[5:]}_{d.name[6:]}.parquet"
        if f.exists(): continue
        db.execute(f"""copy (select t.market_id, date_trunc('minute', "timestamp") mi, sum(py * quantity) / sum(quantity) vw, sum(py * quantity) usdc, count(*)::int n
            from (select market_id, "timestamp", quantity, case when prediction_id = token1 then price else 1 - price end py
                  from read_parquet('{d}/*/*.parquet') join mk using (market_id)) t group by 1, 2) to '{f}.tmp' (format parquet)""")
        Path(f"{f}.tmp").rename(f); log.info("bars %s", f.name)


def cross(b, close):
    """first minute from which the forward-filled price is >= .9 for 10 minutes and no later 10-minute VWAP (until close) is < .8."""
    b = b[b.mi <= close]
    if b.empty: return pd.NaT
    t = b.mi.values.astype("datetime64[m]").astype(np.int64); v = b.vw.values; u = b.usdc.values; q = u / np.maximum(v, 1e-9)
    g = t // 10; first = np.flatnonzero(np.r_[True, g[1:] != g[:-1]]); vw10 = np.add.reduceat(u, first) / np.add.reduceat(q, first)
    bad = np.flatnonzero(vw10 < .8); start = first[bad[-1] + 1] if bad.size and bad[-1] + 1 < first.size else (0 if not bad.size else len(t))
    low = v < .9
    for i in range(start, len(t)):
        if low[i]: continue
        j = i + 1
        while j < len(t) and t[j] < t[i] + 10 and not low[j]: j += 1
        if j == len(t) or t[j] >= t[i] + 10: return pd.Timestamp(t[i] * 60, unit="s", tz="UTC")
    return pd.NaT


def n_placebo(open_ts, end, w, step_h=24):
    """windows of w hours ending at end - k*step (k >= 1), end <= end - max(48, w) h, start >= open + 24 h."""
    if pd.isna(end) or pd.isna(open_ts): return 0
    last = (end - open_ts) / H - 24 - w; kmin = int(np.ceil(max(48, w) / step_h)); return max(0, int(np.floor(last / step_h)) - kmin + 1)


def lists():
    m = candidates(); b = pd.concat([pd.read_parquet(f) for f in sorted((INT / "bars").glob("*.parquet"))])
    b["mi"] = pd.to_datetime(b.mi, utc=True).astype("datetime64[ns, UTC]"); b = b.sort_values(["market_id", "mi"]); G = dict(tuple(b.groupby("market_id")))
    m["t0_proxy"] = pd.to_datetime([cross(G[i], cl) if i in G else pd.NaT for i, cl in zip(m.market_id, m.close_ts)], utc=True)
    ev = pd.read_csv(ROOT / "data/raw/events.csv").set_index("event_id"); src = {v: (k, pd.Timestamp(ev.t_first_public_utc[k])) for k, v in CASES.items()}
    def pick(x, t0, end):
        x = x.copy(); x["n_pl6"] = [n_placebo(o, end, 6) for o in x.open_ts]; e = x[x.n_pl6 >= MINPL]
        r = (e if len(e) else x).sort_values("n_wallets", ascending=False).iloc[0].copy(); r["t0"] = t0; r["t_end"] = end; r["n_group"] = len(x); return r
    A = []
    for e, (k, t0) in src.items():
        x = m[(m.event_id == e) & (m.open_ts < t0) & (m.close_ts > t0)]; r = pick(x, t0, t0); r["set"] = "A"; r["case"] = k; A.append(r)
    fun = []; rest = m[m.t0_proxy.notna()]; fun.append(("candidates with t0_proxy", rest)); rest = rest[rest.t0_proxy < rest.deadline]
    fun.append(("t0_proxy < deadline", rest)); rest = rest[rest.t0_proxy > rest.open_ts]; fun.append(("t0_proxy after open", rest)); R = []
    for lab, pool in (("C", rest[rest.natural]), ("B", rest[~rest.natural & (rest.market_type == "deadline_resolved")])):
        for e, x in pool.groupby("event_id"):
            t0 = x.t0_proxy.min(); r = pick(x[x.t0_proxy <= t0 + H], t0, t0 - H); r["set"] = lab; r["case"] = src.get(e, (None,))[0]; R.append(r)
    E = pd.DataFrame(A + R).reset_index(drop=True)
    for w in (1, 6, 24, 72): E[f"n_pl{w}"] = [n_placebo(o, t, w, 72 if w == 72 else 24) for o, t in zip(E.open_ts, E.t_end)]
    days = [n_placebo(o + H, t - H, 6) if pd.notna(t) else 0 for o, t in zip(E.open_ts, E.t_end)]; E["n_pl6_pm1h"] = [3 * d for d in days]
    act = []; pend = []
    for i, t, n in zip(E.market_id, E.t_end, E.n_pl6):  # share of placebo windows with >= 1 trade; YES price at the window end
        g = G.get(i)
        if g is None: act.append(np.nan); pend.append(np.nan); continue
        ts = g.mi.values.astype("datetime64[s]").astype(np.int64); en = np.array([(t - pd.Timedelta(days=2 + k)).timestamp() for k in range(n)])
        act.append(np.mean(np.searchsorted(ts, en) > np.searchsorted(ts, en - 6 * 3600)) if n else np.nan)
        j = np.searchsorted(ts, t.timestamp()) - 1; pend.append(g.vw.values[j] if j >= 0 else np.nan)
    E["placebo_active"] = act; E["p_yes_at_end"] = pend
    E["cluster"] = -1; k = 0
    for _, x in E[E.set != "A"].sort_values("t0").groupby(["set", "category"]):
        E.loc[x.index, "cluster"] = k + (x.t0.diff() > 6 * H).cumsum(); k = E.cluster.max() + 1
    E.to_parquet(PROC / "stage2_events.parquet", index=False)
    cols = ["set", "case", "event_id", "market_id", "question", "category", "cls", "market_type", "n_wallets", "open_ts", "t0", "deadline", "p_yes_at_end", "n_pl1", "n_pl6", "n_pl24", "n_pl72", "n_pl6_pm1h", "placebo_active", "n_group", "cluster"]
    E[cols].sort_values(["set", "t0"]).to_csv(TAB / "stage2_events.csv", index=False)
    for n, x in fun: log.info("funnel %-26s markets %d events %d", n, len(x), x.event_id.nunique())
    E["ok"] = E.n_pl6 >= MINPL
    s = E.assign(cls=np.where(E.set == "B", E.cls, "-")).groupby(["set", "cls"]).agg(events=("ok", "size"), ge20=("ok", "sum"), ge20_pm1h=("n_pl6_pm1h", lambda v: (v >= 20).sum()),
        clusters=("cluster", "nunique"), med_pl6=("n_pl6", "median")).reset_index()
    s.to_csv(TAB / "stage2_event_counts.csv", index=False); log.info("counts\n%s", s.to_string())
    x = E[(E.set == "B") & (E.cls == "core")]
    t = x.groupby("category").agg(events=("ok", "size"), ge20=("ok", "sum")); t.to_csv(TAB / "stage2_core_by_category.csv"); log.info("B-core by category\n%s", t.to_string())
    y = x[x.ok]; log.info("B-core >=20: placebo quantiles %s; active share median %.2f; p_yes at window end quantiles %s; by year %s", y.n_pl6.quantile([.1, .5, .9]).tolist(),
        y.placebo_active.median(), y.p_yes_at_end.quantile([.1, .25, .5, .75, .9]).round(2).tolist(), y.t0.dt.year.value_counts().to_dict())
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 85)
    log.info("A\n%s", E[E.set == "A"][["case", "market_id", "question", "n_wallets", "open_ts", "t0", "t0_proxy", "n_pl1", "n_pl6", "n_pl24", "n_pl72"]].to_string())
    log.info("C\n%s", E[E.set == "C"].sort_values("n_pl6")[["question", "n_wallets", "t0", "deadline", "p_yes_at_end", "n_pl6", "placebo_active"]].to_string())
    x[["event_id", "question", "category", "t0", "deadline", "n_pl6"]].sample(min(50, len(x)), random_state=c["seed"] + 2).to_csv(TAB / "stage2_core_review50_v2.csv", index=False)


if __name__ == "__main__": {"bars": bars, "lists": lists}[sys.argv[1]]()
