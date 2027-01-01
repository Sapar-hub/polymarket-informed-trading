"""Keyword rules for stage-1 market categories and market type (used by step 2)."""
from __future__ import annotations
import re

# ---------------- keyword rules (lower-cased question)
MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
R = {
    # speech/mention and post-count markets: content of statements, not the underlying event
    "mention": r'\bbe said\b|\b(say|says|said|mention|mentions)\b.*["“”\']|\bsay\b.*\b(during|at|in)\b|\b(tweet|tweets|post|posts)\b.*\d|\b\d+\+? (tweets|posts)\b',
    "elections": r"\belection|\belected\b|\bprimary\b|\bprimaries\b|\bnominee\b|\bnomination\b|\belectoral\b|\bballot\b|\bmayoral\b|\bpresidential\b|"
                 r"\bpopular vote\b|\bturnout\b|\brunoff\b|\bcaucus|\bconcede\b|\bvote share\b|\bvotes? in the\b|\bseats?\b|\bgovernor race\b|"
                 r"\bsenate race\b|\bhouse race\b|\bmidterm|\bwin [a-z\- ]{0,25}\bby \d|\bnext (prime minister|president|chancellor)\b|\bpolls?\b|\b[a-z]{2}-\d{2}\b",
    "military_geopolitics": r"\bstrikes?\b|\bairstrikes?\b|\battacks?\b|\binvade|\binvasion\b|\bwar\b|\bceasefire\b|\bcease-fire\b|\bmilitary\b|\btroops\b|"
                 r"\bmissiles?\b|\bnuclear\b|\bbomb|\bdrones?\b|\bhamas\b|\bhezbollah\b|\bhouthis?\b|\bidf\b|\bnato\b|\bgaza\b|\bukrain|\brussia|"
                 r"\bkyiv\b|\bcrimea\b|\biran|\bisrael|\btaiwan\b|\bnorth korea|\bvenezuela|\bmaduro\b|\bputin\b|\bzelensk|\bnetanyahu\b|\bkhamenei\b|"
                 r"\bhostages?\b|\bannex|\bflotilla\b|\bsyria|\bmilitia\b|\bcoup\b|\bsanctions?\b|\bgreenland\b|\bpanama canal\b|\bdiplomatic\b|\bpeace (deal|talks|agreement)\b",
    "macro_tariffs": r"\btariffs?\b|\bfed\b|\bfederal reserve\b|\bfomc\b|\binterest rates?\b|\brates?\b.*\b(cut|hike|increase|decrease)|\bbps\b|\binflation\b|\bcpi\b|"
                 r"\bpce\b|\bgdp\b|\brecession\b|\bunemployment\b|\bjobs\b|\bnonfarm\b|\bpayrolls?\b|\btreasury\b|\byields?\b|\bdebt ceiling\b|"
                 r"\btrade (deal|war|agreement)\b|(?<!glen )\bpowell\b|\becb\b|\bboe\b|\bboj\b|\bselic\b|\bcentral bank\b|\beggs?\b.*\bcost\b",
    "us_politics": r"\btrump|\bbiden\b|\bharris\b|\bvance\b|\bcongress|\bsenate\b|\bsenator\b|\bhouse of representatives\b|\bspeaker\b|\bsupreme court\b|"
                 r"\bscotus\b|\bexecutive order\b|\bcabinet\b|\bwhite house\b|\bdoge\b|\bshutdown\b|\bimpeach|\bpardon|\brepublican|\bdemocrat|\bgop\b|"
                 r"\brfk\b|\bkennedy\b|\bhegseth\b|\bepstein\b|\bdeport|\bice\b|\bkash patel\b|\bleavitt\b|\bnewsom\b|\bmamdani\b|\bfbi\b|\bdoj\b|\bu\.?s\.? government\b",
}
RX = {k: re.compile(v) for k, v in R.items()}
DEADLINE = re.compile(
    rf"\b(by|before)\b\s+(the\s+)?(end of|{MONTHS}|\d|20\d\d|q[1-4]|midnight|inauguration|election|year[- ]end)|"
    rf"\bin ({MONTHS})( 20\d\d)?\s*\??\s*$|\bin 20\d\d\s*\??\s*$|\bin (q[1-4]|20\d\d)\b.*\?$|\bthis (week|month|year)\b|"
    rf"\bfirst \d+ days\b|\bbefore 20\d\d\b|\bin ({MONTHS})\?|\b(next|the) week of\b")

def categorize(q: str, base: str, dur_h: float) -> str:
    s = q.lower()
    if base == "Sports": return "sports"
    if base == "Crypto": return "crypto_short" if ("up or down" in s or (dur_h == dur_h and dur_h < 24)) else "crypto"
    if base == "Weather": return "other"
    if RX["mention"].search(s): return "entertainment"
    if base == "Finance":  # stocks / fx / commodities unless macro or geopolitics keywords
        for k in ("macro_tariffs", "military_geopolitics"):
            if RX[k].search(s): return k
        return "other"
    for k in ("elections", "military_geopolitics", "macro_tariffs", "us_politics"):
        if RX[k].search(s): return k
    return {"Culture": "entertainment"}.get(base, "other")

def mtype(q: str) -> str:
    s = q.lower()
    return "deadline_resolved" if DEADLINE.search(s) else "fixed_date"

