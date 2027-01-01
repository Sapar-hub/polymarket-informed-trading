"""Stage 2, step 1c: t0_jump vs news times for the random B-jump order (decision #69). News times were looked up by hand (web search, 22.12.2026).
kind: exact = time of the event/post given by a source; upper = timestamp of the earliest dated report found, the news itself is not later."""
import numpy as np, pandas as pd
from pathlib import Path
TAB = Path(__file__).resolve().parents[2] / "reports/tables"
N = {0: ("2025-08-06 19:15", "upper", "https://www.pravda.com.ua/eng/news/2025/08/6/7525059/"),
     1: ("2025-10-17 22:14", "upper", "https://www.aol.com/articles/trump-commutes-former-rep-george-221452814.html"),
     2: ("2024-05-22 21:07", "upper", "https://www.pbs.org/newshour/politics/former-republican-presidential-candidate-nikki-haley-says-she-will-vote-for-donald-trump"),
     4: ("2025-08-22 18:00", "exact", "https://en.royanews.tv/news/62451"),
     8: ("2024-09-12 20:01", "upper", "https://www.theblock.co/post/316284/donald-trump-announces-launch-date-of-world-liberty-financial-were-embracing-the-future-with-crypto"),
     9: ("2025-11-28 00:40", "exact", "https://today.lorientlejour.com/article/1486673/israel-escalates-strikes-in-southern-syria.html"),
     12: ("2025-03-11 14:15", "upper", "https://www.aol.com/news/trump-announces-additional-25-tariff-141501949.html"),
     13: ("2025-10-21 20:15", "exact", "https://seekingalpha.com/pr/20274457-draftkings-acquires-railbird-to-advance-future-growth-in-prediction-markets"),
     16: ("2024-02-16 17:25", "exact", "https://www.pbs.org/newshour/politics/watch-live-biden-delivers-remarks-on-death-of-imprisoned-russian-dissident-alexei-navalny"),
     18: ("2025-09-02 22:18", "upper", "https://www.yahoo.com/news/articles/thousands-epstein-related-records-doj-221809184.html"),
     20: ("2025-03-03 20:49", "upper", "https://www.yahoo.com/news/trump-says-tariffs-mexican-canadian-204939442.html"),
     21: ("2025-11-11 11:40", "upper", "https://finance.yahoo.com/news/meta-chief-ai-scientist-yann-114034245.html"),
     23: ("2026-02-28 06:15", "exact", "data/raw/events.csv"),
     24: ("2025-02-18 03:17", "upper", "https://www.yahoo.com/news/white-house-says-musk-not-031709466.html"),
     29: ("2025-10-10 14:57", "exact", "https://www.presidency.ucsb.edu/documents/truth-social-posts-october-10-2025"),
     30: ("2024-05-20 19:13", "exact", "https://www.theblock.co/post/295474/ethereum-etfs-odds-of-approval-improve-as-it-appears-biden-admin-perhaps-wants-to-appear-more-crypto-friendly-bloomberg-etf-analyst"),
     32: ("2025-05-01 12:35", "exact", "https://www.yahoo.com/news/trump-ousting-national-security-adviser-162741971.html"),
     34: ("2026-03-03 15:05", "exact", "https://www.asiae.co.kr/en/article/2026030408074886758"),
     35: ("2026-03-01 13:19", "exact", "https://www.khaleejtimes.com/business/tech/amazon-data-centre-uae-fire-incident-services-impacted"),
     36: ("2025-07-24 20:13", "upper", "https://www.yahoo.com/news/articles/macron-says-france-recognize-palestine-201329747.html")}
o = pd.read_csv(TAB / "stage2_anchor_order.csv").iloc[:max(N) + 1].reset_index(names="order")
o["news_utc"] = pd.to_datetime([N[i][0] if i in N else None for i in o.order], utc=True); o["kind"] = [N[i][1] if i in N else "not_found" for i in o.order]
o["source_url"] = [N[i][2] if i in N else "" for i in o.order]; o["err_min"] = ((pd.to_datetime(o.t0_jump, utc=True) - o.news_utc).dt.total_seconds() / 60).round()
o.to_csv(TAB / "stage2_anchor_check_B.csv", index=False); x = o[o.err_min.notna()]; e = x.err_min
rng = np.random.default_rng(1); bs = np.median(np.abs(rng.choice(e.values, (10000, len(e)))), axis=1)
print(len(o), "viewed,", len(x), "with time; median |err|", e.abs().median(), "boot 95%", np.quantile(bs, [.025, .975]), "; err > 15/60/120:", [(e > k).sum() for k in (15, 60, 120)], "; err < -60:", (e < -60).sum())
print(x.groupby("kind").err_min.agg(["size", lambda v: v.abs().median(), lambda v: (v > 60).sum()]))
print(x[["order", "question", "err_min", "kind", "gap_min"]].to_string())
