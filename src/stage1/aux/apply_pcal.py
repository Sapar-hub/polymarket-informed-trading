"""Apply the existing walk-forward calibrator (reports/tables/calibrator_params.csv, step 4) to a positions dir (decision #63).
Same SQL as step_04 (category x horizon -> category -> global, month of the position's first trade). Usage: apply_pcal.py positions_A_v3add"""
from __future__ import annotations
import sys
import pandas as pd
from common import ROOT, cfg, con, logger
c = cfg(); db = con(c); log = logger("aux_apply_pcal")
PROC = ROOT / c["paths"]["processed"]; TAB = ROOT / c["paths"]["tables"]; EPS = 1e-3
HZ = c["calibration"]["horizons_hours"]
pt = pd.read_csv(TAB / "calibrator_params.csv"); db.register("pt", pt)
hz_case = "case " + " ".join(f"when t_entry_to_resolution_h < {e} then {i}" for i, e in enumerate(HZ)) + f" else {len(HZ)} end"
def cal_sql(tok, p, out):
    p1 = f"least(greatest(case when {tok} = 1 then {p} else 1 - {p} end, {EPS}), {1-EPS})"
    q = f"1/(1+exp(-(a + b*ln({p1}/(1-{p1})))))"
    return f"case when a is null then {p} when {tok} = 1 then {q} else 1 - {q} end {out}"
pdir = PROC / sys.argv[1]
for f in sorted(pdir.glob("*.parquet")):
    cols = list(db.sql(f"describe select * from '{f}'").df().column_name)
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
log.info("%s:\n%s", pdir.name, db.sql(f"select cal_level, count(*) n, avg(entry_p) p, avg(p_cal_entry) pc, avg(entry_y) y from read_parquet('{pdir}/*.parquet') group by 1").df().to_string())
