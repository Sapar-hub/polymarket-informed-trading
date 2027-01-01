"""Stage 2, step 1g (decision #71): news time for all 219 B-jump events, B-verified, t0 = min(t_news, t0_jump), placebo counts. No flows.
G: article in the GDELT bulk files (minutes from the story's jump, title/url pattern); T: time from page metadata / tweet id / URL slug; X: time of the event itself."""
import re, sys
import duckdb, numpy as np, pandas as pd
import step_01_events as S
import step_01b_jump as JB
from step_01_events import INT, PROC, TAB, ROOT, MINPL
D = ROOT / "data/interim/stage2/news"; FP, EX, DI = "first_publication", "exact", "disputed"
IRAN26, IRAN25, US25, MAD = "2026-02-28 06:15", "2025-06-12 23:30", "2025-06-21 23:50:59", "2026-01-03 06:00"
G = {"249412": (4, "hunter biden"), "252598": (-17, "tentative deal"), "500580": (-144, "first cargo ship"), "254492": (-184, "wilders"), "500391": (4, "guilty|convicted"), "501872": (-14, "haniyeh"),
 "503535 503991": (-38, "to endorse trump"), "504758": (29, "third debate"), "508551": (23, "explosions"), "507545": (8, "gaetz resigns"), "508671": (-26, "nuclear weapons research"), "506968": (-264, "buffer.zone"),
 "507276": (4, "upholds"), "516473": (-108, "ramaswamy"), "515431": (-250, "al-sharaa"), "512962": (-14, "in charge of doge"), "512598": (27, "bondi"), "521464": (4, "march 4"), "524162": (23, "extensive strikes"),
 "525171": (-968, "calling-off-wedding"), "517185": (1, "constitutional court"), "513494": (-16, "liberation day"), "522641": (25, "removed from office"), "524207 525097": (7, "dead at 88"), "527582": (5, "hunter"),
 "535296": (4, "moody"), "525202 525203 540481": (25, "musk is leaving"), "529314": (19, "baldoni"), "550037": (11, "america party"), "522637 527798": (39, "ishiba"), "521630": (-115, "memoir"), "557849": (-11, "gpt-5"),
 "531365": (-1047, "wyoming"), "550058 561415 564651": (3, "maxwell"), "516906": (3, "engaged"), "570935 568119": (18, "dismisses prime minister"), "566909": (12, "ishiba"), "550009": (43, "reunite"), "561418": (26, "comey"),
 "579977": (-50, "bolton"), "585600": (7, "vessel ablaze"), "591890": (17, "lecornu"), "522677": (5, "restructure"), "516949": (-47, "czech"), "651676": (32, "prison officials"), "549905": (-392, "doge-disbanded"),
 "637089": (5, "maduro"), "665734": (-39, "phase 2"), "679685": (-16, "another mp"), "521997": (-68, "jobs report"), "661693": (21, "nigeria"), "701041": (-105, "zelensk"), "705371": (49, "cruise missile"),
 "645986": (-1356, "land-strikes"), "674924": (26, "snap election"), "700693": (35, "han duck-soo"), "920343": (60, "zelensky in davos"), "1004841": (19, "boat strike"), "921685": (17, "airtag 2"), "895964": (9, "netflix declines"),
 "1279277": (53, "intercepted"), "1227362": (57, "not allowed"), "1272839": (-10, "most wanted"), "1278708": (49, "bovino")}
GD = {"249767": (-591, "garland"), "500429": (-447, "trump"), "504664": (-37, "ground operations"), "507792": (-164, "truce"), "521796": (-173, "el-salvador"), "535291": (-420, None), "535963": (-205, "bessent"), "553583": (-1454, "pusha"),
 "567265": (-71, "rare earth"), "690390": (-103, "epstein"), "677397": (-130, "evacuate"), "578523": (-1272, "checkout")}
A = "https://www.aol.com/"; TB = "https://www.theblock.co/"
T = {"253587": ("2024-05-20 19:13", EX, TB + "post/295474/ethereum-etfs-odds-of-approval-improve-as-it-appears-biden-admin-perhaps-wants-to-appear-more-crypto-friendly-bloomberg-etf-analyst"),
 "504467": ("2024-10-18 23:19", FP, "https://content.govdelivery.com/accounts/USFDIC/bulletins/3bd0060"), "509047": ("2024-11-13 14:34:13", FP, TB + "post/326245/pepe-price-surges-amid-robinhood-listing-and-coinbases-plan-to-add-the-memecoin"),
 "507699": ("2024-11-28 05:37:02", EX, "https://threadreaderapp.com/thread/1862007773191708760.html"), "516707": ("2025-03-31 14:10:16", FP, "https://fortune.com/2025/03/31/circle-jpmorgan-chase-crypto-usdc-citi-ipos-spac-sec/"),
 "524448": ("2025-04-01 00:58", FP, "https://abc13.com/post/hooters-bankruptcy-restaurant-chain-files-chapter-11/16113476/"), "255343": ("2024-04-17 22:01:31", FP, "https://rollcall.com/2024/04/17/house-bill-gives-up-to-a-year-to-sell-tiktok-eyes-russian-assets/"),
 "527294": ("2025-05-09 04:28:45", FP, "https://decrypt.co/318712/steak-n-shake-to-roll-out-us-bitcoin-payments-nationwide"), "532897": ("2025-04-30 21:52:19", FP, "https://kyivindependent.com/breaking-ukraine-us-sign-minerals-deal/"),
 "518080": ("2025-04-06 07:13:08", FP, "https://beebom.com/meta-releases-llama-4-ai-models-beats-gpt-4o-grok-3-lmarena/"), "529221": ("2025-06-27 14:19:30", DI, "https://www.npr.org/2025/06/27/nx-s1-5435786/scotus-birthright-citizenship-universal-injunctions"),
 "555452 524142": ("2025-07-29 23:24:52", EX, "https://earthquake.usgs.gov/earthquakes/eventpage/us6000qw60"), "553590": ("2025-08-18 23:59:44", FP, TB + "post/367359/spac-king-chamath-palihapitiya-looking-to-raise-250-million-american-exceptionalism-vehicle-to-invest-in-ai-defi-defense-or-energy"),
 "575628": ("2025-09-29 07:51", EX, "https://www.globalsecurity.org/wmd/library/news/iran/2025/09/iran-250929-ec01.htm"), "559003": ("2025-10-15 15:20:38", FP, TB + "post/374772/occ-grants-preliminary-approval-to-erebor-bank-a-peter-thiel-backed-startup-focusing-on-crypto-an-ai"),
 "576830": ("2025-10-23 15:40:51", FP, "https://www.aljazeera.com/news/2025/10/23/brazils-president-lula-announces-he-will-seek-a-fourth-term-in-2026"), "677322 675479": ("2025-12-08 01:25", FP, "https://www.nationthailand.com/news/general/40059380"),
 "676709": ("2025-12-18 23:02:44", FP, A + "articles/tiktok-finally-signs-deal-sell-230244535.html"), "564446": ("2025-12-31 04:19:07", FP, "https://www.nbcnews.com/politics/donald-trump/trump-issues-first-vetoes-second-term-colorado-florida-congress-rcna251646"),
 "834278": ("2026-01-16 18:21:12", FP, A + "articles/ads-coming-chatgpt-182112254.html"), "565930": ("2026-01-22 18:32:24", FP, "https://electrek.co/2026/01/22/tesla-starts-robotaxi-rides-without-safety-monitor-in-austin-what-you-need-to-know/"),
 "677405": ("2026-01-30 00:45:42", FP, "https://www.al-monitor.com/originals/2026/01/trump-says-he-planning-talk-iran"), "677332 913814": ("2026-01-31 01:47:24", FP, "https://bankingjournal.aba.com/2026/01/metropolitan-capital-bank-closed-in-illinois/"),
 "916732 1180303 661699": ("2026-02-28 13:50", FP, "https://www.yahoo.com/news/articles/irans-supreme-leader-khamenei-irgc-135000598.html"), "677393 1117230": ("2026-03-02 00:53", FP, "https://www.pravda.com.ua/eng/news/2026/03/02/8023407"),
 "1280196": ("2026-03-05 16:01:12", FP, TB + "news/regulation/2026-03-05-suspect-alleged-46-million-us-marshals-crypto-theft-arrested-saint-martin-fbi-392431"), "1145544": ("2026-03-05 18:28:09", FP, "https://www.tmz.com/2026/03/05/president-trump-ready-to-fire-kristi-noem/"),
 "1366286": ("2026-03-27 00:11:08", FP, A + "articles/controversial-looksmaxxing-influencer-clavicular-arrested-001108220.html"), "532742 546305": (IRAN25, EX, "data/raw/events.csv"), "532741": (US25, EX, "data/raw/events.csv"),
 "664747 916440 701039": (MAD, EX, "data/raw/events.csv"), "1122555 1198423 1198451 1221319 666696 1170221 1198784": (IRAN26, EX, "data/raw/events.csv")}
OLD_DISPUTED = {4, 9, 16, 29}  # rows of stage2_anchor_check_B.csv where the choice of the news was subjective


def article(jump, off, pat):
    g = jump.floor("15min"); fs = [str(D / k / f"{(g + pd.Timedelta(minutes=15 * i)):%Y%m%d%H%M%S}.parquet") for i in range(-100, 6) for k in ("gkg", "men")]; fs = [f for f in fs if __import__("os").path.exists(f)]
    x = duckdb.sql(f"select url, title, pub, seen from read_parquet({fs})").df(); sn = pd.to_datetime(x.seen, format="%Y%m%d%H%M%S", utc=True); pb = pd.to_datetime(x["pub"].where(x["pub"].str.len() == 14), format="%Y%m%d%H%M%S", utc=True, errors="coerce")
    x["t"] = pb.where(pb.notna() & (sn >= pb) & (sn - pb <= pd.Timedelta(minutes=90)), sn); d = ((x.t - jump).dt.total_seconds() / 60 - off).abs() <= .6
    if pat: d &= (x.title + " " + x.url).str.lower().str.contains(pat, regex=True)
    x = x[d].sort_values(["t", "url"]); assert len(x), (jump, off, pat); return x.t.iloc[0], x.url.iloc[0]


def main():
    E = pd.read_parquet(PROC / "stage2_events_jump.parquet"); y = E[(E.set == "B") & (E.cls == "core") & (E.n6 >= MINPL)].copy(); y["mid"] = y.market_id.astype(str); t0j = y.set_index("mid").t0_jump; N = {}
    for tab, q in ((G, FP), (GD, DI)):
        for ids, (off, pat) in tab.items():
            j = min(t0j[i] for i in ids.split()); t, u = article(j, off, pat); N.update({i: (t, q, u) for i in ids.split()})
    for ids, (t, q, u) in T.items(): N.update({i: (pd.Timestamp(t, tz="UTC"), q, u) for i in ids.split()})
    o = pd.read_csv(TAB / "stage2_anchor_check_B.csv"); o["mid"] = o.market_id.astype(str)
    for r in o[o.err_min.notna()].itertuples(): N[r.mid] = (pd.Timestamp(r.news_utc), DI if r.order in OLD_DISPUTED else {"exact": EX, "upper": FP}[r.kind], r.source_url)
    bad = set(N) - set(y.mid); assert not bad, bad
    y["t_news_utc"] = pd.to_datetime([N[i][0] if i in N else pd.NaT for i in y.mid], utc=True); y["quality"] = [N[i][1] if i in N else "NOT_FOUND" for i in y.mid]; y["source_url"] = [N[i][2] if i in N else "" for i in y.mid]
    y["jump_minus_news_min"] = ((y.t0_jump - y.t_news_utc).dt.total_seconds() / 60).round(); y["t0_v"] = y[["t_news_utc", "t0_jump"]].min(axis=1)
    # placebo counts around the new anchors (same rules as step 1b)
    m = pd.read_parquet(INT / "candidates.parquet").set_index("market_id"); ev = m[m.event_id.isin(set(y.event_id))]
    b = pd.concat([pd.read_parquet(f) for f in sorted((INT / "bars").glob("*.parquet"))]); b["mi"] = pd.to_datetime(b.mi, utc=True); b = b[b.market_id.isin(ev.index)].sort_values(["market_id", "mi"]); J = {}
    for i, g in b.groupby("market_id"):
        r = JB.grid(g, m.close_ts[i]); J[i] = [] if r is None else [r[0] + int(k[0]) for k in JB.jumps(r[1], r[2], .20)]
    ser = {e: [j for i in x for j in J.get(i, [])] for e, x in ev.groupby("event_id").groups.items()}; ep = JB.ep
    kn = pd.read_csv(ROOT / "data/raw/events.csv"); kn = kn[kn.t_first_public_utc.notna()]; kt = {k: [ep(t) for t in kn[kn.event_id.str.contains(r)].t_first_public_utc] for k, r in (("iran", "iran|us_strike"), ("maduro|venezuela", "maduro"))}
    out = []
    for r in y.itertuples():
        on = ep(r.t0_jump); bl = {x for x in ser[r.event_id] + J[r.market_id] if abs(x - on) > 360}
        for k, v in kt.items():
            if re.search(k, r.question, re.I): bl |= {x for x in v if abs(x - on) > 360}
        f = lambda t, off, w: len(JB.placebo_ends(ep(r.open_ts), ep(t) - off, w, bl)); a = {"chk_n6": f(r.t0_jump, 60, 6), "chk_n24": f(r.t0_jump, 60, 24)}
        for w, off in ((24, 120), (24, 60), (24, 240), (1, 120), (6, 120), (72, 120)): a[f"v_n{w}_{off}"] = f(r.t0_v, off, w); a[f"j_n{w}_{off}"] = f(r.t0_jump, off, w)
        out.append(a)
    y = pd.concat([y.reset_index(drop=True), pd.DataFrame(out)], axis=1); assert (y.chk_n6 == y.n6).all() and (y.chk_n24 == y.n24).all(); print("self-check: old placebo counts reproduced for", len(y), "events")
    y["verified"] = y.quality.isin([EX, FP]); y["news_date_ok"] = True; keep = ["market_id", "event_id", "question", "category", "jcluster", "t0_jump", "jump_size", "gap_min", "t_news_utc", "quality", "source_url", "jump_minus_news_min", "verified", "t0_v"] + [c for c in y if re.match("[vj]_n", c)]
    y[keep].sort_values("t0_jump").to_csv(TAB / "stage2_news_times.csv", index=False); y.drop(columns=["chk_n6", "chk_n24", "news_date_ok"]).to_parquet(PROC / "stage2_events_verified.parquet", index=False)
    v = y[y.verified]; d = v.jump_minus_news_min; q = lambda s: s.quantile([.05, .1, .25, .5, .75, .9, .95]).round().tolist(); rows = []
    print(y.groupby("quality").agg(events=("mid", "size"), clusters=("jcluster", "nunique"))); print("verified", len(v), "events", v.jcluster.nunique(), "clusters", v.event_id.nunique(), "event_ids")
    for n, x in (("exact", v[v.quality == EX]), ("first_publication", v[v.quality == FP]), ("verified", v), ("new (not in #70)", v[~v.mid.isin(o.mid)])):
        e = x.jump_minus_news_min; print(n, len(e), "median", e.median(), "median abs", e.abs().median(), "q", q(e), {f">{k}": int((e > k).sum()) for k in (15, 60, 120, 240, 720)}, "news later than jump by >60:", int((e < -60).sum()), ">120:", int((e < -120).sum()))
    for n, x, p in (("B-verified, t0", v, "v"), ("exact only", v[v.quality == EX], "v"), ("verified + disputed", y[y.quality != "NOT_FOUND"], "v"), ("all 219, t0_jump", y, "j")):
        for w, off in ((24, 120), (24, 60), (24, 240), (1, 120), (6, 120), (72, 120)):
            c = x[f"{p}_n{w}_{off}"]; k = x[c >= MINPL]; rows.append(dict(set=n, W=w, end=-off, events=len(x), ge20=len(k), clusters_ge20=k.jcluster.nunique(), median_placebos=c.median(), min_p_median=round(1 / (1 + k[f"{p}_n{w}_{off}"].median()), 4) if len(k) else None))
    r = pd.DataFrame(rows); r.to_csv(TAB / "stage2_verified_counts.csv", index=False); print(r.to_string()); k = v[v.v_n24_120 >= MINPL]; print("category", k.category.value_counts().to_dict(), "all219", y.category.value_counts().to_dict(), "year", k.t0_jump.dt.year.value_counts().to_dict())
    print("late jumps\n", v[d > 120][["mid", "question", "quality", "jump_minus_news_min"]].to_string()); print("late sources\n", v[d < -120][["mid", "question", "quality", "jump_minus_news_min"]].to_string())


if __name__ == "__main__": main()
