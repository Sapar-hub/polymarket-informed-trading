"""Check exact-duplicate trade rows against on-chain OrderFilled logs (Polygon RPC).

Samples 200 trade_ids that contain exact-duplicate rows (+50 control trade_ids without),
fetches eth_getTransactionReceipt and compares, per trade_id, the multiset of
(maker, shares) of maker fills in the logs with the dataset rows.
Output: data/interim/stage1/dup_rpc_check.csv, logs/stage1_dup_rpc.log
"""
from __future__ import annotations
import json, time, random
from collections import Counter
import requests, pandas as pd
from common import ROOT, cfg, con, trades_sql, logger

c = cfg(); db = con(c); log = logger("stage1_dup_rpc"); T = trades_sql(c)
OUT = ROOT / c["paths"]["interim"]
RPCS = ["https://polygon-bor-rpc.publicnode.com", "https://polygon.drpc.org"]
EXCHANGES = {"0x4bfb41d5b3570defd03c39a9a4d8de6bd8b8982e", "0xc5d563a36ae78145c45a50134d48a1215220f80a"}

# --- keccak256 (pure python, for the event topic; avoids an extra dependency)
def keccak256(data: bytes) -> bytes:
    RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
          0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
          0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
          0x000000000000800A, 0x800000008000000A, 0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
    R = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
    M = (1 << 64) - 1
    rot = lambda x, n: ((x << n) | (x >> (64 - n))) & M if n else x
    rate = 136
    msg = bytearray(data) + b"\x01"
    while len(msg) % rate: msg += b"\x00"
    msg[-1] |= 0x80
    S = [[0] * 5 for _ in range(5)]
    for off in range(0, len(msg), rate):
        blk = msg[off:off + rate]
        for i in range(rate // 8):
            S[i % 5][i // 5] ^= int.from_bytes(blk[8 * i:8 * i + 8], "little")
        for rnd in range(24):
            C = [S[x][0] ^ S[x][1] ^ S[x][2] ^ S[x][3] ^ S[x][4] for x in range(5)]
            D = [C[(x - 1) % 5] ^ rot(C[(x + 1) % 5], 1) for x in range(5)]
            S = [[S[x][y] ^ D[x] for y in range(5)] for x in range(5)]
            B = [[0] * 5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    B[y][(2 * x + 3 * y) % 5] = rot(S[x][y], R[x][y])
            S = [[B[x][y] ^ ((~B[(x + 1) % 5][y]) & B[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
            S[0][0] ^= RC[rnd]
    return b"".join(S[i % 5][i // 5].to_bytes(8, "little") for i in range(4))

assert keccak256(b"").hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"
TOPIC = "0x" + keccak256(b"OrderFilled(bytes32,address,address,uint256,uint256,uint256,uint256,uint256)").hex()
log.info("OrderFilled topic0 = %s", TOPIC)

# --- sample trade_ids: random days 2025-2026 (where duplicates concentrate), seeded
rng = random.Random(c["seed"])
days = db.sql(f"select distinct year, month, day from {T} where year>=2025").df().values.tolist()
rng.shuffle(days)
dup_ids, ctl_ids = [], []
for y, m, d in days:
    if len(dup_ids) >= 200 and len(ctl_ids) >= 50: break
    Td = f"(select * from {T} where year={y} and month='{m}' and day='{d}')"
    g = db.sql(f"""select trade_id, max(k) mk from (select trade_id, count(*) k from {Td}
        group by trade_id, prediction_id, maker_address, taker_address, price, quantity, taker_bought) group by 1""").df()
    du = g[g.mk > 1].trade_id.tolist(); ct = g[g.mk == 1].trade_id.tolist()
    dup_ids += rng.sample(du, min(len(du), 10)); ctl_ids += rng.sample(ct, min(len(ct), 3))
dup_ids, ctl_ids = dup_ids[:200], ctl_ids[:50]
ids = pd.DataFrame({"trade_id": dup_ids + ctl_ids, "group": ["dup"] * len(dup_ids) + ["control"] * len(ctl_ids)})
db.register("ids", ids)
rows = db.sql(f"select t.trade_id, lower(maker_address) maker, quantity from {T} t join ids using(trade_id) where year>=2025").df()

def rpc(method, params):
    for url in RPCS:
        for attempt in range(3):
            try:
                r = requests.post(url, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, timeout=30).json()
                if "result" in r: return r["result"], url
            except Exception as e:  # network hiccup -> retry / fallback
                log.info("rpc error %s %s", url, e)
            time.sleep(1 + attempt)
    return None, None

res = []
for tid, grp in ids.itertuples(index=False):
    rc, url = rpc("eth_getTransactionReceipt", [tid])
    ds = rows[rows.trade_id == tid]
    ds_ms = Counter((m, round(q, 6)) for m, q in zip(ds.maker, ds.quantity))
    rec = {"trade_id": tid, "group": grp, "rpc": url, "receipt_found": rc is not None, "n_rows": len(ds),
           "n_rows_dup_extra": sum(v - 1 for v in ds_ms.values())}
    if rc:
        fills = []
        for lg in rc["logs"]:
            if lg["address"].lower() in EXCHANGES and lg["topics"][0] == TOPIC:
                maker = "0x" + lg["topics"][2][-40:]; taker = "0x" + lg["topics"][3][-40:]
                w = [int(lg["data"][2 + 64 * i: 66 + 64 * i], 16) for i in range(5)]  # makerAsset, takerAsset, makerAmt, takerAmt, fee
                shares = (w[2] if w[0] != 0 else w[3]) / 1e6  # token side amount
                fills.append((maker.lower(), taker.lower(), round(shares, 6)))
        mf = [f for f in fills if f[1] not in EXCHANGES]  # maker fills (taker-order fill has taker = exchange)
        lg_ms = Counter((m, s) for m, _, s in mf)
        rec.update(n_orderfilled=len(fills), n_maker_fills=len(mf), n_logs_dup_extra=sum(v - 1 for v in lg_ms.values()),
                   multiset_equal=(lg_ms == ds_ms), status=rc.get("status"))
    res.append(rec)
    time.sleep(0.15)
df = pd.DataFrame(res); df.to_csv(OUT / "dup_rpc_check.csv", index=False)
log.info("per group:\n%s", df.groupby("group").agg(n=("trade_id", "size"), receipt=("receipt_found", "mean"),
         rows=("n_rows", "sum"), maker_fills=("n_maker_fills", "sum"), dup_extra_rows=("n_rows_dup_extra", "sum"),
         dup_extra_logs=("n_logs_dup_extra", "sum"), multiset_equal=("multiset_equal", "mean")).to_string())
