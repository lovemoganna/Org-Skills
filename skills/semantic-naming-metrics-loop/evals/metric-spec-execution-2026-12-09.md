# Metric semantic contract — 2026-12-09

Decision: PARTIAL; do not promote. Baseline PR #157 head cd588eb0dac7c030aa8368ce06a2ad1550946818. Previous Skills Regression #970 (48316428334) completed successfully. Existing business-reasoning Analysis Packet separates result grain, source and metric logic; this addition is a narrow structural compiler, not a duplicate analysis pipeline or runner.

## Intervention and actual verification

Scope: only distinct non-null subjects with at least one event on an eligible past-deadline record, ratio 0–1; optional adjudicated positive event. Trusted task contract pins subject and record grain, known role bindings, available fields, mode and :as_of. Model supplies candidate name, role mapping, population/outcome and decision text; no second model-authored formula. Compiler constructs symbolic numerator and denominator from one subject key and the same eligible records; unknown evidence stays BLOCKED. No SQL generation, business-data calculation, authentication or free-text semantic proof. It preserves REVIEW_REQUIRED for every structurally accepted output. No external dependency or new runner.

Actual test execution: functions code-mode V8 JavaScript invoked compileExpiredRecordShare and runTests from the exact function definitions subsequently uploaded (using Function.toString); all 15 assertions passed. Remote readback exact. Reproduction in Node 18+: from this directory run node test_metric_spec_gate.js. Node CLI itself was not invoked this round. Prior SQLite fixture suite was not changed or rerun. Uploaded gate and test files: blobs 6c211528a00ff97557c1b0512faefd28aebf4c6e and b308726aebcb3d0ad229a70788463af252025331. The test includes transcribed actual model outputs, not invented independent responses.

## Independent-context generation and bounded repair

Parallel Research low effort, actual completed responses; no repository or test answers requested. Same provider, not a cross-provider blinded panel. The new structured-output schema and explicit contracts are an intervention; do not claim controlled A/B improvement.

| Case | Response ID | Observed gate result |
|---|---|---|
| RFI initial | resp_b174ebd1-04c7-4c02-96ff-7a48d8b469e1 | FAIL: missing request_time, baseline_time, evidence_available_time roles |
| RFI repair 1 | resp_115b662d-329b-4d33-9425-30dfa74f1c4a | FAIL: known event_time replaced by adjudication time, missing grain in name |
| RFI repair 2 | resp_33488459-b490-48fa-a5d4-45476009a0da | STRUCTURE_PASS, BLOCKED, REVIEW_REQUIRED; eight required fields absent |
| SaaS transfer | resp_290b5502-7d8d-412b-8faf-4e7205c039a2 | STRUCTURE_PASS, UNVERIFIED, REVIEW_REQUIRED; supplied field names cover required roles |
| separate semantic review | resp_624aaf09-4437-4e7a-868a-8e6d78b56180 | rejects release; material evidence condition weakened, SaaS naming ambiguous; decision impact unverified |

RFI user task: name ratio of tickets with substantive new decision evidence among all RFI tickets whose deadline is past, only uid/deadline/reply_time available, no ticket ID or evidence judgments, :as_of, ratio 0–1, ticket grain, optimize requests for evidence. SaaS user task: organizations with at least one accepted past-trial-deadline invitation among organizations with at least one such invitation, fields org_id/invitation_id/expires_at/accepted_at, :as_of, 0–1; not paid conversion. No real data provided.

RFI final name rfi_confirmed_substantive_new_evidence_ticket_ratio; canonical count of distinct ticket_id among eligible records satisfying outcome / count of distinct ticket_id among all eligible records. Eligibility deadline < :as_of. Missing fields: baseline_evidence_snapshot_time, evidence_adjudicated_at, evidence_adjudication_status, new_evidence_available_time, new_evidence_reference, prior_baseline_evidence, rfi_request_time, ticket_id. Confirmed positives / all eligible is only a lower bound on the true share conditional on valid positive classifications and complete eligible records; report record-level adjudication coverage and do not treat unknown as negative. Final model text still lacks explicit threshold that evidence must suffice to validate, exclude or materially strengthen prior judgment. Relevance/verifiability alone are necessary, not sufficient. Low share alone does not justify tightening evidence requests. The revised SKILL.md explicitly preserves this materiality guard, but no fresh generated sample after that change was tested (two repairs consumed).

SaaS final name organization_with_accepted_expired_invitation_ratio: potentially misread as acceptance after expiration, whereas canonical scope is acceptance at any time through cutoff for invitations whose deadline is past. Semantic review still required; actual data, key integrity and timestamps not verified. The same-grain compiler does not assume organizations are invitations or generate causal claims. Its formula and strict cutoff are derived from frozen contract, not the ambiguous free-text population. A less ambiguous name/definition still needs semantic review.

## Stop and release boundary

15 assertions validate structure, binding, missingness and formula derivation, including wrong grain, contradictory extra formula, collapsed key, invalid name/unit, incorrect cutoff, invalid contract and binding, and lack of verification even if all role names are available. This is a reference implementation with limited scope, not a general metric ontology or independent semantic adjudicator. Native Legion autonomous invocation and DuckDB remain unverified; no new host integration performed. No need to repeat previously passed tests without changed dependencies. End of two bounded repair rounds; stop this path rather than endlessly rewriting prompt. Next action with new evidence: use a concrete real business task and schema in an available trusted native host, assess actual output against original user intent and data. Keep draft until necessary evidence arrives; do not merge or mark stable.
