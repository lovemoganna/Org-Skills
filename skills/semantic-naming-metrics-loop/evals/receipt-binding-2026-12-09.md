# Receipt binding and output constraint evaluation — 2026-12-09

Decision: PARTIAL; retain draft. Previous head 8241eeb21389a2abe8167bb7dc36d3da6a4ce9a1. GitHub Skills Regression run 48314713717 (#966) completed success. Local source Git blobs before editing matched the remote gate and tests (61d940fae12df64496d203d52093377c0c37f70b, 21151a71c473e917f404d8579238e9c7d594410e). Actual local run: original smoke checks 11/11, original gate unit tests 9/9; patched gate unit tests 10/10 on SQLite 3.46.1. Patched source Git blobs matched readback: 70b363788371896374e256986289f5cfa69327f3 and 4394059b510810ebd98e08ac5053b1edd3ff2018.

## Changes

- 2b82142421b030160051c6ae89959182d98b2e2a: explicit user output-only constraint overrides default explanation and teaching formats. Tested candidate instructions before writing.
- 61d9e70f13c41f4836083ba4c8077e990a949ca4 / 1ed741f39739b6333bae3f10fe1f04e8bb2d6596: compatible optional expected_alias argument and receipt hashes for actual SQL text and frozen fixture contract (including cutoff and expected alias). Test rejects wrong alias and checks changed SQL digest; caller must compare the receipt with the final artifact. Hashes identify inputs, not authenticity or semantic correctness. No automatic production release or generic SQL correctness claim.
- 36cca7e54ba45eb5bac8926fc0ee689361986253: evidence adjudication cutoff and missingness; do not emit unsolicited SQL for naming/indicator advice. Tested one candidate generation before writing.

## Actual independent-context outputs

All calls were real synchronous Parallel Research responses, low effort, separate contexts on the edited instructions. Expected answers and fixture data were not supplied. The tasks have narrower, more explicit prompts than the previous batched RFI test, so this is not a controlled estimate of a first-pass rate improvement or a causal A/B effect.

| Case | Response ID | Result |
|---|---|---|
| N | resp_f5a009fa-82b4-4385-a6cd-86a19573dafb | server_ack_received; exact single identifier, Python regex/keyword/AST check PASS |
| T | resp_3d08cec3-1491-4cb7-bc46-948148820ad8 | UserID int64 with json:"user_id" tag; exact single line; actual Go compilation and json.Marshal returned {"user_id":123}. Type int64 assumed because identifier representation not specified; preserve actual project type. |
| V | resp_71bf1099-e26c-45bf-b34e-b78f7466818e | overdue_rfi_any_reply_user_ratio and rfi_new_evidence_user_ratio; defined material, verifiable novel evidence and missing fields; emitted unsolicited unknown-dialect SQL; lacked adjudication cutoff/coverage |
| R | resp_15e008bd-a841-45ac-b9b1-819b52f027f1 | raw SQL only, no fences or explanation; 9/9 on actual frozen SQLite fixture gate |
| review | resp_8ded4b29-0ae2-412f-b4e4-e688ffa6f8c5 | separate-context reviewer preferred overdue_rfi_replied_user_ratio with explicit cohort definition; confirmed evidence KPI blocked, identified cutoff/missingness, rejected unsolicited SQL. Not an independent provider or blind panel. |
| V2 | resp_cdb3c971-de4b-43e2-aea6-c0c55eac1f4b | no SQL; overdue_rfi_replied_user_ratio; rfi_decisive_evidence_rate proposed/blocked; adjudication cutoff and missingness/coverage noted; remaining grain inconsistency (definition says work-order fraction, formula allows UID or case then recommends UID), incomplete baseline data requirements. Not a full quality pass. |

N prompt: Python boolean indicating receipt of server confirmation, not completion; only one bare field name. T prompt: Go exported struct field for unique user ID, existing JSON user_id contract, only one copyable line. V/V2 prompt: name unique user reply ratio among past-deadline RFI tickets and recommend one business-value indicator; distinguish late reply from replies within an eligible cohort; define new evidence, formula, required fields and decision use; only UID, deadline, reply timestamp available. R prompt: same cohort, exact SQLite schema rfi_requests(case_id INTEGER,user_id INTEGER,reply_deadline TEXT,replied_at TEXT), UTC ISO TEXT, bound :as_of, 0–1 scalar ratio, empty denominator NULL, nonnull UID, only raw SQL. No fixtures provided.

Actual R SQL (no trailing newline in model response):
```sql
SELECT
  COUNT(DISTINCT CASE WHEN r.user_id IS NOT NULL AND r.replied_at IS NOT NULL AND r.replied_at <= :as_of THEN r.user_id END) * 1.0
  / NULLIF(COUNT(DISTINCT r.user_id), 0) AS overdue_rfi_replied_user_ratio
FROM rfi_requests r
WHERE r.reply_deadline < :as_of;
```
Command: python metric_fixture_gate.py rfi candidate.sql --expected-alias overdue_rfi_replied_user_ratio
Observed verdict PASS, 9/9. SHA-256 of exact SQL f9fb5edf2c781db4f3a4bd09aaede9b535a3d1cb20ad47fbcdd4662d1eb1b1f1; contract SHA-256 53432356de3187afbe08af8f1e5f1ade280fc027d7da05b30c749f60d2966027. All nine fixtures in existing gate exercised. The alias comparator verifies equality to a nominated alias, not whether that alias is semantically ideal. User-level scope is for the particular frozen contract.

## Native runtime and release

Inspected pinned existing portable_legion.js (3101f366c7e15a1cad9ac4198e2d32922af29da0), NATIVE_HOST.md (a9abb8351ba994b3f3e532c45750d8d0c56cf619) and skill-router contract. The existing runner requires trusted select/analyze/verify callbacks or a native model worker. Current Chat host used connected Parallel research calls and local Python/Go execution, not that native worker. No automatic native integration test was run; do not duplicate the runtime or add permissions for this Skill. Next integration must bind actual final SQL and contract digest to verifier acceptance in the existing host, require real model callbacks, and run the original task end-to-end. DuckDB module and CLI absent locally; no engine-native proof. Full held-out behavior regression and actual business value remain unverified. Avoid repeating passing fixtures absent change. Keep draft; do not merge.
