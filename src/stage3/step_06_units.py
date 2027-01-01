"""Stage 3, step 6 (decision #82): betting-unit variants vs ACDC's April report, on markets closed by 15.03.2026; the variant closest to
April is chosen without Orca counts and before any null run. Outputs: data/interim/stage3/units.parquet, chosen_unit.txt,
reports/tables/orca_units{,_category,_answers}.csv, orca_military_{top10,border_sets,border_markets}.csv"""
from __future__ import annotations
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stage1"))
import numpy as np, pandas as pd
from numba import njit
from common import ROOT, cfg, con, logger
from lib import add_pcal, thresholds
c = cfg(); db = con(c); log = logger("stage3_step06"); D = ROOT / "data/interim/stage3"; TAB = ROOT / c["paths"]["tables"]
PL, US = thresholds(c); CUT = pd.Timestamp("2026-03-15 23:59:59", tz="UTC")
ACDC = {"n_bets": 66425, "n_wallets": 10944, "n_markets": 15110, "win_rate": .14, "mil_win_rate": .518}

@njit(cache=True)
def rolling(g, ts, sh, usd, pl, us):
    """greedy non-overlapping 60-minute windows; returns first index, shares, usd of each longshot."""
    I, S, U = [], [], []; n = g.size; i = 0; H = 3600 * 10**9
    while i < n:
        s = v = 0.0; j = i
        while j < n and g[j] == g[i] and ts[j] < ts[i] + H: s += sh[j]; v += usd[j]; j += 1
        if v >= us and v <= pl * s: I.append(i); S.append(s); U.append(v); i = j
        else:
            t = ts[i]; k = g[i]; i += 1
            while i < n and g[i] == k and ts[i] == t: i += 1  # same block: same start
    return np.array(I), np.array(S), np.array(U)

db.execute(f"create temp table f as select wallet, market_id, tok, ts, trade_id, is_taker, min(sh) sh, min(usd) usd, max(sh) - min(sh) dsh from '{D}/fills/*.parquet' group by all")
assert db.sql("select max(dsh) from f").fetchall()[0][0] < 1e-3  # overlap hours read from two files agree
def grouped(key, where="true"):
    return db.sql(f"""select wallet, market_id, tok, date_trunc('hour', min(ts)) hr, sum(sh) sh, sum(usd) usd from f where {where}
        group by wallet, market_id, tok, {key} having sum(usd) >= {US} and sum(usd) <= {PL} * sum(sh)""").df()
def roll(where="true"):
    x = db.sql(f"""select dense_rank() over (order by wallet, market_id, tok) g, epoch_ns(ts) t, sh, usd, wallet, market_id, tok from f
        semi join (select wallet, market_id, tok from f where {where} group by all having sum(usd) >= {US} and min(usd/sh) <= {PL}) using(wallet, market_id, tok)
        where {where} order by g, t, trade_id, is_taker""").df()
    i, s, v = rolling(x.g.values, x.t.values, x.sh.values, x.usd.values, PL, US)
    o = x.loc[i, ["wallet", "market_id", "tok"]].reset_index(drop=True); o["hr"] = pd.to_datetime(x.t.values[i], utc=True); o["sh"], o["usd"] = s, v; return o
hour = "date_trunc('hour', ts)"
V = {"b_trade": grouped("trade_id"), "c_hour": grouped(hour), "d_hour_taker": grouped(hour, "is_taker"), "cr_roll": roll(), "dr_roll_taker": roll("is_taker")}
old = pd.read_parquet(D / "bets.parquet"); n_lit = int((old["var"] == "lit").sum())
o = old[old["var"] == "lit"][["wallet", "market_id", "tok", "hr", "usd", "sh"]].merge(V["c_hour"], on=["wallet", "market_id", "tok", "hr"], how="outer", indicator=True)
bad = int((o._merge != "both").sum()); log.info("c_hour vs lit: mismatches %d", bad); assert bad == 0
log.info("check: c_hour %d vs stage-3 lit %d; max |usd diff| %.4f", len(V["c_hour"]), n_lit,
         V["c_hour"].merge(old[old["var"] == "lit"], on=["wallet", "market_id", "tok", "hr"]).eval("usd_x-usd_y").abs().max())
mk = pd.read_parquet(ROOT / "data/interim/stage1/markets_all.parquet", columns=["market_id", "event_id", "question", "category", "base_category", "y1", "close_ts", "neg_risk", "yes_no"])
mk = mk.merge(pd.read_parquet(D / "market_topics.parquet"), on="market_id")
b = pd.concat([x.assign(var=k) for k, x in V.items()], ignore_index=True)
b = pd.concat([b, old[old["var"] != "lit"][["wallet", "market_id", "tok", "hr", "sh", "usd", "var"]]], ignore_index=True).merge(mk, on="market_id")
b["hr"] = pd.to_datetime(b.hr, utc=True); b["p"] = b.usd / b.sh; b = b[b.u1].reset_index(drop=True)
b["win"] = np.where(b.tok == 1, b.y1, 1 - b.y1); b["mil"] = b.category.eq("military_geopolitics"); b["cut"] = b.close_ts <= CUT
b = add_pcal(b, TAB, c); b.to_parquet(D / "units.parquet", index=False)

x = b[b.cut]; ids = set(mk[mk.u1 & (mk.close_ts <= CUT)].market_id); wm = pd.read_parquet(D / "wallet_markets.parquet"); wm = wm[wm.market_id.isin(ids)]
g = wm.groupby("wallet"); ok = (g.market_id.nunique() <= 100) & (g.topic9.nunique() <= 2)
def orca(z):
    w = z.groupby("wallet").win.mean(); return int((ok.reindex(w.index).fillna(False).astype(bool) & (w >= .75)).sum())
rows = []
for v, z in x.groupby("var", sort=False):
    pol, m = z[z.base_category == "Politics"], z[z.mil]
    r = {"var": v, "n_bets": len(z), "n_wallets": z.wallet.nunique(), "n_markets": z.market_id.nunique(), "win_wallets": z[z.win == 1].wallet.nunique(), "win_rate": z.win.mean(), "mean_p": z.p.mean(),
         "pol_bets": len(pol), "pol_wallets": pol.wallet.nunique(), "pol_win_rate": pol.win.mean(), "pol_win_usd_m": pol.usd[pol.win == 1].sum() / 1e6, "mil_bets": len(m), "mil_wallets": m.wallet.nunique(),
         "mil_win_rate": m.win.mean(), "mil_win_usd_m": m.usd[m.win == 1].sum() / 1e6}
    r["distance"] = np.mean([abs(np.log(r[k] / a)) for k, a in ACDC.items()]); rows.append({**r, "orca": orca(z), "mil_orca": orca(m)})
t = pd.DataFrame(rows); pick = t[t["var"].isin(V)].set_index("var").distance.idxmin(); t["chosen"] = t["var"] == pick
t.loc[len(t)] = {"var": "ACDC_april", **ACDC, "win_wallets": 2658, "pol_win_rate": .25, "pol_win_usd_m": 35, "mil_win_usd_m": 9.3, "chosen": False}
t.to_csv(TAB / "orca_units.csv", index=False); (D / "chosen_unit.txt").write_text(pick); log.info("units:\n%s", t.round(3).T.to_string())
ref = {"Culture": .292, "Political": .25, "Economy": .244, "Mentions": .216, "Science": .175, "Business": .165, "Crypto": .136, "Sports": .07, "Tech": .069}
z = x[x["var"] == pick]
def cat(d): return pd.Series({"n": len(d), "mean_p": d.p.mean(), "win_rate": d.win.mean(), "share_yes_no": d.yes_no.mean(), "win_rate_yes_no": d.win[d.yes_no].mean(), "win_rate_named": d.win[~d.yes_no].mean(),
                              "wins_yes_no_over_all": d.win[d.yes_no].sum() / len(d)})
a = z.groupby("topic9").apply(cat, include_groups=False); a.loc["ALL"] = cat(z); a["acdc"] = a.index.map({**ref, "ALL": .14}); a.reset_index().to_csv(TAB / "orca_units_category.csv", index=False)
log.info("by category (%s):\n%s", pick, a.round(3).to_string())

m = z[z.mil]; e = m.groupby("event_id").agg(question=("question", "min"), n=("win", "size"), wins=("win", "sum"), wallets=("wallet", "nunique"), markets=("market_id", "nunique"), mean_p=("p", "mean")).sort_values("n", ascending=False)
N, K = len(m), m.win.sum(); e["win_rate"] = e.wins / e.n; e["share_bets"] = e.n / N; e["contrib_pp"] = 100 * e.wins / N; e["win_rate_without"] = (K - e.wins) / (N - e.n); h = e.head(10).copy()
h.loc["rest"] = {"question": "остальные", "n": N - h.n.sum(), "wins": K - h.wins.sum(), "win_rate": (K - h.wins.sum()) / (N - h.n.sum()), "share_bets": 1 - h.share_bets.sum(), "contrib_pp": 100 * (K - h.wins.sum()) / N}
h.reset_index().to_csv(TAB / "orca_military_top10.csv", index=False); log.info("top-10 military:\n%s", h.round(3).to_string())
ACT = re.compile(r"\b(?:strikes?|airstrikes?|attack(?:s|ed)?|invade[sd]?|invasion|war|military|troops|missiles?|bomb\w*|drones?|nuclear)\b"); CF = re.compile(r"\b(?:cease-?fire|peace)\b")
q = z.question.str.lower(); act, cf = q.str.contains(ACT.pattern), q.str.contains(CF.pattern)
grp = np.select([z.mil & cf, z.mil & act, z.mil, ~z.mil & (z.base_category == "Politics") & act], ["B", "A", "C", "D"], "")
s = []
for nm, gs in (("A", "A"), ("A+B", "AB"), ("A+B+C (этап 3)", "ABC"), ("A+B+C+D", "ABCD"), ("B", "B"), ("C", "C"), ("D", "D")):
    k = z[np.isin(grp, list(gs))]; s.append({"set": nm, "n_bets": len(k), "markets": k.market_id.nunique(), "wallets": k.wallet.nunique(), "mean_p": k.p.mean(), "win_rate": k.win.mean(), "win_usd_m": k.usd[k.win == 1].sum() / 1e6})
s = pd.DataFrame(s); s.to_csv(TAB / "orca_military_border_sets.csv", index=False); log.info("border sets (ACDC 0.518, $9.3M):\n%s", s.round(3).to_string())
bl = z.assign(group=grp)[np.isin(grp, ["B", "C", "D"])].groupby(["group", "market_id", "question", "category"]).agg(n=("win", "size"), wins=("win", "sum"), mean_p=("p", "mean")).reset_index().sort_values(["group", "n"], ascending=[True, False])
bl.to_csv(TAB / "orca_military_border_markets.csv", index=False); log.info("border list: %d markets\n%s", len(bl), bl.groupby("group").head(8).round(2).to_string())
