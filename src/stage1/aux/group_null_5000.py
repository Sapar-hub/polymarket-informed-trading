import sys; sys.argv=["x","null","first_event"]
from pathlib import Path; ROOT_ = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT_ / "src/stage1"))
import numpy as np, pandas as pd
import step_05e_group_test as E
d = E.profile(["military_geopolitics","us_politics"]); rng = np.random.default_rng(E.SEED + 5000)
x=pd.DataFrame([E.group_p(d, E.draw_null_A(d,"max",rng), "max") for r in range(5000)])
x.to_csv(ROOT_ / "reports/tables/group_test_null_5000.csv", index=False)
for c in ("p_stake","p_count","p_acat"):
    print(c, "mean %.3f"%x[c].mean(), " ".join("P(p<=%.2f)=%.4f"%(a,(x[c]<=a).mean()) for a in (0.01,0.05,0.1,0.2,0.5)), flush=True)
print("DONE")
