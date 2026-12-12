# Candidate evaluation — 2026-12-09

Baseline repository: lovemoganna/Org-Skills main c1c4e2efe68d8bfa2676635869a572ea0dcef707 (read-only). No repository changes.

Run `python evals/verify.py` from the Skill directory. Python standard library; existing Go and TypeScript compilers are optional and skipped if unavailable. `run.txt` is the actual local execution output. SQLite was used for portable SQL semantics; DuckDB and production data were not available.

The seven cases contain hand-authored reference outputs, not independent agent responses. The checker tests those outputs and synthetic data; it does not establish autonomous skill routing, model behavior, aesthetic superiority or decision impact. The wrong-grain SQL fixture demonstrates that a case-level response calculation yields 66.67% where the user-level answer is 50%; the corrected expression checks a mature user cohort and an empty denominator. This is a worked defect/repair example, not an independent comparative evaluation of the Skill.

Release gate: replay the frozen cases in an independent model environment, without exposing reference answers in the prompt; compare with an unassisted baseline, evaluate meaning and actionability separately from syntax, and add held-out cases including compatibility and unnecessary-metric rejection. Do not promote the candidate until necessary checks pass. Native Legion runtime and cross-skill handoffs were not invoked. The quality-eval path on main returned 404; use the actual available evaluator only after verifying its version.
