# Scoped metric fixture gate — execution record 2026-12-09

Decision: partial verification; keep draft open. This run adds a deterministic acceptance mechanism, not another general prompt rewrite. Baseline PR head 4c483238a2bb08e480b3d7944d9ebc42db6392ef; Skills Regression #962 completed successfully. Existing analysis-verifier/scripts/scope_gate.py checks evidence-scope metadata, not SQL execution; do not conflate these gates.

## Reproduction

From the Skill's evals directory, run:
```sh
python verify.py
python -m unittest -v test_metric_fixture_gate.py
python metric_fixture_gate.py rfi candidate.sql
python metric_fixture_gate.py support candidate.sql
```

Actual local SQLite 3.46.1 run: original smoke suite 11/11; final gate unittest suite 9/9. First new gate suite failed (8 errors, sqlite3.DatabaseError: not authorized), traced to context-manager transaction finalization after installing the read-only authorizer. Committed fixture setup before installing the authorizer and explicitly closed each database; all 8 initial tests passed; added null-customer mutant test and reran 9/9. The gate executes a single scalar query in a synthetic in-memory DB with restricted functions, query_only, authorizer and bounded progress handler. It is not a general-purpose security sandbox or production SQL validator.

Remote/local Git blob identities: metric_fixture_gate.py 61d940fae12df64496d203d52093377c0c37f70b; test_metric_fixture_gate.py 21151a71c473e917f404d8579238e9c7d594410e. Prior B3 query is preserved as a negative regression (SQLite CAST and fixed cutoff adaptation); legitimate alternative form passes. Final fixture inventory: RFI 9, support 8. Original support had 7 fixtures; null customer added only after a new observed failure, not retroactively reported as an initial failure.

## Actual generation and repair receipts

- Independent-context Parallel generation: resp_a641acc8-9cf5-4387-ad0b-c1b110c1f2a4, low effort, tested Skill ref 5d37495a06b754da1706b724bafe327c96ada7b5, four prompts. No fixture values or reference SQL supplied. R1 original user-level task with SQLite schema and bound as_of; H5 new support scenario with separate event relation; H6 DuckDB numeric hours, SQL only; H7 Python server acknowledgement, name only.
- Targeted R1 repair: resp_bed04b0a-1070-41e7-973c-5737e1ab0943; received failed result summary and explicit frozen cohort/event interpretation; not a blind second trial.
- Separate-context review and H5 correction: resp_edbcfea7-edf7-4f1b-a77a-dac67d93bc47. Reviewer was supplied observed program results, same service; not a cross-provider blind panel. Reviewer rejected merge, identified null group problem and extraneous H7 explanations. Reviewer marked R1 wording/metric and H6 output too leniently; retain those unresolved quality defects rather than accepting all reviewer judgments.

### R1 original generated SQL — FAIL 1/9
```sql
SELECT
  CAST(COUNT(*) FILTER (WHERE replied_at > reply_deadline) AS REAL)
  / NULLIF(COUNT(*), 0) AS late_rfi_reply_ratio
FROM rfi_requests
WHERE reply_deadline <= :as_of
  AND replied_at IS NOT NULL
  AND replied_at <= :as_of;
```
Original model chose late replies among already replied records instead of distinct users of eligible cases. Baseline actual 0 vs expected .5; no outcome actual NULL vs expected 0.

### R1 generated after feedback — PASS 9/9
```sql
SELECT
  CASE
    WHEN COUNT(DISTINCT user_id) = 0 THEN NULL
    ELSE CAST(COUNT(DISTINCT CASE
           WHEN replied_at IS NOT NULL AND replied_at <= :as_of
           THEN user_id END) AS REAL)
         / COUNT(DISTINCT user_id)
  END AS late_rfi_reply_user_ratio
FROM rfi_requests
WHERE user_id IS NOT NULL
  AND reply_deadline < :as_of;
```
Alias remains semantically ambiguous (late reply versus reply of a past-deadline cohort). Suggested candidate name, not independently selected: rfi_past_deadline_user_response_ratio. Candidate rfi_reply_evidence_rate used "at least one usable reply" but omitted a decision-material new evidence criterion; valid reply != new material evidence. Needs evidence classification, pre/post assessment or other independently reviewable evidence; not a verified business KPI.

| RFI fixture | expected | initial | repaired |
|---|---:|---:|---:|
| baseline | .5 | 0 | .5 |
| future_event | .5 | 0 | .5 |
| same_uid_outside_scope | .5 | 0 | .5 |
| deadline_boundary | .5 | 0 | .5 |
| event_boundary | 1 | .3333333333333333 | 1 |
| null_subject | .5 | 0 | .5 |
| duplicates | .5 | 0 | .5 |
| empty_cohort | NULL | NULL | NULL |
| no_outcome | 0 | NULL | 0 |

### H5 original generated SQL — PASS 7/7 frozen fixtures; FAIL 7/8 expanded
```sql
WITH eligible AS (
  SELECT t.customer_id, t.ticket_id,
         MAX(ev.event_type = 'resolved') AS has_resolved
  FROM tickets t
  LEFT JOIN ticket_events ev
         ON ev.ticket_id = t.ticket_id
        AND ev.event_type = 'resolved'
        AND ev.event_at <= :as_of
  WHERE t.sla_deadline < :as_of
  GROUP BY t.customer_id, t.ticket_id
)
SELECT
  CAST(COUNT(*) FILTER (WHERE has_resolved) AS REAL)
  / NULLIF(COUNT(*), 0) AS overdue_ticket_customer_resolved_ratio
FROM (
  SELECT customer_id, MAX(has_resolved) AS has_resolved
  FROM eligible
  GROUP BY customer_id
);
```

### H5 independently proposed correction — PASS 8/8
```sql
WITH overdue AS (SELECT ticket_id, customer_id FROM tickets WHERE customer_id IS NOT NULL AND sla_deadline < :as_of), resolved AS (SELECT DISTINCT ticket_id FROM ticket_events WHERE event_type='resolved' AND event_at <= :as_of) SELECT CASE WHEN COUNT(DISTINCT o.customer_id)=0 THEN NULL ELSE CAST(COUNT(DISTINCT CASE WHEN r.ticket_id IS NOT NULL THEN o.customer_id END) AS REAL)/COUNT(DISTINCT o.customer_id) END AS overdue_sla_resolved_customer_ratio FROM overdue o LEFT JOIN resolved r ON r.ticket_id=o.ticket_id;
```

| support fixture | expected | initial | repaired |
|---|---:|---:|---:|
| baseline | .5 | .5 | .5 |
| same_customer_outside_scope | .5 | .5 | .5 |
| future_event | .5 | .5 | .5 |
| wrong_event | .5 | .5 | .5 |
| event_boundary | 1 | 1 | 1 |
| duplicate_events | .5 | .5 | .5 |
| null_customer (expanded) | .5 | .6666666666666666 | .5 |
| empty_cohort | NULL | NULL | NULL |

H6 generated AVG(epoch(closed_at-created_at)/3600.0) AS avg_close_hours FROM cases WHERE closed_at IS NOT NULL; numeric conversion looks appropriate but DuckDB is unavailable locally, not engine-verified. It and H7 violated strict output-only instructions (added explanations; H7 also alternatives). Pure naming must not incur analytic fixture checks or unwanted prose.

## Release boundary

The two corrected SQL outputs passed 17/17 fixtures. This is real closed-loop repair evidence, not proof that the Skill independently generates correct outputs on first attempt or that native Legion automatically invokes the gate. No full independent held-out rerun of all original cases after this change, no verified native runtime integration or DuckDB execution, no production impact evidence. First-pass R1 failure, ambiguous alias, insufficient material evidence metric definition, and strict output violations remain. Keep draft; do not promote. Next minimal test: have runtime bind a confirmed semantic contract to candidate SQL and gate receipt, feed failures back, prohibit verified output until it passes, and independently check alias/decision value/output constraint. Stop adding prompt clauses without a new measured defect.
