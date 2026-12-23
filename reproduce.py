#!/usr/bin/env python3
"""TB-048 reproduction: public Timotheia numbers vs live data. Stdlib only, read-only."""
import json
import urllib.request
from datetime import datetime, timezone

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "tb-048-audit"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode()

def rpc(url, method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    last = None
    for _ in range(4):
        try:
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "User-Agent": "tb-048-audit"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)["result"]
        except Exception as e:  # public RPCs rate-limit / drop; retry a few times
            last = e
    raise last

print("utc", datetime.now(timezone.utc).isoformat())

# 1) Published number: llms.txt Drachme max
llms = get("https://api.timotheia.com/llms.txt")
for i, line in enumerate(llms.splitlines(), 1):
    if "up to $250 per task" in line:
        print(f"llms.txt:{i}: {line}")

# 2) Live data behind it: the task board llms.txt links to in the next bullet
tasks = json.loads(get("https://api.timotheia.com/api/drachme/tasks"))["tasks"]
for label, subset in [("all listed", tasks),
                      ("open only", [t for t in tasks if t["status"] == "open"]),
                      ("soon only", [t for t in tasks if t["status"] == "soon"])]:
    prices = [t["priceUsd"] for t in subset]
    print(f"tasks {label}: n={len(subset)} min=${min(prices)} max=${max(prices)}")
print("tasks priced over $250:",
      [(t["id"], t["priceUsd"], t["status"]) for t in tasks if t["priceUsd"] > 250])

# 3) Proof endpoint totals (note complete=false / lower-bound caveat in the payload)
proof = json.loads(get("https://api.timotheia.com/api/v1/proof"))
print("proof asOf", proof["asOf"], "complete", proof["complete"], "totals", proof["totals"])
for c in proof["chains"]:
    print(" proof chain", c["chain"], c["settled"]["deals"], c["settled"]["usd"], c["settled"]["status"])

# 4) Base chain directly: count released agreements, both contract generations.
#    agreement(id) word 5 = status (0 None, 1 Open, 2 Released, 3 Refunded, per /spec).
BASE_RPC = "https://mainnet.base.org"
NEXT_ID = "0x61b8ce8c"      # nextId()
AGREEMENT = "0xd5a7420d"    # agreement(uint256)
released = 0
for contract in ["0x6d2497adD067d06490b6D9Ed2a1F80710b4Ec404",   # current
                 "0x81d4a3A3B4cDd43C32B14949A15521b4CE7A1391"]:  # previous
    next_id = int(rpc(BASE_RPC, "eth_call", [{"to": contract, "data": NEXT_ID}, "latest"]), 16)
    count = 0
    for i in range(1, next_id):
        data = AGREEMENT + format(i, "064x")
        out = rpc(BASE_RPC, "eth_call", [{"to": contract, "data": data}, "latest"])[2:]
        status = int(out[5 * 64:6 * 64], 16)
        count += status == 2
    print(f"base agreement {contract}: records={next_id - 1} released={count}")
    released += count
print("base released agreements onchain (both generations):", released)
base = next(c for c in proof["chains"] if c["chain"] == "base")
print("proof base settled byKind:", base["settled"]["byKind"])
