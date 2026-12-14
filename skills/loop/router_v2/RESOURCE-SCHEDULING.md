# Resource scheduling candidate — 2026-12-14

Problem: the existing read dispatcher uses fixed batches of up to three, even when a host knows a provider can accept fewer. Actual pinned engine 25fc5c983357c5c2fc0b0797e79d4553a70dc49d with a synthetic one-slot provider failed at peak 3. Candidate with readBatchSize=1 finished all five dependent/independent reads at peak 1; size 2 finished at peak 2. Default remains identical. Twelve assertions executed in the JS isolate against the original and changed source, including invalid settings and unchanged write authorization.

Live test: three actual GitHub reads pinned to 25fc5c983357c5c2fc0b0797e79d4553a70dc49d, using the candidate with size 1; exactly three calls, observed peak 1, all three receipts matched independent rereads of blob SHA and content. Same connector/identity; not independent human review. No actual provider overload or cost saving claimed.

Usage: trusted host may pass readBatchSize:1, 2, or 3 to legionHost, portableLegion or workLegion config; default 3. This controls one advance's dispatch batches only. It is not a provider-wide quota, cancellation mechanism, rate limiter, cross-session lock, model concurrency control or total spending cap. A read timeout can leave a provider call active. Do not use this option as proof of a hard concurrency ceiling when deadlines or concurrent hosts exist. The integrated portable wrapper forwards the option to legionHost. The [offline replay](../../../docs/trial165/capacity.txt) covers simulated provider limits of one and two through portableLegion. Work wrapper integration was not exercised in this replay.

Policy: use the simplest suitable route; order necessary dependencies and time-sensitive critical work first; parallelize only independent operations within known capacity; consolidate duplicate reads where scope/revision match; preserve independent evidence checks and mandatory gates; stop optional work when evidence or marginal value is exhausted. Never let a model grant itself more budget or permission. Unknown actual cost/capacity remains unknown; measure rather than invent savings.

References: https://developers.google.com/optimization/scheduling/job_shop ; https://proceedings.mlr.press/v267/ding25d.html . These inform the policy, not proof of performance here.

Rollback: retain main 25fc5c983357c5c2fc0b0797e79d4553a70dc49d. No main modification, no automatic release. Full CI, Work integration, cross-host budgets and model behavior remain unverified.
