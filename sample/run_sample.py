"""Stage 1 wallet test on the synthetic sample: trades -> positions -> exact p-values -> Benjamini-Hochberg.

The statistics come from the project code (src/stage1/tests_lib.py, mt_lib.py); only the data are synthetic.
Simpler than the full run: H0 = entry price (no calibration), plain BH (no discrete BH).
"""
import sys
from pathlib import Path
import duckdb, numpy as np
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "src/stage1"))
import mt_lib as MT, tests_lib as TL

db = duckdb.connect()
# every fill has two legs; "sell X at p" = "buy the other side at 1 - p" (as in step_02a); entry bet = side bought first (step_03)
pos = db.sql(f"""with r as (select t.*, token = 'YES' yes from read_csv('{HERE}/trades.csv') t),
  l as (select taker wallet, market_id, ts, quantity q, yes = taker_bought yes, case when taker_bought then price else 1 - price end p from r
        union all select maker, market_id, ts, quantity, yes = (not taker_bought), case when not taker_bought then price else 1 - price end from r),
  w as (select wallet, market_id, arg_min(yes, ts) entry_yes,
        coalesce(sum(q) filter (where yes), 0) q1, coalesce(sum(q*p) filter (where yes), 0) c1,
        coalesce(sum(q) filter (where not yes), 0) q0, coalesce(sum(q*p) filter (where not yes), 0) c0 from l group by all)
  select wallet, event_id, case when entry_yes then c1/q1 else c0/q0 end p, case when entry_yes then c1 else c0 end stake,
    case when entry_yes then y_yes else 1 - y_yes end y, q1*y_yes + q0*(1 - y_yes) - c1 - c0 pnl,
    case when least(q1, q0) > 0 then least(q1, q0) * (1 - c1/q1 - c0/q0) else 0 end spread
  from w join read_csv('{HERE}/markets.csv') using (market_id) order by wallet, event_id""").df()
pos = pos[pos.groupby("wallet").wallet.transform("size") >= 3].reset_index(drop=True)

first = np.flatnonzero(pos.wallet.values != np.roll(pos.wallet.values, 1))
gstart = np.arange(len(pos) + 1, dtype=np.int64); wstart = np.append(first, len(pos)).astype(np.int64)  # one market per event here
p, stake, y = pos.p.values, pos.stake.values, pos.y.values.astype(float); tok = np.ones(len(pos), np.int8); ex = np.zeros(len(pos), np.int8)
bw = np.repeat(np.arange(len(first)), np.diff(wstart)); wins = np.bincount(bw, y).astype(np.int64)
ap, avs, _ = TL.build_atoms(gstart, p, stake, tok, ex); _, avn, aw = TL.build_atoms(gstart, p, np.ones(len(pos)), tok, ex)
pn, ps, *_ = TL.wallet_pvalues(wstart, gstart, ap, avs, avn, aw, np.bincount(bw, stake * (y - p)), np.bincount(bw, y - p), wins, 2000, 16384, 64, 0.0, 300, 32768, 0.05)
pv = TL.acat_vec(ps, pn); rej = MT.bh(pv, 0.05)
r = pos.groupby("wallet", sort=False).agg(bets=("p", "size"), wins=("y", "sum"), pnl=("pnl", "sum"), spread=("spread", "sum")).reset_index()
r["p_value"], r["found"] = pv, rej

print("SYNTHETIC sample: no real wallets or trades\n")
print(f"wallets tested {len(r)}, p < 0.05 without correction {(pv < 0.05).sum()}, found with BH at 5% {rej.sum()}")
inf = r.wallet.str.startswith("informed"); noise = r.wallet.str.startswith("noise")
print(f"planted informed wallets found: {(rej & inf).sum()} of {inf.sum()};  random wallets found by mistake: {(rej & noise).sum()} of {noise.sum()}\n")
print(r[~noise].to_string(index=False, formatters={"pnl": "{:,.0f}".format, "spread": "{:,.0f}".format, "p_value": "{:.2g}".format}))
