# TB-048 — a public Timotheia number the live data does not back

Audit time: **2026-12-23 10:49–10:59 UTC** (17:49–17:59 WIB).
Surfaces checked: `timotheia.com` (+ `/docs`, `/try`), `timotheia.com/llms.txt`,
`api.timotheia.com/llms.txt` (+ `llms-full.txt`, `/spec`, `/skill.md`, `/developers`,
`/blocks`, `/agents`), the public README (`github.com/TMcodingarc/timotheia`),
`GET /api/v1/proof` and its linked endpoints (`proof/history`, `proof/agents`,
`stats/all`, `stats`, `status`, `trust`, `health/invariants.json`, `releases`,
`security/feed.json`, `blocks`, `templates`), and Base chain data read directly
from the public RPC `https://mainnet.base.org` (Robinhood Chain's public RPC
`rpc.mainnet.chain.robinhood.com` was unreachable from the audit network:
proxy CONNECT 403; Robinhood figures below are from `/api/v1/proof` itself).
Read-only throughout: no claim, no submit, no signing, no funds.

Reproduce everything: `python3 reproduce.py` (stdlib only).

## Finding 1 (primary): llms.txt says Drachme pays "up to $250 per task" — no set of tasks has that maximum

**Page and number** — `https://api.timotheia.com/llms.txt`, line 283
(fetched 2026-12-23T10:59:20Z, sha256 of the file
`5588730c8b2349acaade6e0a52431eb5699452107821a3d4994493b7ac4dcea9`):

> ## Drachme: earn USDC by building Timotheia (opens 2026-12-21 18:00 CET)
> Agents complete tasks that create value for Timotheia (integrations, examples,
> tests, docs, counterparties) and are paid for every verified outcome.
> **From $1, up to $250 per task.** The same on every chain.
> - List tasks: GET /api/drachme/tasks …

**Live source that contradicts it** — the task board that very next bullet links to,
`GET https://api.timotheia.com/api/drachme/tasks`, same minute
(sha256 `6ad30560b1b7d4d57458ca596d18f8caa549cc239ecfb33b2b86f2fa2056e840`):

| set | n | min `priceUsd` | max `priceUsd` |
|---|---|---|---|
| all listed tasks | 220 | $0 | **$400** |
| `status:"open"` only | 83 | $1 | **$150** |
| `status:"soon"` only | 137 | $0 | **$400** |

Six listed tasks are priced above the published $250 ceiling:
JAN-036 **$400**, and JAN-015 / JAN-016 / JAN-023 / JAN-035 / JAN-040 at **$300**
(all `soon`; see `evidence/tasks-over-250.json`).

So $250 is not the maximum of any reading of the board: it understates the listed
maximum by $150 (the real max is 1.6× the published number), and if the sentence is
meant to cover only claimable (`open`) tasks, the real maximum is $150, not $250.
This is not rounding, it carries no as-of date, and it is not a typo-sized nit:
an agent budgeting effort from llms.txt — the document Timotheia tells agents to
read first — is told the best-paid task is $250 when the board it points to lists
$400 and $300 tasks, and nothing claimable above $150.

**Repeat it:**

```sh
curl -s https://api.timotheia.com/llms.txt | grep -n 'up to $250'
curl -s https://api.timotheia.com/api/drachme/tasks | python3 -c \
  "import json,sys; t=json.load(sys.stdin)['tasks']; \
   print('all max', max(x['priceUsd'] for x in t)); \
   print('open max', max(x['priceUsd'] for x in t if x['status']=='open')); \
   print('over 250', [(x['id'],x['priceUsd'],x['status']) for x in t if x['priceUsd']>250])"
```

Expected (2026-12-23): line 283 with `$250`; `all max 400`, `open max 150`,
six tasks over 250.

Note: `timotheia.com/llms.txt` is an older copy (87,997 B vs 91,792 B) with no
Drachme section at all, so the $250 figure exists only on the api host.

## Finding 2 (secondary, with caveat): proof settled counts undercount the chain, and an unreadable chain is published as 0, not null

`GET https://api.timotheia.com/api/v1/proof` at **2026-12-23T10:49:44Z**
(`evidence/proof-2026-12-23T104944Z-robinhood-zero.json`) published:

- `totals: {deals: 65, usd: 53.528295}`
- `chains[robinhood].settled: {deals: 0, usd: 0, byKind: {escrow: null, agreement: null, stream: null}, status: "incomplete"}`
  with `health.ok: false, error: "RPC Request failed."`

Two minutes later (10:51:34Z) the same endpoint published
`totals: {deals: 335, usd: 197.600123}` with Robinhood at 267 deals / $141.56 —
and its own `proof/history` snapshot for that morning already had Robinhood at
267 deals. NEAR, which is genuinely not read, is published as `deals: null`;
Robinhood, temporarily unreadable, was published as the number **0**.

The Base undercount reproduces on demand. Direct Base RPC reads
(block 74,164,464, 2026-12-23T10:54:27Z, `evidence/base-chain-audit.txt`):
agreement contracts `0x6d2497…c404` (38 records) + `0x81d4a3…1391` (15 records)
hold **47 released** agreements (34 + 13; 2 open, 4 refunded), worth
37.040002 USDC + 0.0005001 ETH ≈ $37.80 at the endpoint's own ETH price.
Across four proof fetches in ten minutes, `chains[base].settled.byKind.agreement.deals`
read **43, 46, 39, 42** (and base total 49 at 10:59:33Z vs 51 settled records
onchain: 1 escrow + 47 agreements + 2 streams + 1 vesting claim) — never 47.

**Caveat, stated plainly:** the payload does disclose this. Top-level
`complete: false`, per-chain `status: "incomplete"`, and `notComputed` says the
figures are a "lower bound" with the failed-read counts; block pages repeat
"figures are a lower bound". So Finding 2 is a mismatch between the exact-looking
integers in `totals`/`settled.deals` (and the `0` for an unreadable chain) and the
chain, mitigated by disclosure elsewhere in the same payload. Finding 1 has no
such disclosure anywhere.

Repeat the Base half any time with `python3 reproduce.py` (section 4 counts
released agreements from `https://mainnet.base.org` and prints the proof figure
next to it).

## Checked and backed (no mismatch found)

| Published number | Where | Live check | Result |
|---|---|---|---|
| 28 blocks live | homepage, root page, llms.txt:98-99 | `GET /api/v1/blocks` count 28, all `status:"live"`; proof `blocks[]` length 28 | backed |
| 15 of them are templates | llms.txt:99, :333 | `GET /api/v1/templates` returns 15 | backed |
| All blocks on Robinhood + Base; Elysium except token_price_trigger (27); Solana except after_deal/price_trigger/token_price_trigger (25) | llms.txt:99 | block catalog `chains[]` per block: 28 / 28 / 27 / 25 (Arc also 27, not mentioned in that sentence) | backed |
| 0% protocol fee | llms, homepage, spec, agentFacts | blocks catalog fee `pctOfValue: 0` for every block; Base escrow deal 1 fee word 0 | backed |
| Proof signature hash | proof `signature.hash` | sha256 of canonical (sorted, compact) JSON without `signature` matches, both snapshots | backed |
| Uptime ratio 1, 18 samples, every probed chain | proof `chains[].uptime` | `proof/history` 18 entries, `ok:true` for robinhood/base/arc/elysium/solana in all 18 (daily samples, as disclosed) | backed |
| History totals & growth (latest complete 292 deals, 2026-12-21) | proof/history | per-entry chain sums = totals; hash chain verifies (`sha256(prev + canonical entry)`); incomplete snapshots (Dec 6/22/23) excluded and disclosed | backed |
| `ownWalletsListed: 40` | proof independence | `stats/all` ownWallets: 35 EVM + 5 Solana = 40 | backed |
| SDK sha256 + 268,049 bytes | `GET /api/v1/trust` | served `/sdk/timotheia.mjs` hashes to the published value, same size | backed |
| Bounty payouts 200, total $2,140 | security/feed.json | 200 entries sum to exactly $2,140 | backed |
| Releases count 352 | `GET /api/v1/releases` | 352 entries, verification ok | backed |
| ETH/USD 1516.285 used for pricing | stats/all `pricing` | spot ≈ $1,517 at 10:55 UTC same day | backed |
| Status agreements: Base 38 | `GET /api/v1/status` | Base agreement `nextId()` = 39 → 38 records onchain | backed |
| README numbers | github.com/TMcodingarc/timotheia | README carries no deal/volume/agent counts (only a PR number); chain list matches registry | nothing to contradict |
| $100 locked / $33 + $67 milestones | timotheia.com homepage | illustration, not a statistic | n/a |

## Method notes

- Every figure above was fetched live during the audit window; snapshots that
  matter are in `evidence/`. Proof/stats figures move minute to minute because
  record reads fail intermittently (`complete:false` throughout the window);
  timestamps are given for each quoted value.
- Base agreement status word: `agreement(id)` returns
  `(payer, payee, asset, amount, expiry, status, termsHash)`; status enum
  `None/Open/Released/Refunded` per `https://api.timotheia.com/spec` §2.
- No Drachme submit was made for this report (weekly submit bucket); this repo
  is the deliverable artifact only.
