# KeyPoint experience pilot — resource-value checkpoint

## Decision
HOLD: retain the isolated candidate and historical evidence; do not expand or promote the mechanism on the current evidence. Direct handling is preferred for this fixed release audit. The two historical applicability observations and original code are unchanged. Do not add another same-mechanism observation just to increase the count.

## Actual paired replay, 2026-12-15 PT
Task: assess #162 against main using exact pinned comparisons. Baseline: direct deterministic ancestry and overlap calculation. Candidate: existing runReleaseExperience at 473cfe36e67fa1cfae00817c8aef0512f0b4caad with its actual stored ledger. Both ran in the same JS execution isolate over identical frozen receipts; no model A/B, no separate session timing measurement.

- Main: 15577713596a808e27fbab0896ce7e98399d563a
- PR #162 head: 4837460917c767592fc2135ed664fd24f2988f93
- Common ancestor: 25fc5c983357c5c2fc0b0797e79d4553a70dc49d
- Primary GitHub connector plus independent Parallel reread of the three exact comparison URLs below. Parallel extraction: extract_d1d4eddfdf47efd83cce97541c3f717b. Different connectors, same underlying GitHub source.
- Both paths returned behind=13, ahead=13 and the same three overlapping paths: .github/workflows/legion-contract.yml, .github/workflows/skill-router-v2-candidate.yml, .github/workflows/skills-regression.yml.
- Logical evidence reads: 6 direct, 6 experience-assisted (3 primary, 3 independent in each). The actual 6 live receipts were shared, not purchased or fetched twice.
- Experience path additionally loads two files (source and ledger, combined 26,714 UTF-8 bytes in the readback). Direct path does not use these inputs. This is payload size, not token count or cost.
- Candidate recalled diverged-release and proposed a third applicability observation. It was not persisted: it adds no distinct mechanism or demonstrated business gain.
- No changes to main, PR #162, the executable prototype, or the experience ledger. No merge, release or new Skill.

Evidence:
- https://github.com/lovemoganna/Org-Skills/compare/15577713596a808e27fbab0896ce7e98399d563a...4837460917c767592fc2135ed664fd24f2988f93
- https://github.com/lovemoganna/Org-Skills/compare/25fc5c983357c5c2fc0b0797e79d4553a70dc49d...15577713596a808e27fbab0896ce7e98399d563a
- https://github.com/lovemoganna/Org-Skills/compare/25fc5c983357c5c2fc0b0797e79d4553a70dc49d...4837460917c767592fc2135ed664fd24f2988f93

## Stop condition
This is an engineering comparison, not a claim about general intelligence or actual token savings. It supports stopping repeated release-audit pilot expansion. The next useful evidence must come from a genuinely unresolved task with prior experience not handed to the model, equal tool/data permissions and independently checked business outcomes. Resume only when independent execution is available and a material decision/accuracy/cost gain can be tested within a fixed budget. Do not create additional generic rules, rerun passed tests, or repeat isolated short questions.
